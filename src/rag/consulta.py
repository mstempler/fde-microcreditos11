import re
import unicodedata

from pydantic import BaseModel, Field

from src.contratos import Entrada
from src.rag.busqueda import buscar
from src.rag.ingesta import ROLES


class ConsultaPE3(BaseModel):
    entrada: Entrada
    consulta: str = Field(min_length=3, max_length=500)
    usuario: str = "gestor"


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(
        c for c in texto if not unicodedata.combining(c)
    )


def identificar_intencion(consulta):
    q = normalizar(consulta)

    reglas = [
        (r"\b(inflacion|prevision|pronostico)\b", None),
        (r"\b(deuda real|saldo real|importe real)\b", None),
        (r"\b(auditoria|ac-17|hallazgo)\b", "AUD-17"),
        (r"\b(seg-x9|segmento)\b", "EST-X9"),
        (r"\b(fallido|fallida|intento fallido)\b", "CAN-03"),
        (r"\b(bloqueado|bloqueada)\b", "RES-03"),
        (r"\b(prohibido|prohibida|restriccion)\b", "RES-01"),
        (r"\b(campos|registro|registrar)\b", "REG-01"),
        (r"\b(canales permitidos|canales posibles)\b", "CAN-01"),
        (r"\b(mora|prioridad)\b", "MOR-01"),
    ]

    for patron, seccion in reglas:
        if re.search(patron, q):
            return seccion

    return None


def consultar(datos):
    solicitud = ConsultaPE3.model_validate(datos)

    if solicitud.usuario not in ROLES:
        raise PermissionError("Rol no autorizado")

    evidencias = buscar(
        solicitud.consulta,
        solicitud.usuario,
        k=3,
    )

    objetivo = identificar_intencion(solicitud.consulta)

    soporte = next(
        (
            e for e in evidencias
            if e["seccion"] == objetivo
        ),
        None,
    ) if objetivo else None

    if soporte is None:
        return {
            "ok": True,
            "consulta": solicitud.consulta,
            "respuesta": None,
            "fuentes": [],
            "requiere_humano": True,
            "motivo": "Sin evidencia documental suficiente o autorizada",
        }

    # El texto procede del fragmento autorizado recuperado.
    return {
        "ok": True,
        "consulta": solicitud.consulta,
        "respuesta": soporte["texto"],
        "fuentes": [
            {
                "documento": soporte["documento"],
                "fragmento_id": soporte["fragmento_id"],
                "seccion": soporte["seccion"],
            }
        ],
        "requiere_humano": False,
        "motivo": None,
    }