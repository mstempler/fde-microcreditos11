from collections import defaultdict
import chromadb

from src.rag.ingesta import DB_PATH
from src.rag.busqueda import buscar, bm25
from scripts.evaluar_golden_pe3 import CASOS

NOMBRE_A = "politicas_microcreditos_pe3"
NOMBRE_B = "politicas_microcreditos_pe3_documentos"

cliente = chromadb.PersistentClient(path=str(DB_PATH))
origen = cliente.get_collection(NOMBRE_A)
datos = origen.get(include=["documents", "metadatas"])

grupos = defaultdict(list)
for id_, texto, meta in zip(
    datos["ids"], datos["documents"], datos["metadatas"]
):
    grupos[meta["documento"]].append((id_, texto, meta))

destino = cliente.get_or_create_collection(NOMBRE_B)

for documento, partes in sorted(grupos.items()):
    partes.sort(key=lambda x: x[0])
    roles = ("gestor", "supervisor", "compliance", "direccion")

    meta = {
        "documento": documento,
        "seccion": "DOCUMENTO_COMPLETO",
        "fragmento_id": documento,
    }

    for rol in roles:
        meta[f"allow_{rol}"] = all(
            p[2][f"allow_{rol}"] for p in partes
        )

    texto = "\n\n".join(p[1] for p in partes)

    destino.upsert(
        ids=[documento],
        documents=[texto],
        metadatas=[meta],
    )

assert destino.count() == 6

def buscar_b(consulta, rol, k=3, modo="hibrido"):
    permitidos = destino.get(
        where={f"allow_{rol}": True},
        include=["documents", "metadatas"],
    )

    documentos = [
        {"fragmento_id": id_, "texto": texto}
        for id_, texto in zip(
            permitidos["ids"],
            permitidos["documents"],
        )
    ]

    if not documentos:
        return []

    vector = destino.query(
        query_texts=[consulta],
        n_results=len(documentos),
        where={f"allow_{rol}": True},
    )["ids"][0]

    if modo == "vectorial":
        return vector[:k]

    lexical = [
        id_ for id_, _ in bm25(consulta, documentos)
    ]

    puntajes = defaultdict(float)

    for ranking in (vector, lexical):
        for posicion, id_ in enumerate(ranking, 1):
            puntajes[id_] += 1 / (60 + posicion)

    return sorted(
        puntajes,
        key=lambda id_: (-puntajes[id_], id_),
    )[:k]


print("\nCOMPARACIÓN DOCUMENTAL — RECALL@3")

for modo in ("vectorial", "hibrido"):
    aciertos_a = 0
    aciertos_b = 0

    for codigo, rol, pregunta, esperado in CASOS:
        if esperado is None:
            continue

        documento = esperado.split("-")[0]

        resultados_a = buscar(
            pregunta, rol, k=origen.count(), modo=modo
        )

        ids_a = list(dict.fromkeys(r["documento"] for r in resultados_a))[:3]
        ids_b = buscar_b(pregunta, rol, k=3, modo=modo)

        acierto_a = documento in ids_a
        acierto_b = documento in ids_b

        aciertos_a += acierto_a
        aciertos_b += acierto_b

        print(
            codigo, modo,
            "esperado:", documento, "A:", ids_a, "OK" if acierto_a else "FALLA",
            "B:", ids_b, "OK" if acierto_b else "FALLA",
        )

    print(
        f"{modo}: A={aciertos_a}/8; "
        f"B={aciertos_b}/8"
    )

print("\nCHUNKING B INDEXADO:", destino.count())
