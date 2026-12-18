"""Trusted local adapter. PE5 replaces this boundary, preserving contracts."""
from contextlib import contextmanager
import hashlib
import json
import sqlite3
from pathlib import Path

class Backend:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS casos(id TEXT PRIMARY KEY, estado TEXT);
            INSERT OR IGNORE INTO casos VALUES('MC-001','pendiente');
            CREATE TABLE IF NOT EXISTS aprobaciones(id TEXT PRIMARY KEY, digest TEXT, actor TEXT, decision INTEGER);
            CREATE TABLE IF NOT EXISTS operaciones(id TEXT PRIMARY KEY, digest TEXT, resultado TEXT);
            CREATE TABLE IF NOT EXISTS auditoria(seq INTEGER PRIMARY KEY, evento TEXT, detalle TEXT);
            """)
    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()
    @staticmethod
    def digest(caso, estado):
        return hashlib.sha256(json.dumps([caso, estado]).encode()).hexdigest()
    def audit(self, evento, detalle):
        with self.connect() as c:
            c.execute("INSERT INTO auditoria(evento,detalle) VALUES(?,?)", (evento, json.dumps(detalle)))
    def leer(self, caso):
        with self.connect() as c:
            row = c.execute("SELECT estado FROM casos WHERE id=?", (caso,)).fetchone()
        if not row:
            raise ValueError("Caso inexistente")
        return {"caso": caso, "estado": row[0]}
    def aprobar(self, op, caso, estado, actor, decision):
        if actor != "supervisor" or type(decision) is not bool:
            raise PermissionError("Decisión humana inválida")
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            expected = (self.digest(caso, estado), actor, int(decision))
            existing = c.execute("SELECT digest,actor,decision FROM aprobaciones WHERE id=?", (op,)).fetchone()
            if existing is not None:
                if existing != expected:
                    raise PermissionError("Aprobación ya registrada con otra decisión o parámetros")
                return
            c.execute("INSERT INTO aprobaciones VALUES(?,?,?,?)", (op, *expected))
        self.audit("decision", {"operacion": op, "actor": actor, "aprobada": decision})
    def escribir(self, op, caso, estado):
        digest = self.digest(caso, estado)
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            approval = c.execute("SELECT digest,decision FROM aprobaciones WHERE id=?", (op,)).fetchone()
            if approval != (digest, 1):
                raise PermissionError("Falta aprobación vinculada a parámetros")
            previous = c.execute("SELECT digest,resultado FROM operaciones WHERE id=?", (op,)).fetchone()
            if previous:
                if previous[0] != digest:
                    raise PermissionError("Operación reutilizada con otros parámetros")
                return json.loads(previous[1])
            if c.execute("UPDATE casos SET estado=? WHERE id=?", (estado, caso)).rowcount != 1:
                raise ValueError("Caso inexistente")
            result = {"caso": caso, "estado": estado, "operacion": op}
            c.execute("INSERT INTO operaciones VALUES(?,?,?)", (op, digest, json.dumps(result)))
            c.execute("INSERT INTO auditoria(evento,detalle) VALUES(?,?)", ("escritura", json.dumps(result)))
            return result
