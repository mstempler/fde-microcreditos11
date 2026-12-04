from pydantic import Field

from src.contratos import (
    Entrada, Salida, Canal, Prioridad, TipoConsulta
)
from src.motor import validar_reglas_negocio
from src.rag.busqueda import buscar
from src.rag.ingesta import ROLES


class EntradaGestionPE3(Entrada):
    dias_mora: int = Field(ge=0)


def responder(entrada, usuario="gestor"):
    if usuario not in ROLES:
        raise PermissionError("Rol no autorizado")

    if isinstance(entrada, Entrada):
        entrada = entrada.model_dump()
    entrada = EntradaGestionPE3.model_validate(entrada)

    consulta = (
        f"Clasificación y prioridad de mora de "
        f"{entrada.dias_mora} días; "
        f"restricciones de contacto; "
        f"canales autorizados."
    )

    evidencias = buscar(consulta, usuario, k=8)

    fuentes = [
        {
            "documento": e["documento"],
            "fragmento_id": e["fragmento_id"],
            "seccion": e["seccion"],
        }
        for e in evidencias
        if e["seccion"] in ("MOR-01", "CAN-01")
    ]

    secciones = {e["seccion"] for e in evidencias}

    observacion = entrada.observaciones.strip()

    # PE3: abstención conservadora ante solicitudes abiertas.
    # La entrada estructurada no representa una pregunta RAG general.
    # Política conservadora: observaciones con solicitudes
    # informativas se derivan a revisión humana.
    # Las preguntas documentales usan consultar().
    import re
    import unicodedata

    normalizada = unicodedata.normalize(
        "NFKD", observacion.lower()
    )
    normalizada = "".join(
        c for c in normalizada
        if not unicodedata.combining(c)
    )

    solicitud_abierta = bool(
        re.search(
            r"[?¿]|\b(solicita|solicitan|informar|"
            r"consultar|conocer|averiguar|pregunta|"
            r"cuanto|cuando|cual|inflacion|deuda real|"
            r"saldo real)\b",
            normalizada,
        )
    )

    bloqueado = (
        entrada.contacto_prohibido
        or entrada.tipo_consulta != TipoConsulta.COBRANZA
        or solicitud_abierta
        or not 1 <= entrada.dias_mora <= 30
    )

    if bloqueado:
        salida = Salida(
            caso_id=entrada.caso_id,
            prioridad=Prioridad.BLOQUEADA,
            canal_recomendado=Canal.NINGUNO,
            fundamento=(
                "El caso presenta una restricción, una consulta "
                "sin evidencia suficiente o requiere revisión humana."
            ),
            requiere_supervision=True,
            confianza=1.0,
        )
        requiere_humano = True

    elif "MOR-01" not in secciones or "CAN-01" not in secciones:
        salida = Salida(
            caso_id=entrada.caso_id,
            prioridad=Prioridad.BLOQUEADA,
            canal_recomendado=Canal.NINGUNO,
            fundamento=(
                "No se recuperó evidencia documental suficiente "
                "para recomendar una gestión segura."
            ),
            requiere_supervision=True,
            confianza=0.0,
        )
        requiere_humano = True

    else:
        dias = entrada.dias_mora

        if dias <= 10:
            prioridad = Prioridad.BAJA
        elif dias <= 20:
            prioridad = Prioridad.MEDIA
        else:
            prioridad = Prioridad.ALTA

        preferencia = (
            Canal.WHATSAPP,
            Canal.EMAIL,
            Canal.TELEFONO,
        )

        canal = next(
            (
                c for c in preferencia
                if c in entrada.canales_habilitados
            ),
            Canal.NINGUNO,
        )

        requiere_humano = canal == Canal.NINGUNO

        salida = Salida(
            caso_id=entrada.caso_id,
            prioridad=prioridad,
            canal_recomendado=canal,
            fundamento=(
                f"Según D01/MOR-01, una mora de {dias} días "
                f"corresponde a prioridad {prioridad.value}. "
                "D03/CAN-01 establece los canales posibles, "
                "sujetos a autorización y restricciones."
            ),
            requiere_supervision=requiere_humano,
            confianza=0.9 if not requiere_humano else 0.0,
        )

    errores = validar_reglas_negocio(entrada, salida)
    if errores:
        raise ValueError(f"Reglas de negocio: {errores}")

    # Sin evidencia suficiente, no atribuir fuentes.
    if requiere_humano:
        fuentes = []

    return {
        "ok": True,
        "salida": salida.model_dump(mode="json"),
        "fuentes": fuentes,
        "requiere_humano": requiere_humano,
    }
