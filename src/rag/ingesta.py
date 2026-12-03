from pathlib import Path
import re
import chromadb

ROLES = ("gestor", "supervisor", "compliance", "direccion")
BASE = Path(__file__).resolve().parents[2]
DB_PATH = BASE / "chroma_db"


def leer_documento(ruta):
    texto = ruta.read_text(encoding="utf-8")
    partes = texto.split("---", 2)

    if len(partes) != 3:
        raise ValueError(f"Metadatos faltantes: {ruta.name}")

    metadata = {}
    for linea in partes[1].strip().splitlines():
        clave, valor = linea.split(":", 1)
        metadata[clave.strip()] = valor.strip().strip('"')

    roles = set(metadata["roles"].split(","))
    if not roles or not roles.issubset(ROLES):
        raise ValueError(f"Roles inválidos: {ruta.name}")

    secciones = re.findall(
        r"(?ms)^## ([A-Z]+-\d+|[A-Z]+-[A-Z]\d+) [^\n]*\n(.*?)(?=^## |\Z)",
        partes[2],
    )

    if not secciones:
        raise ValueError(f"Sin secciones: {ruta.name}")

    return metadata, roles, secciones


def ingestar(carpeta, db_path=DB_PATH):
    cliente = chromadb.PersistentClient(path=str(db_path))
    coleccion = cliente.get_or_create_collection(
        name="politicas_microcreditos_pe3"
    )

    ids, textos, metadatos = [], [], []

    for ruta in sorted(Path(carpeta).glob("D*.md")):
        meta, roles, secciones = leer_documento(ruta)

        for seccion, contenido in secciones:
            fragmento_id = f"{meta['documento']}-{seccion}"

            ids.append(fragmento_id)
            textos.append(f"{seccion}: {contenido.strip()}")
            metadatos.append({
                "documento": meta["documento"],
                "seccion": seccion,
                "version": meta["version"],
                "fragmento_id": fragmento_id,
                "roles": ",".join(sorted(roles)),
                **{
                    f"allow_{rol}": rol in roles
                    for rol in ROLES
                },
            })

    if not ids:
        raise ValueError("No se encontraron fragmentos")

    if len(ids) != len(set(ids)):
        raise ValueError("Identificadores duplicados")

    coleccion.upsert(
        ids=ids,
        documents=textos,
        metadatas=metadatos,
    )

    return coleccion


if __name__ == "__main__":
    coleccion = ingestar(BASE / "data" / "documentos")
    print(f"INGESTA OK | Fragmentos: {coleccion.count()}")