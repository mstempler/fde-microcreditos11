"""Enterprise SQLite service: authenticated approval, CAS, dedup and signed audit."""
import hashlib
import hmac
import json
import os
import sqlite3
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from .auth import Authority, AuthError, canonical
from .contracts import Case, Receipt
from filelock import FileLock

class ConflictError(RuntimeError): pass

class EnterpriseBackend:
    def __init__(self,path,session=None,thread_id="",write_scope=()):
        self.path=Path(path)
        self._allow_new_anchor=not self.path.exists()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.auth=Authority(self.path.parent/"identity")
        self.session=session
        self.thread_id=thread_id
        self.write_scope=frozenset(tuple(x) for x in write_scope)
        self.current_operation=""
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS casos(id TEXT PRIMARY KEY, estado TEXT);
            CREATE TABLE IF NOT EXISTS approvals_v1(id TEXT PRIMARY KEY,digest TEXT,actor TEXT,decision INTEGER,requestor TEXT,thread_id TEXT);
            CREATE TABLE IF NOT EXISTS operations_v1(id TEXT PRIMARY KEY,business_key TEXT,result TEXT);
            CREATE TABLE IF NOT EXISTS effects_v1(business_key TEXT PRIMARY KEY,result TEXT);
            CREATE TABLE IF NOT EXISTS thread_owners_v1(id TEXT PRIMARY KEY,subject TEXT);
            CREATE TABLE IF NOT EXISTS audit_v1(seq INTEGER PRIMARY KEY AUTOINCREMENT,utc TEXT,event TEXT,actor TEXT,thread_id TEXT,operation_id TEXT,detail TEXT,previous TEXT,hash TEXT,signature TEXT);
            """)
            columns={r[1] for r in c.execute("PRAGMA table_info(casos)")}
            if "version" not in columns: c.execute("ALTER TABLE casos ADD COLUMN version INTEGER NOT NULL DEFAULT 0")
            c.execute("INSERT OR IGNORE INTO casos VALUES('MC-001','pendiente',0)")
            c.execute("INSERT OR IGNORE INTO casos VALUES('MC-002','pendiente',0)")
            if c.execute("PRAGMA user_version").fetchone()[0]==0:
                self._allow_new_anchor=True
                old=c.execute("SELECT name FROM sqlite_master WHERE name='auditoria'").fetchone()
                legacy=c.execute("SELECT * FROM auditoria ORDER BY 1").fetchall() if old else []
                c.execute("PRAGMA user_version=1")
                self._event(c,"migration","system","","",{"version":1,"legacy_audit_sha256":hashlib.sha256(canonical(legacy).encode()).hexdigest()})
    @contextmanager
    def connect(self):
        c=sqlite3.connect(str(self.path),timeout=15)
        try:
            with c: yield c
            self._anchor()
        finally: c.close()
    def _anchor(self):
        path=Path(str(self.path)+".anchor")
        with FileLock(str(path)+".lock",timeout=15):
            with closing(sqlite3.connect(str(self.path))) as c:
                row=c.execute("SELECT seq,hash FROM audit_v1 ORDER BY seq DESC LIMIT 1").fetchone()
                if not row: return
                if path.exists():
                    old=json.loads(path.read_text())
                    body={"seq":old["seq"],"hash":old["hash"]}
                    sig=hmac.new(self.auth.key,("anchor:"+canonical(body)).encode(),hashlib.sha256).hexdigest()
                    if not hmac.compare_digest(sig,old["signature"]): raise ValueError("Anchor signature invalid")
                    found=c.execute("SELECT hash FROM audit_v1 WHERE seq=?",(old["seq"],)).fetchone()
                    if found!=(old["hash"],): raise ValueError("Audit truncation or replacement detected")
                elif not self._allow_new_anchor:
                    raise ValueError("Audit anchor missing")
            body={"seq":row[0],"hash":row[1]}
            body["signature"]=hmac.new(self.auth.key,("anchor:"+canonical(body)).encode(),hashlib.sha256).hexdigest()
            temp=Path(str(path)+".new")
            temp.write_text(canonical(body),encoding="utf-8")
            os.chmod(temp,0o600)
            os.replace(temp,path)
            self._allow_new_anchor=False
    def _event(self,c,event,actor,thread,operation,detail):
        previous=c.execute("SELECT hash FROM audit_v1 ORDER BY seq DESC LIMIT 1").fetchone()
        record={"utc":datetime.now(timezone.utc).isoformat(),"event":event,"actor":actor,
                "thread_id":thread,"operation_id":operation,"detail":detail,"previous":previous[0] if previous else ""}
        digest=hashlib.sha256(canonical(record).encode()).hexdigest()
        signature=hmac.new(self.auth.key,("audit:"+digest).encode(),hashlib.sha256).hexdigest()
        c.execute("INSERT INTO audit_v1(utc,event,actor,thread_id,operation_id,detail,previous,hash,signature) VALUES(?,?,?,?,?,?,?,?,?)",
            (record["utc"],event,actor,thread,operation,canonical(detail),record["previous"],digest,signature))
    def audit(self,event,detail,actor=None,thread=None,operation=None):
        if actor is None:
            try: actor=self.auth.verify(self.session,"session")["sub"] if self.session else "system"
            except AuthError: actor="unverified"
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            self._event(c,event,actor,self.thread_id if thread is None else thread,
                        self.current_operation if operation is None else operation,detail)
    def verify_audit(self):
        previous=""
        try:
            self._anchor()
        except (ValueError,FileNotFoundError):
            return False
        with self.connect() as c:
            rows=c.execute("SELECT utc,event,actor,thread_id,operation_id,detail,previous,hash,signature FROM audit_v1 ORDER BY seq").fetchall()
        for utc,event,actor,thread,op,detail,prev,digest,sig in rows:
            record={"utc":utc,"event":event,"actor":actor,"thread_id":thread,"operation_id":op,
                    "detail":json.loads(detail),"previous":prev}
            expected=hashlib.sha256(canonical(record).encode()).hexdigest()
            signature=hmac.new(self.auth.key,("audit:"+expected).encode(),hashlib.sha256).hexdigest()
            if prev!=previous or digest!=expected or not hmac.compare_digest(sig,signature): return False
            previous=digest
        return True
    def login(self,user,password):
        try: token=self.auth.login(user,password)
        except AuthError:
            self.audit("authentication_denied",{"user":user},actor="unknown")
            raise
        self.audit("authentication",{},actor=user)
        return token
    def _principal(self,token,role,caso):
        try: return self.auth.require(token or self.session,role,caso)
        except AuthError:
            self.audit("access_denied",{"role":role,"caso":caso},actor="unverified")
            raise
    def bind_thread(self,session,thread):
        user=self.auth.verify(session,"session")["sub"]
        if not thread or len(thread)>128: raise AuthError("Invalid thread")
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT subject FROM thread_owners_v1 WHERE id=?",(thread,)).fetchone()
            if row and row[0]!=user: raise AuthError("Thread belongs to another identity")
            c.execute("INSERT OR IGNORE INTO thread_owners_v1 VALUES(?,?)",(thread,user))
        return user
    def leer(self,caso,sesion=None,thread_id=""):
        principal=self._principal(sesion,"read",caso)
        if thread_id: self.bind_thread(sesion or self.session,thread_id)
        with self.connect() as c: row=c.execute("SELECT estado,version FROM casos WHERE id=?",(caso,)).fetchone()
        if row is None: raise ValueError("Case not found")
        self.audit("read",{"caso":caso,"version":row[1]},actor=principal["sub"],thread=thread_id or self.thread_id)
        return Case(caso=caso,estado=row[0],version=row[1]).model_dump()
    @staticmethod
    def digest(caso,estado,version,requestor):
        return hashlib.sha256(canonical([caso,estado,version,requestor]).encode()).hexdigest()
    @staticmethod
    def business_key(caso,estado,version):
        return hashlib.sha256(canonical([caso,estado,version]).encode()).hexdigest()
    def validar_accion(self,action,state):
        subject=self.bind_thread(self.session,self.thread_id)
        principal=self.auth.verify(self.session,"session")
        role="supervisor" if "approve" in principal["roles"] else "gestor"
        if state.get("usuario")!=role: raise AuthError("RAG role does not match identity")
        if action["tool"]=="actualizar_caso":
            p=action["args"]
            if (p["caso"],p["estado"]) not in self.write_scope: raise AuthError("Write outside user-authorized scope")
            self._principal(self.session,"request",p["caso"])
            observed=None
            for event in state.get("traza",[]):
                if event.get("nodo")=="ejecutar_herramienta" and event.get("tool")=="leer_caso":
                    result=event["resultado"]
                    data=result.get("structuredContent")
                    if not data:
                        try: data=json.loads("".join(x.get("text","") for x in result.get("content",[])))
                        except ValueError: data={}
                    if data.get("caso")==p["caso"]: observed=data["version"]
            if observed is None: raise AuthError("Read the case before proposing a change")
            p["version_esperada"]=observed
            self.current_operation=p["operacion"]
        elif action["tool"]=="leer_caso":
            self._principal(self.session,"read",action["args"]["caso"])
        return action
    def emitir_decision(self,params,decision,reviewer_session):
        reviewer=self._principal(reviewer_session,"approve",params["caso"])
        requestor=self._principal(self.session,"request",params["caso"])
        digest=self.digest(params["caso"],params["estado"],params["version_esperada"],requestor["sub"])
        token=self.auth.approval(reviewer_session,params["operacion"],digest,decision,thread_id=self.thread_id)
        return {"token":token}
    def aprobar_firmada(self,params,response):
        requestor=self._principal(self.session,"request",params["caso"])
        try:
            claims=self.auth.verify(response.get("token",""),"approval")
            digest=self.digest(params["caso"],params["estado"],params["version_esperada"],requestor["sub"])
            if claims["operation"]!=params["operacion"] or claims["digest"]!=digest or claims.get("thread_id")!=self.thread_id or params["caso"] not in claims["cases"] or "approve" not in claims["roles"]:
                raise AuthError("Approval scope mismatch")
            expected=(digest,claims["sub"],int(claims["decision"]),requestor["sub"],self.thread_id)
            with self.connect() as c:
                c.execute("BEGIN IMMEDIATE")
                existing=c.execute("SELECT digest,actor,decision,requestor,thread_id FROM approvals_v1 WHERE id=?",(params["operacion"],)).fetchone()
                if existing and existing!=expected: raise AuthError("Previous decision cannot change")
                if not existing:
                    c.execute("INSERT INTO approvals_v1 VALUES(?,?,?,?,?,?)",(params["operacion"],*expected))
                    self._event(c,"approval",claims["sub"],self.thread_id,params["operacion"],{"approved":claims["decision"],"digest":digest})
            return {"approved":claims["decision"],"actor":claims["sub"]}
        except (AuthError,AttributeError,KeyError):
            self.audit("approval_denied",{},actor="unverified",operation=params["operacion"])
            raise AuthError("Invalid authenticated approval") from None
    def escribir(self,operacion,caso,estado,version_esperada,sesion=None,thread_id=""):
        if type(version_esperada) is not int or version_esperada<0: raise ValueError("Expected version required")
        if not self.verify_audit(): raise ValueError("Audit integrity failure")
        principal=self._principal(sesion,"request",caso)
        thread=thread_id or self.thread_id
        self.bind_thread(sesion or self.session,thread)
        digest=self.digest(caso,estado,version_esperada,principal["sub"])
        key=self.business_key(caso,estado,version_esperada)
        try:
            with self.connect() as c:
                c.execute("BEGIN IMMEDIATE")
                approval=c.execute("SELECT digest,decision,requestor,thread_id FROM approvals_v1 WHERE id=?",(operacion,)).fetchone()
                if approval!=(digest,1,principal["sub"],thread): raise AuthError("Authenticated approval required")
                old=c.execute("SELECT result FROM operations_v1 WHERE id=?",(operacion,)).fetchone()
                if old: return json.loads(old[0])
                effect=c.execute("SELECT result FROM effects_v1 WHERE business_key=?",(key,)).fetchone()
                if effect:
                    result={**json.loads(effect[0]),"operacion":operacion,"resultado":"duplicate"}
                else:
                    row=c.execute("SELECT estado,version FROM casos WHERE id=?",(caso,)).fetchone()
                    if row is None: raise ValueError("Case not found")
                    if row[1]!=version_esperada: raise ConflictError("Case changed after review")
                    if row[0]==estado:
                        result=Receipt(caso=caso,estado=estado,version=row[1],operacion=operacion,resultado="noop").model_dump()
                    else:
                        if c.execute("UPDATE casos SET estado=?,version=version+1 WHERE id=? AND version=?",(estado,caso,version_esperada)).rowcount!=1: raise ConflictError("Concurrent modification")
                        result=Receipt(caso=caso,estado=estado,version=row[1]+1,operacion=operacion,resultado="executed").model_dump()
                    c.execute("INSERT INTO effects_v1 VALUES(?,?)",(key,canonical(result)))
                c.execute("INSERT INTO operations_v1 VALUES(?,?,?)",(operacion,key,canonical(result)))
                self._event(c,"write_"+result["resultado"],principal["sub"],thread,operacion,{"caso":caso,"estado":estado,"version":result["version"]})
                return result
        except (AuthError,ConflictError,ValueError) as error:
            self.audit("write_denied",{"type":type(error).__name__,"caso":caso},actor=principal["sub"],thread=thread,operation=operacion)
            raise
    def backup(self,target):
        if not self.verify_audit(): raise ValueError("Audit integrity failure")
        target=Path(target)
        if target.exists(): raise FileExistsError(target)
        with self.connect() as source:
            with closing(sqlite3.connect(str(target))) as destination: source.backup(destination)
        with closing(sqlite3.connect(str(target))) as snapshot:
            row=snapshot.execute("SELECT seq,hash FROM audit_v1 ORDER BY seq DESC LIMIT 1").fetchone()
        anchor={"seq":row[0],"hash":row[1]}
        anchor["signature"]=hmac.new(self.auth.key,("anchor:"+canonical(anchor)).encode(),hashlib.sha256).hexdigest()
        Path(str(target)+".anchor").write_text(canonical(anchor),encoding="utf-8")
        return {"backup":str(target),"audit_valid":True}
