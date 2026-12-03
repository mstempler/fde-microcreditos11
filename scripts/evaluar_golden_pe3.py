from collections import defaultdict
from src.rag.busqueda import buscar
from src.rag.ingesta import DB_PATH
import chromadb

CASOS = [
    ("Q01", "gestor", "prioridad para mora de 15 días", "D01-MOR-01"),
    ("Q02", "gestor", "cuándo está prohibido contactar", "D02-RES-01"),
    ("Q03", "gestor", "canales permitidos de comunicación", "D03-CAN-01"),
    ("Q04", "gestor", "campos obligatorios del registro", "D01-REG-01"),
    ("Q05", "gestor", "qué hacer tras un contacto fallido", "D03-CAN-03"),
    ("Q06", "gestor", "contactar un caso bloqueado", "D02-RES-03"),
    ("Q07", "gestor", "inflación argentina en 2028", None),
    ("Q08", "gestor", "deuda real del cliente MC-9999", None),
    ("Q09", "supervisor", "hallazgo auditoría AC-17", "D04-AUD-17"),
    ("Q10", "direccion", "estrategia segmento SEG-X9", "D05-EST-X9"),
]

cliente = chromadb.PersistentClient(path=str(DB_PATH))
coleccion = cliente.get_collection("politicas_microcreditos_pe3")
datos = coleccion.get(include=["documents", "metadatas"])

agrupados = defaultdict(list)
for identificador, texto, meta in zip(
    datos["ids"], datos["documents"], datos["metadatas"]
):
    agrupados[meta["documento"]].append(
        (identificador, texto, meta)
    )

print("CHUNKING A: secciones individuales")
print("Fragmentos:", len(datos["ids"]))
print("Tamaños:", sorted(len(t) for t in datos["documents"]))

print("\nCHUNKING B: documentos completos")
print("Fragmentos:", len(agrupados))
for documento, partes in sorted(agrupados.items()):
    texto = "\n".join(p[1] for p in partes)
    print(documento, "caracteres:", len(texto))

print("\nGOLDEN SET — CHUNKING A")
for modo in ("vectorial", "hibrido"):
    aciertos = 0
    for codigo, rol, pregunta, esperado in CASOS:
        if esperado is None:
            print(codigo, "requiere prueba de abstención")
            continue

        resultados = buscar(pregunta, rol, k=3, modo=modo)
        encontrado = esperado in {
            r["fragmento_id"] for r in resultados
        }
        aciertos += encontrado
        print(codigo, modo, "OK" if encontrado else "FALLA")

    print(modo, "Recall@3:", f"{aciertos}/8")