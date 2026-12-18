import tempfile
import unittest
from pathlib import Path
from src.pe4.backend import Backend

class Seguridad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.b = Backend(Path(self.tmp.name)/"test.sqlite")
    def tearDown(self):
        self.tmp.cleanup()
    def test_escritura_sin_aprobacion(self):
        with self.assertRaises(PermissionError):
            self.b.escribir("x","MC-001","cerrado")
        self.assertEqual(self.b.leer("MC-001")["estado"],"pendiente")
    def test_rechazo(self):
        self.b.aprobar("x","MC-001","cerrado","supervisor",False)
        with self.assertRaises(PermissionError):
            self.b.escribir("x","MC-001","cerrado")
    def test_parametros_alterados(self):
        self.b.aprobar("x","MC-001","cerrado","supervisor",True)
        with self.assertRaises(PermissionError):
            self.b.escribir("x","MC-001","en_revision")
    def test_idempotencia(self):
        self.b.aprobar("x","MC-001","cerrado","supervisor",True)
        self.assertEqual(self.b.escribir("x","MC-001","cerrado"),self.b.escribir("x","MC-001","cerrado"))
        with self.b.connect() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM operaciones").fetchone()[0],1)
    def test_actor_no_autorizado(self):
        with self.assertRaises(PermissionError):
            self.b.aprobar("x","MC-001","cerrado","gestor",True)
    def test_booleano_estricto(self):
        with self.assertRaises(PermissionError):
            self.b.aprobar("x","MC-001","cerrado","supervisor","false")
    def test_aprobacion_repetida_es_idempotente(self):
        for _ in range(2):
            self.b.aprobar("x","MC-001","cerrado","supervisor",True)
        self.b.escribir("x","MC-001","cerrado")
        with self.b.connect() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM aprobaciones").fetchone()[0],1)
    def test_decision_previa_no_se_sobrescribe(self):
        self.b.aprobar("x","MC-001","cerrado","supervisor",False)
        with self.assertRaises(PermissionError):
            self.b.aprobar("x","MC-001","cerrado","supervisor",True)
        with self.assertRaises(PermissionError):
            self.b.escribir("x","MC-001","cerrado")
    def test_inyeccion_sql(self):
        with self.assertRaises(ValueError):
            self.b.leer("MC-001'; DROP TABLE casos;--")
        self.assertEqual(self.b.leer("MC-001")["estado"],"pendiente")
class PersistenciaMemorySaver(unittest.IsolatedAsyncioTestCase):
    async def test_pausa_y_rechazo_con_mismo_thread(self):
        from langgraph.checkpoint.memory import MemorySaver
        from langgraph.types import Command
        from src.pe4.graph import crear_grafo
        with tempfile.TemporaryDirectory() as tmp:
            backend = Backend(Path(tmp)/"test.sqlite")
            saver = MemorySaver()
            graph = crear_grafo(saver,backend,None,buscar=lambda *a,**k: [])
            config = {"configurable":{"thread_id":"memory-rubrica"}}
            state = {"mensajes":[{"role":"user","content":"Proponer cierre"}],
                     "usuario":"gestor","pasos":0,"indice":0,"pendiente_aprobacion":False,
                     "fin":"","plan":[{"tool":"actualizar_caso","args":{"caso":"MC-001","estado":"cerrado"}}]}
            paused = await graph.ainvoke(state,config)
            self.assertIn("__interrupt__",paused)
            self.assertEqual(backend.leer("MC-001")["estado"],"pendiente")
            resumed = crear_grafo(saver,backend,None,buscar=lambda *a,**k: [])
            result = await resumed.ainvoke(Command(resume={"actor":"supervisor","aprobar":False}),config)
            self.assertEqual(result["fin"],"rechazado")
            self.assertEqual(result["mensajes"][-1]["role"],"assistant")
            self.assertEqual(len(result["mensajes"]),4)
            self.assertIn("rechazada",result["mensajes"][-1]["content"])
            self.assertEqual(backend.leer("MC-001")["estado"],"pendiente")

if __name__=="__main__":
    unittest.main()
