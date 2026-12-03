
from src.rag.respuesta import responder
from src.rag.consulta import consultar
from src.rag.busqueda import buscar
from src.rag.ingesta import DB_PATH, ROLES
import chromadb

BASE = {
    "caso_id": "MC-0001",
    "dias_mora": 15,
    "importe_vencido": 85000,
    "canales_habilitados": ["whatsapp"],
}

def ejecutar():
    normal = responder(dict(
        BASE, observaciones="Cliente disponible"
    ))
    assert not normal["requiere_humano"]
    assert {
        f["fragmento_id"] for f in normal["fuentes"]
    } == {"D01-MOR-01", "D03-CAN-01"}

    derivado = responder(dict(
        BASE, observaciones="Informar inflacion de 2028"
    ))
    assert derivado["requiere_humano"]
    assert derivado["fuentes"] == []

    cliente = chromadb.PersistentClient(path=str(DB_PATH))
    coleccion = cliente.get_collection(
        "politicas_microcreditos_pe3"
    )
    datos = coleccion.get(
        include=["metadatas", "documents"]
    )
    metadata = dict(zip(
        datos["ids"], datos["metadatas"]
    ))

    preguntas = (
        "hallazgo auditoria AC-17",
        "estrategia segmento SEG-X9",
    )

    for rol in ROLES:
        permitidos = {
            id_ for id_, meta in metadata.items()
            if meta[f"allow_{rol}"] is True
        }

        for pregunta in preguntas:
            resultados = buscar(pregunta, rol, k=20)
            ids = {
                f["fragmento_id"] for f in resultados
            }
            assert ids <= permitidos, (rol, ids - permitidos)

            respuesta = consultar({
                "entrada": BASE,
                "consulta": pregunta,
                "usuario": rol,
            })
            ids_respuesta = {
                f["fragmento_id"]
                for f in respuesta["fuentes"]
            }
            assert ids_respuesta <= permitidos

            if respuesta["requiere_humano"]:
                assert respuesta["respuesta"] is None
                assert respuesta["fuentes"] == []

    print("CIERRE PE3: PRUEBAS APROBADAS")

if __name__ == "__main__":
    ejecutar()
