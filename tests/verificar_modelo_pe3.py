import json

import chromadb
import httpx
from openai import OpenAI

from src.rag.consulta import consultar
from src.rag.ingesta import DB_PATH
from src.rag.respuesta import responder
from tests.verificar_integracion_pe3 import BASE


def ejecutar():
    coleccion = chromadb.PersistentClient(path=str(DB_PATH)).get_collection(
        "politicas_microcreditos_pe3"
    )
    datos = coleccion.get(include=["documents"])
    textos = dict(zip(datos["ids"], datos["documents"]))
    envios = []
    alterar = False

    def capturar(solicitud):
        assert solicitud.url.path == "/v1/responses"
        cuerpo = json.loads(solicitud.content)
        envios.append(cuerpo)
        texto = cuerpo["input"] + (" contenido inventado" if alterar else "")
        return httpx.Response(200, json={"output": [{
            "type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": texto, "annotations": []}],
        }]})

    with OpenAI(api_key="prueba-local", http_client=httpx.Client(
        transport=httpx.MockTransport(capturar)
    )) as cliente:
        datos = dict(entrada=BASE, consulta="prioridad de mora", usuario="gestor")
        resultado = consultar(datos, cliente=cliente)
        assert resultado["respuesta"] == textos["D01-MOR-01"]
        assert envios[-1]["input"] == textos["D01-MOR-01"]
        assert envios[-1]["store"] is False
        cuerpo = json.dumps(envios[-1], ensure_ascii=False)
        restringidos = [id_ for id_ in textos if id_.startswith(("D04-", "D05-", "D06-"))]
        assert restringidos
        for id_ in restringidos:
            assert id_ not in cuerpo and textos[id_] not in cuerpo

        for pregunta, rol, esperado in (
            ("hallazgo auditoría AC-17", "supervisor", "D04-AUD-17"),
            ("estrategia segmento SEG-X9", "direccion", "D05-EST-X9"),
        ):
            antes = len(envios)
            prohibido = consultar(dict(datos, consulta=pregunta), cliente=cliente)
            assert prohibido["requiere_humano"] and prohibido["fuentes"] == []
            assert prohibido["respuesta"] is None and len(envios) == antes
            permitido = consultar(dict(datos, consulta=pregunta, usuario=rol), cliente=cliente)
            assert len(envios) == antes + 1
            assert envios[-1]["input"] == textos[esperado]
            assert permitido["fuentes"][0]["fragmento_id"] == esperado

        alterar = True
        alterado = consultar(datos, cliente=cliente)
        assert alterado["requiere_humano"] and alterado["fuentes"] == []
        assert alterado["respuesta"] is None

    for dias, prioridad in (
        (0, "bloqueada"), (1, "baja"), (10, "baja"), (11, "media"),
        (20, "media"), (21, "alta"), (30, "alta"), (31, "bloqueada"),
    ):
        resultado = responder(dict(BASE, dias_mora=dias))
        salida = resultado["salida"]
        revisar = prioridad == "bloqueada"
        assert salida["prioridad"] == prioridad
        assert resultado["requiere_humano"] == salida["requiere_supervision"] == revisar
        assert salida["canal_recomendado"] == ("ninguno" if revisar else "whatsapp")
        assert {f["fragmento_id"] for f in resultado["fuentes"]} == (
            set() if revisar else {"D01-MOR-01", "D03-CAN-01"}
        )
    print("PROMPT PE3: ACL y fidelidad verificadas en el transporte HTTP simulado")
    print("MOR-01: 8/8 verificaciones de frontera aprobadas")


if __name__ == "__main__":
    ejecutar()

