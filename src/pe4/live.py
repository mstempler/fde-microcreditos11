"""Optional real-model validation. Only fictional case data reaches the provider."""
import asyncio
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from src.pe4.backend import Backend
from src.pe4.client import cliente
from src.pe4.graph import crear_grafo
from src.pe4.planner import Planificador

async def main():
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env")
    planner = Planificador()
    output = root / "evidencias" / "pe4" / "llm_real.json"
    results = {"datos":"Casos ficticios; decisiones humanas simuladas", "escenarios":[]}
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "backend.sqlite"
        cp = str(Path(tmp) / "checkpoint.sqlite")
        backend = Backend(db)
        async with cliente(db) as session:
            async with AsyncSqliteSaver.from_conn_string(cp) as saver:
                graph = crear_grafo(saver,backend,session,max_pasos=6,planner=planner,
                                   buscar=lambda *a,**k: [])
                for tid,consulta,approval in [
                    ("llm-lectura","Consulta el estado del caso ficticio MC-001 usando leer_caso y luego responde.",None),
                    ("llm-aprobar","Cambia el caso ficticio MC-001 al estado en_revision usando actualizar_caso. Solicita revision humana.",True),
                    ("llm-rechazar","Cambia el caso ficticio MC-001 al estado cerrado usando actualizar_caso. Solicita revision humana.",False)]:
                    config = {"configurable":{"thread_id":tid}}
                    before = backend.leer("MC-001")
                    first_call = len(planner.llamadas)
                    result = await graph.ainvoke({"mensajes":[{"role":"user","content":consulta}],
                        "usuario":"gestor","pasos":0,"indice":0,"pendiente_aprobacion":False,"fin":""},config)
                    pause = None
                    if approval is not None:
                        assert "__interrupt__" in result, "Falta pausa antes de escribir"
                        pause = result["__interrupt__"][0].value
                        assert backend.leer("MC-001") == before
                        result = await graph.ainvoke(Command(resume={"actor":"supervisor","aprobar":approval}),config)
                    after = backend.leer("MC-001")
                    if approval is True:
                        assert after["estado"]=="en_revision"
                    elif approval is False:
                        assert after==before and result["fin"]=="rechazado"
                    else:
                        assert any(x.get("tool")=="leer_caso" for x in result["traza"])
                    assert result["fin"] in ("completo","rechazado")
                    results["escenarios"].append({"thread_id":tid,"consulta":consulta,"antes":before,
                        "pausa":pause,"despues":after,"fin":result["fin"],"traza":result["traza"],
                        "llamadas":planner.llamadas[first_call:],"mensajes":result["mensajes"],"respuesta_final":result["mensajes"][-1]["content"]})
                    output.parent.mkdir(parents=True,exist_ok=True)
                    output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
                    print(json.dumps({"thread_id":tid,"fin":result["fin"],"llamadas":len(planner.llamadas)-first_call}))
if __name__=="__main__":
    asyncio.run(main())
