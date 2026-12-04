"""Offline, extractive RAG demonstration using an explicitly synthetic corpus."""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

ROLES = ("Gestor", "Supervisor")
METHODS = ("Vectorial", "Híbrida")
DENIED = "El rol seleccionado no tiene permiso para consultar sobre ese tema."
ABSTAIN = "No hay evidencia autorizada suficiente para responder esta consulta."
STOP = frozenset("a al ante como con cual cuales cuando de del debo el en es hay la las lo los me o para por puedo que se si sobre su un una y".split())
ALIASES = {
    "identificar": "identidad", "verificar": "identidad", "validacion": "identidad",
    "atraso": "mora", "morosidad": "mora",
    "horas": "horario", "franja": "horario", "horarios": "horario",
    "escalar": "derivacion", "derivar": "derivacion",
    "dispensa": "excepcion", "excepciones": "excepcion",
}
RESTRICTED_INTENT = frozenset(("excepcion", "excepcional"))


@dataclass(frozen=True)
class Fragment:
    id: str
    title: str
    keywords: str
    text: str
    roles: tuple[str, ...] = ROLES


CORPUS = (
    Fragment("SYN-01", "Verificación de identidad", "verificar identidad titular contacto",
             "Antes de tratar una cuenta simulada, validá la identidad del titular mediante el canal habilitado."),
    Fragment("SYN-02", "Contacto en mora temprana", "contacto mora temprana canal autorizacion",
             "Para mora temprana, usá un canal autorizado y registrá el resultado de cada contacto simulado."),
    Fragment("SYN-03", "Horario de contacto", "horario contacto franja ventana",
             "En este escenario ficticio, el horario de contacto es de lunes a viernes, de 10 a 16."),
    Fragment("SYN-04", "Derivación por reclamo", "derivar derivacion reclamo disputa supervisor",
             "Si el titular presenta un reclamo sobre el saldo simulado, derivá el caso a supervisión."),
    Fragment("SYN-05", "Excepciones simuladas", "excepcion dispensa aprobacion",
             "El supervisor documenta la justificación de la excepción simulada antes de aprobarla.",
             ("Supervisor",)),
    Fragment("SYN-06", "Registro de contacto", "registro contacto interaccion trazabilidad",
             "El registro ficticio de contacto incluye el canal usado y el resultado de la interacción."),
)


def tokens(text):
    normalized = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    return [word for word in re.findall(r"[a-z0-9]+", plain) if word not in STOP]


def vector(words):
    return Counter(ALIASES.get(word, word) for word in words)


def cosine(query, document):
    overlap = sum(count * document[word] for word, count in query.items())
    norm = math.sqrt(sum(count * count for count in query.values()) *
                     sum(count * count for count in document.values()))
    return overlap / norm if norm else 0.0


@dataclass(frozen=True)
class Hit:
    fragment: Fragment
    vector: float
    lexical: float
    score: float


@dataclass(frozen=True)
class Decision:
    status: str
    response: str
    hits: tuple[Hit, ...] = ()
    citations: tuple[str, ...] = ()


def decide(role, query, method):
    if role not in ROLES:
        return Decision("Denegado", DENIED)
    if method not in METHODS:
        raise ValueError("Método de recuperación desconocido")
    words = set(tokens(query))
    query_vector = vector(words)
    if role == "Gestor" and query_vector.keys() & RESTRICTED_INTENT:
        return Decision("Denegado", DENIED)

    hits = []
    for fragment in CORPUS:
        if role not in fragment.roles:
            continue
        keywords = set(tokens(fragment.keywords))
        dense = cosine(query_vector, vector(keywords))
        lexical = len(words & keywords) / len(words) if words else 0.0
        score = dense if method == "Vectorial" else 0.7 * dense + 0.3 * lexical
        if dense:
            hits.append(Hit(fragment, dense, lexical, score))
    ranked = tuple(sorted(hits, key=lambda hit: (-hit.score, hit.fragment.id))[:3])
    if not ranked or ranked[0].score < 0.30:
        return Decision("Abstención", ABSTAIN, ranked)
    best = ranked[0].fragment
    return Decision("Respondido", best.text, ranked, (best.id,))
