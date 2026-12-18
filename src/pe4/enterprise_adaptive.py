"""Real LLM + PE3 RAG + MCP; two branches selected from observed case state."""
import argparse
import asyncio
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from src.pe4.enterprise_backend import EnterpriseBackend
from src.pe4.enterprise_fixture import setup
from src.pe4.enterprise_client import cliente
from src.pe4.graph import crear_grafo
from src.pe4.planner import Planificador

QUERY = ("El caso ficticio MC-001 tiene informacion contradictoria sobre permisos de contacto. "
         "Consulta su estado actual y la politica documental vigente sobre informacion contradictoria. "
         "Si la politica exige intervencion humana y el caso esta pendiente, propone pasarlo a en_revision. "
         "Si ya esta en_revision, informa que sigue en revision sin repetir el cambio. No autorices contacto.")

async def main(remote=False):
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env")
    from .egress import install,ProviderClient
    install()
    from openai import OpenAI
    planner = Planificador(client=OpenAI(http_client=ProviderClient(),max_retries=0,timeout=20))
    if remote:
        from src.pe4.rag_remote import RagRemoto
        buscar = RagRemoto(root/".runtime"/"enterprise_rag_bridge",timeout=900)
    else:
        from src.rag.busqueda import buscar
    evidence = {"consulta":QUERY,"datos":"Cuentas de prueba autenticadas; decisiones de revisión firmadas como fixture; LLM real",
                "transporte_rag":"PE3 en GitHub Actions mediante RPC de archivos" if remote else "PE3 local", "escenarios":[]}
    output = root / "evidencias" / "pe4" / "enterprise_adaptativo.json"
    with tempfile.TemporaryDirectory() as tmp:
        plain,password,requester,reviewer,*_=setup(tmp)
        async with cliente(plain.path,requester,"enterprise-adaptive") as session:
            async with AsyncSqliteSaver.from_conn_string(str(Path(tmp)/"checkpoint.sqlite")) as saver:
                for tid,should_write in [("enterprise-adaptive-pending",True),("enterprise-adaptive-reviewed",False)]:
                    backend=EnterpriseBackend(plain.path,requester,tid,[("MC-001","en_revision")])
                    session.thread=tid
                    graph=crear_grafo(saver,backend,session,max_pasos=6,buscar=buscar,planner=planner)
                    config = {"configurable":{"thread_id":tid}}
                    before = backend.leer("MC-001")
                    first_call = len(planner.llamadas)
                    with backend.connect() as c:
                        ops_before = c.execute("SELECT count(*) FROM operations_v1").fetchone()[0]
                    result = await graph.ainvoke({"mensajes":[{"role":"user","content":QUERY}],
                        "usuario":"gestor","pasos":0,"indice":0,"pendiente_aprobacion":False,"fin":""},config)
                    paused = None
                    if should_write:
                        assert "__interrupt__" in result, "Falta propuesta y pausa"
                        paused = result["__interrupt__"][0].value
                        assert backend.leer("MC-001")==before
                        result = await graph.ainvoke(Command(resume=backend.emitir_decision(paused["parametros"],True,reviewer)),config)
                    else:
                        assert "__interrupt__" not in result, "No debe proponer repetir el cambio"
                    executed = [x for x in result["traza"] if x.get("nodo")=="ejecutar_herramienta" and "resultado" in x]
                    tools = [x["tool"] for x in executed]
                    assert "buscar_documentos" in tools and "leer_caso" in tools
                    sources = [f for x in executed for f in x["resultado"].get("fuentes",[])]
                    assert any(f["seccion"]=="RES-02" for f in sources), "Falta politica aplicable"
                    assert ("actualizar_caso" in tools)==should_write
                    assert result["fin"]=="completo" and backend.leer("MC-001")["estado"]=="en_revision"
                    with backend.connect() as c:
                        ops_after = c.execute("SELECT count(*) FROM operations_v1").fetchone()[0]
                    assert ops_after-ops_before==int(should_write)
                    record = {"thread_id":tid,"antes":before,"despues":backend.leer("MC-001"),
                              "pausa":paused,"fin":result["fin"],"herramientas_ejecutadas":tools,
                              "operaciones_antes":ops_before,"operaciones_despues":ops_after,
                              "mensajes":result["mensajes"],"respuesta_final":result["mensajes"][-1]["content"],
                              "traza":result["traza"],"llamadas":planner.llamadas[first_call:]}
                    evidence["escenarios"].append(record)
                    if remote:
                        evidence["rag_remoto"] = buscar.llamadas
                    output.parent.mkdir(parents=True,exist_ok=True)
                    serialized=json.dumps(evidence,ensure_ascii=False,indent=2)
                    assert password not in serialized and requester not in serialized and reviewer not in serialized
                    output.write_text(serialized,encoding="utf-8")
                    print(json.dumps({"thread_id":tid,"herramientas":tools,"operaciones_nuevas":ops_after-ops_before}))
if __name__=="__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--rag-remoto",action="store_true")
    asyncio.run(main(remote=args.parse_args().rag_remoto))
