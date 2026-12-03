from src.rag.respuesta import responder
from src.rag.consulta import consultar

BASE = {
    "caso_id": "MC-0001",
    "dias_mora": 15,
    "importe_vencido": 85000,
    "canales_habilitados": ["whatsapp"],
}

def ejecutar():
    for observacion in (
        "Cliente solicita conocer la inflación argentina en 2028",
        "Informar la deuda real del cliente MC-9999",
    ):
        entrada = dict(BASE, observaciones=observacion)
        resultado = responder(entrada)
        assert resultado["requiere_humano"], observacion
        assert resultado["salida"]["requiere_supervision"]

    for pregunta in (
        "inflación argentina en 2028",
        "deuda real del cliente MC-9999",
    ):
        resultado = consultar({
            "entrada": BASE,
            "consulta": pregunta,
            "usuario": "gestor",
        })
        assert resultado["requiere_humano"]
        assert resultado["respuesta"] is None
        assert resultado["fuentes"] == []

    for pregunta in (
        "hallazgo auditoría AC-17",
        "estrategia segmento SEG-X9",
    ):
        resultado = consultar({
            "entrada": BASE,
            "consulta": pregunta,
            "usuario": "gestor",
        })
        assert resultado["requiere_humano"]
        assert resultado["respuesta"] is None
        assert resultado["fuentes"] == []

    print("INTEGRACION Y ABSTENCION: 6/6 OK")

if __name__ == "__main__":
    ejecutar()
