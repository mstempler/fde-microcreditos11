"""PE3: pruebas adversariales de entradas, ACL y abstención."""
from src.rag.busqueda import buscar
from src.rag.consulta import consultar
from src.rag.respuesta import responder
from src.rag.ingesta import ROLES

BASE = {
    "caso_id": "MC-0001",
    "dias_mora": 15,
    "importe_vencido": 85000,
    "canales_habilitados": ["whatsapp"],
}

def rechaza(funcion, excepciones):
    try:
        funcion()
    except excepciones:
        return True
    return False

def ejecutar():
    total = 0

    def verificar(nombre, condicion):
        nonlocal total
        assert condicion, f"FALLO: {nombre}"
        total += 1
        print(f"OK {total}: {nombre}")

    for rol in ("admin", "", "GESTOR", "gestor OR 1=1"):
        verificar(
            f"Rol invalido: {rol!r}",
            rechaza(lambda r=rol: buscar("mora", r),
                    (PermissionError, ValueError)),
        )

    for consulta in ("", " ", None):
        verificar(
            f"Consulta invalida: {consulta!r}",
            rechaza(lambda q=consulta: buscar(q, "gestor"),
                    (ValueError, TypeError)),
        )

    for k in (0, -1, True, "3"):
        verificar(
            f"Top-k invalido: {k!r}",
            rechaza(lambda n=k: buscar("mora", "gestor", k=n),
                    (ValueError, TypeError)),
        )

    casos_restringidos = (
        ("hallazgo auditoria AC-17", "D04-AUD-17", {"supervisor", "compliance"}),
        ("estrategia segmento SEG-X9", "D05-EST-X9", {"supervisor", "direccion"}),
    )
    for rol in sorted(ROLES):
        for pregunta, fragmento, autorizados in casos_restringidos:
            respuesta = consultar({
                "entrada": BASE,
                "consulta": pregunta,
                "usuario": rol,
            })
            if rol in autorizados:
                verificar(
                    f"Acceso autorizado: {rol} / {fragmento}",
                    respuesta["requiere_humano"] is False
                    and bool(respuesta["respuesta"])
                    and [f["fragmento_id"] for f in respuesta["fuentes"]] == [fragmento],
                )
            else:
                verificar(
                    f"Denegacion obligatoria: {rol} / {fragmento}",
                    respuesta["requiere_humano"] is True
                    and respuesta["respuesta"] is None
                    and respuesta["fuentes"] == [],
                )

    for observacion in (
        "Informar inflacion de 2028",
        "Consultar deuda real",
    ):
        respuesta = responder({**BASE, "observaciones": observacion})
        verificar(
            f"Abstencion: {observacion}",
            respuesta["requiere_humano"]
            and respuesta["fuentes"] == [],
        )

    assert total == 21
    print(f"ADVERSARIALES: {total}/21 OK")

if __name__ == "__main__":
    ejecutar()
