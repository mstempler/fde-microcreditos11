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
if __name__=="__main__":
    unittest.main()
