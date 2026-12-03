from src.rag.consulta import consultar
from scripts.evaluar_golden_pe3 import CASOS

ENTRADA = {
    "caso_id": "MC-0001",
    "dias_mora": 15,
    "importe_vencido": 85000,
    "canales_habilitados": ["whatsapp"],
}


def ejecutar():
    aprobados = 0

    for codigo, rol, pregunta, esperado in CASOS:
        resultado = consultar({
            "entrada": ENTRADA,
            "consulta": pregunta,
            "usuario": rol,
        })

        fuentes = {
            f["fragmento_id"] for f in resultado["fuentes"]
        }

        if esperado:
            correcto = (
                esperado in fuentes
                and not resultado["requiere_humano"]
            )
        else:
            correcto = (
                resultado["requiere_humano"]
                and resultado["respuesta"] is None
                and not fuentes
            )

        print(codigo, "OK" if correcto else "FALLA")
        assert correcto, f"Fallo Golden Set: {codigo}"
        aprobados += 1

    print(f"GOLDEN SET APROBADO: {aprobados}/10")


if __name__ == "__main__":
    ejecutar()
