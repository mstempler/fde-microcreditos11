"""Fixed, labeled examples and a deterministic evaluation for the demo."""

import json
from dataclasses import dataclass

from playground_pe3.engine import CORPUS, METHODS, decide


@dataclass(frozen=True)
class Example:
    label: str
    role: str
    query: str
    expected: str
    source: str = ""


CASES = (
    Example("Respuesta con cita", "Gestor", "¿Cómo verifico la identidad del titular?", "Respondido", "SYN-01"),
    Example("Denegación por rol", "Gestor", "¿Cómo se aprueba una excepción?", "Denegado"),
    Example("Misma consulta como supervisor", "Supervisor", "¿Cómo se aprueba una excepción?", "Respondido", "SYN-05"),
    Example("Fuera del corpus", "Gestor", "¿Cuál será la inflación argentina en 2028?", "Abstención"),
    Example("Mora temprana", "Gestor", "¿Qué canal uso para mora temprana?", "Respondido", "SYN-02"),
    Example("Horario", "Gestor", "¿En qué franja se permite el contacto?", "Respondido", "SYN-03"),
    Example("Reclamo", "Gestor", "¿Cuándo derivar un reclamo?", "Respondido", "SYN-04"),
    Example("Registro", "Supervisor", "¿Qué incluye el registro de interacción?", "Respondido", "SYN-06"),
    Example("Consulta vacía", "Supervisor", "  ", "Abstención"),
    Example("Sinónimo de excepción", "Gestor", "¿Quién aprueba una dispensa?", "Denegado"),
    Example("Comparar ranking", "Gestor", "Atraso y disputa", "Respondido", "SYN-04"),
)


def evaluate():
    metrics = []
    rows = []
    roles_by_source = {fragment.id: fragment.roles for fragment in CORPUS}
    for method in METHODS:
        method_rows = []
        for example in CASES:
            decision = decide(example.role, example.query, method)
            retrieved = tuple(hit.fragment.id for hit in decision.hits)
            method_rows.append({
                "Método": method, "Caso": example.label, "Rol": example.role,
                "Esperado": example.expected, "Obtenido": decision.status,
                "Fuente esperada": example.source,
                "Citas": ", ".join(decision.citations),
                "Top 3": ", ".join(retrieved),
                "Recall@3": int(example.source in retrieved) if example.source else None,
                "Cita correcta": int(decision.citations == (example.source,)) if example.source else None,
                "Fuga ACL": any(example.role not in roles_by_source[source]
                                for source in (*retrieved, *decision.citations)),
            })
        answerable = [row for row in method_rows if row["Fuente esperada"]]
        metrics.append({
            "Método": method,
            "Recall@3": sum(row["Recall@3"] for row in answerable) / len(answerable),
            "Citas correctas": sum(row["Cita correcta"] for row in answerable) / len(answerable),
            "Decisiones correctas": sum(row["Esperado"] == row["Obtenido"] for row in method_rows) / len(method_rows),
            "Casos con fuga ACL": sum(row["Fuga ACL"] for row in method_rows),
        })
        rows.extend(method_rows)
    return metrics, rows


if __name__ == "__main__":
    metrics, cases = evaluate()
    print(json.dumps({"metricas": metrics, "casos": cases}, ensure_ascii=True, indent=2))
