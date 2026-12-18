import json
import sqlite3
import tempfile
import unittest
import uuid
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from src.pe4.enterprise_backend import EnterpriseBackend, ConflictError
from src.pe4.auth import AuthError
from src.pe4.enterprise_fixture import setup
from src.pe4.contracts import Case, Receipt, LegacyMappingAdapter

class EnterpriseControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.tmp.name)
        b,cls.password,cls.requester,cls.reviewer,cls.outsider=setup(cls.root)
        b.auth.provision("peer",cls.password,["read","request"],["MC-001"])
        cls.peer=b.login("peer",cls.password)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def setUp(self):
        self.b=EnterpriseBackend(self.root/(str(uuid.uuid4())+".sqlite"),self.requester,
            "thread-"+str(uuid.uuid4()),[("MC-001","en_revision"),("MC-001","cerrado")])
    def params(self,state="en_revision",version=0):
        return {"operacion":str(uuid.uuid4()),"caso":"MC-001","estado":state,"version_esperada":version}
    def approve(self,p,decision=True):
        response=self.b.emitir_decision(p,decision,self.reviewer)
        return self.b.aprobar_firmada(p,response)
    def write(self,p):
        return self.b.escribir(**p)
    def test_authenticated_positive(self):
        p=self.params()
        review=self.approve(p)
        result=self.write(p)
        self.assertEqual(review,{"approved":True,"actor":"reviewer"})
        self.assertEqual(result["resultado"],"executed")
        self.assertEqual(result["version"],1)
        self.assertTrue(self.b.verify_audit())
    def test_wrong_password(self):
        with self.assertRaises(AuthError): self.b.login("reviewer","wrong-password")
    def test_missing_and_forged_approval(self):
        p=self.params()
        with self.assertRaises(AuthError): self.write(p)
        with self.assertRaises(AuthError):
            self.b.aprobar_firmada(p,{"actor":"reviewer","aprobar":True})
    def test_wrong_role_cannot_sign(self):
        with self.assertRaises(AuthError): self.b.emitir_decision(self.params(),True,self.requester)
    def test_bad_signature(self):
        p=self.params()
        token=self.b.emitir_decision(p,True,self.reviewer)["token"]
        with self.assertRaises(AuthError): self.b.aprobar_firmada(p,{"token":token+"0"})
    def test_expired_assertion(self):
        p=self.params()
        token=self.b.auth.approval(self.reviewer,p["operacion"],
             self.b.digest(p["caso"],p["estado"],0,"requester"),True,ttl=-1)
        with self.assertRaises(AuthError): self.b.aprobar_firmada(p,{"token":token})
    def test_approval_bound_to_params(self):
        p=self.params()
        token=self.b.emitir_decision(p,True,self.reviewer)
        changed={**p,"estado":"cerrado"}
        with self.assertRaises(AuthError): self.b.aprobar_firmada(changed,token)
    def test_rejection_immutable(self):
        p=self.params()
        self.approve(p,False)
        with self.assertRaises(AuthError): self.approve(p,True)
        with self.assertRaises(AuthError): self.write(p)
        self.assertEqual(self.b.leer("MC-001")["version"],0)
    def test_same_operation_replay(self):
        p=self.params(); self.approve(p)
        first=self.write(p)
        self.approve(p)
        self.assertEqual(first,self.write(p))
        self.assertEqual(self.b.leer("MC-001")["version"],1)
    def test_cross_id_business_dedup(self):
        p=self.params(); q=self.params()
        self.approve(p); self.approve(q)
        self.assertEqual(self.write(p)["resultado"],"executed")
        self.assertEqual(self.write(q)["resultado"],"duplicate")
        self.assertEqual(self.b.leer("MC-001")["version"],1)
    def test_noop_does_not_increment(self):
        p=self.params(); self.approve(p); self.write(p)
        q=self.params(version=1); self.approve(q)
        self.assertEqual(self.write(q)["resultado"],"noop")
        self.assertEqual(self.b.leer("MC-001")["version"],1)
    def test_optimistic_concurrency(self):
        p=self.params(); q=self.params("cerrado")
        self.approve(p); self.approve(q)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(self.write,x) for x in (p,q)]
            results=[]
            for job in jobs:
                try: results.append(job.result()["resultado"])
                except ConflictError: results.append("conflict")
        self.assertCountEqual(results,["executed","conflict"])
        self.assertEqual(self.b.leer("MC-001")["version"],1)
        self.assertTrue(self.b.verify_audit())
    def test_tenant_case_isolation(self):
        with self.assertRaises(AuthError): self.b.leer("MC-001",self.outsider)
    def test_thread_ownership(self):
        self.b.bind_thread(self.requester,"shared-thread")
        with self.assertRaises(AuthError): self.b.bind_thread(self.peer,"shared-thread")
    def test_injected_write_outside_scope(self):
        b=EnterpriseBackend(self.b.path,self.requester,self.b.thread_id,[])
        attack={"tool":"actualizar_caso","args":self.params("cerrado")}
        with self.assertRaises(AuthError): b.validar_accion(attack,{"usuario":"gestor","traza":[]})
        self.assertEqual(b.leer("MC-001")["version"],0)
    def test_rag_role_cannot_escalate(self):
        with self.assertRaises(AuthError):
            self.b.validar_accion({"tool":"buscar_documentos","args":{"consulta":"x"}},{"usuario":"supervisor"})
    def test_signed_audit_metadata(self):
        p=self.params(); self.approve(p); self.write(p)
        with self.b.connect() as c:
            row=c.execute("SELECT utc,actor,thread_id,operation_id FROM audit_v1 WHERE event='write_executed'").fetchone()
        self.assertIn("+00:00",row[0])
        self.assertEqual(row[1:4],("requester",self.b.thread_id,p["operacion"]))
    def test_audit_tamper_detected(self):
        self.b.audit("probe",{"value":"original"})
        with closing(sqlite3.connect(str(self.b.path))) as c, c:
            c.execute("UPDATE audit_v1 SET detail=? WHERE event='probe'",('{"value":"changed"}',))
        self.assertFalse(self.b.verify_audit())
    def test_audit_truncation_detected(self):
        self.b.audit("probe",{})
        with closing(sqlite3.connect(str(self.b.path))) as c, c:
            c.execute("DELETE FROM audit_v1 WHERE seq=(SELECT max(seq) FROM audit_v1)")
        self.assertFalse(self.b.verify_audit())
    def test_backup_restore(self):
        p=self.params(); self.approve(p); self.write(p)
        backup=self.root/(str(uuid.uuid4())+"-backup.sqlite")
        self.b.backup(backup)
        restored=EnterpriseBackend(backup,self.requester,self.b.thread_id)
        self.assertTrue(restored.verify_audit())
        self.assertEqual(restored.leer("MC-001")["estado"],"en_revision")
    def test_legacy_migration_preserves_data(self):
        path=self.root/(str(uuid.uuid4())+"-v0.sqlite")
        with closing(sqlite3.connect(str(path))) as c, c:
            c.execute("CREATE TABLE casos(id TEXT PRIMARY KEY,estado TEXT)")
            c.execute("INSERT INTO casos VALUES('MC-001','cerrado')")
        migrated=EnterpriseBackend(path,self.requester,self.b.thread_id)
        self.assertEqual(migrated.leer("MC-001")["estado"],"cerrado")
        self.assertEqual(migrated.leer("MC-001")["version"],0)
        self.assertTrue(migrated.verify_audit())
    def test_contract_roundtrip_and_version(self):
        row=Case(**self.b.leer("MC-001"))
        self.assertEqual(Case.model_validate_json(row.model_dump_json()),row)
        with self.assertRaises(ValueError): Case(caso="MC-001",estado="pendiente",version=0,contract_version="2.0")
    def test_second_legacy_adapter_contract(self):
        class Gateway:
            def __init__(self): self.version=0; self.state="P"; self.ids={}
            def read(self,case,session):
                return {"CASE_NO":case,"STATUS":self.state,"REV":self.version}
            def change(self,command,session):
                if command["COMMAND_ID"] in self.ids: return self.ids[command["COMMAND_ID"]]
                if command["EXPECTED_REV"]!=self.version: raise ConflictError()
                self.version+=1; self.state=command["STATUS"]
                row={**self.read(command["CASE_NO"],session),"RESULT":"executed"}
                self.ids[command["COMMAND_ID"]]=row
                return row
        gateway=Gateway(); adapter=LegacyMappingAdapter(gateway)
        self.assertEqual(Case(**adapter.leer("MC-001","fixture")).version,0)
        first=Receipt(**adapter.escribir("cmd-1","MC-001","en_revision",0,"fixture"))
        again=Receipt(**adapter.escribir("cmd-1","MC-001","en_revision",0,"fixture"))
        self.assertEqual(first,again)
        with self.assertRaises(ConflictError): adapter.escribir("cmd-2","MC-001","cerrado",0,"fixture")
        self.assertEqual(gateway.version,1)

if __name__=="__main__": unittest.main()
