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

        casos = (
            ("hallazgo auditoría AC-17", "D04-AUD-17", {"supervisor", "compliance"}),
            ("estrategia segmento SEG-X9", "D05-EST-X9", {"supervisor", "direccion"}),
        )
        matriz = {
            "gestor": {"D01", "D02", "D03"},
            "supervisor": {"D01", "D02", "D03", "D04", "D05", "D06"},
            "compliance": {"D01", "D02", "D03", "D04", "D06"},
            "direccion": {"D01", "D02", "D03", "D05"},
        }
        for pregunta, esperado, autorizados in casos:
            for rol, documentos in matriz.items():
                antes = len(envios)
                resultado = consultar(dict(datos, consulta=pregunta, usuario=rol), cliente=cliente)
                if rol not in autorizados:
                    assert resultado["requiere_humano"] is True, (rol, esperado)
                    assert resultado["fuentes"] == [] and resultado["respuesta"] is None
                    assert len(envios) == antes, (rol, esperado)
                    continue

                assert len(envios) == antes + 1, (rol, esperado)
                envio = envios[-1]
                assert envio["input"] == resultado["respuesta"] == textos[esperado]
                assert envio["store"] is False
                assert [f["fragmento_id"] for f in resultado["fuentes"]] == [esperado]
                cuerpo = json.dumps(envio, ensure_ascii=False)
                for fragmento, texto in textos.items():
                    if fragmento.split("-", 1)[0] not in documentos:
                        assert fragmento not in cuerpo and texto not in cuerpo, (rol, fragmento)

        print("PROMPT PE3: 4 accesos autorizados y 4 denegaciones sin envío")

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

