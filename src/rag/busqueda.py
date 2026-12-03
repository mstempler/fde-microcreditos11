import math
import re
from collections import Counter
from pathlib import Path

import chromadb

from .ingesta import DB_PATH, ROLES

COLECCION = "politicas_microcreditos_pe3"


def tokens(texto):
    return re.findall(r"\w+", texto.lower(), flags=re.UNICODE)


def bm25(consulta, documentos, k1=1.5, b=0.75):
    consulta_tokens = set(tokens(consulta))
    corpus = [tokens(doc["texto"]) for doc in documentos]
    n = len(corpus)

    if not n:
        return []

    longitud_media = sum(map(len, corpus)) / n
    frecuencias = Counter(
        termino for palabras in corpus for termino in set(palabras)
    )

    resultados = []
    for doc, palabras in zip(documentos, corpus):
        tf = Counter(palabras)
        puntaje = 0.0

        for termino in consulta_tokens:
            if termino not in tf:
                continue

            df = frecuencias[termino]
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            normalizador = k1 * (
                1 - b + b * len(palabras) / longitud_media
            )
            puntaje += idf * (
                tf[termino] * (k1 + 1) /
                (tf[termino] + normalizador)
            )

        if puntaje > 0:
            resultados.append((doc["fragmento_id"], puntaje))

    return sorted(resultados, key=lambda x: (-x[1], x[0]))


def buscar(consulta, usuario, k=5, db_path=DB_PATH, modo="hibrido"):
    if usuario not in ROLES:
        raise PermissionError(f"Rol no autorizado: {usuario}")

    if not isinstance(consulta, str) or not consulta.strip():
        raise ValueError("Consulta vacía")

    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError("k debe ser entero positivo")

    if modo not in ("hibrido", "vectorial"):
        raise ValueError("Modo inválido")

    cliente = chromadb.PersistentClient(path=str(db_path))
    coleccion = cliente.get_collection(COLECCION)
    filtro = {f"allow_{usuario}": True}

    # ACL aplicado por ChromaDB antes de recuperar resultados.
    total_autorizados = coleccion.get(
        where=filtro,
        include=["documents", "metadatas"],
    )

    documentos = {
        id_: {
            "fragmento_id": id_,
            "documento": meta["documento"],
            "seccion": meta["seccion"],
            "texto": texto,
        }
        for id_, texto, meta in zip(
            total_autorizados["ids"],
            total_autorizados["documents"],
            total_autorizados["metadatas"],
        )
    }

    if not documentos:
        return []

    vectorial = coleccion.query(
        query_texts=[consulta],
        n_results=min(len(documentos), max(k * 3, 10)),
        where=filtro,
        include=["documents", "metadatas", "distances"],
    )

    ranking_vectorial = vectorial["ids"][0]

    if modo == "vectorial":
        ids_ordenados = ranking_vectorial[:k]
        puntajes = {
            id_: 1 / (60 + posicion)
            for posicion, id_ in enumerate(ranking_vectorial, 1)
        }
    else:
        ranking_bm25 = [
            id_ for id_, _ in bm25(consulta, list(documentos.values()))
        ]

        puntajes = {}
        for ranking in (ranking_vectorial, ranking_bm25):
            for posicion, id_ in enumerate(ranking, 1):
                puntajes[id_] = (
                    puntajes.get(id_, 0) + 1 / (60 + posicion)
                )

        ids_ordenados = sorted(
            puntajes,
            key=lambda id_: (-puntajes[id_], id_),
        )[:k]

    return [
        {**documentos[id_], "puntaje": round(puntajes[id_], 6)}
        for id_ in ids_ordenados
    ]