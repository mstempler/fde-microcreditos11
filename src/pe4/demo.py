"""Real stdio MCP and durable checkpoints; no provider credentials."""
import asyncio
import json
import tempfile
from pathlib import Path
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from src.pe4.backend import Backend
from src.pe4.client import cliente, llamar
from src.pe4.graph import crear_grafo

async def main():
    output = Path("evidencias/pe4")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp)/"backend.sqlite"
        cp = str(Path(tmp)/"checkpoint.sqlite")
        backend = Backend(db)
        evidence = {}
        async with cliente(db) as session:
            # Direct protocol bypass attempts must fail even outside the graph.
            denied = await session.call_tool("actualizar_caso", {"operacion":"sin-aprobacion","caso":"MC-001","estado":"cerrado"})
            assert denied.isError
            malformed = await session.call_tool("actualizar_caso", {"operacion":"x","caso":"MC-001","estado":"inventado"})
            assert malformed.isError
            evidence["adversarial_mcp"] = {"sin_aprobacion":denied.model_dump(mode="json"),"estado_invalido":malformed.model_dump(mode="json")}
            evidence["mcp"] = {"tools/list":(await session.list_tools()).model_dump(mode="json"),
                               "tools/call":await llamar(session,"leer_caso",{"caso":"MC-001"})}
            async with AsyncSqliteSaver.from_conn_string(cp) as saver:
                graph = crear_grafo(saver,backend,session,max_pasos=3)
                output.joinpath("grafo.mmd").write_text(graph.get_graph().draw_mermaid(),encoding="utf-8")
                cases = [
                    ("consulta_documental",[{"tool":"buscar_documentos","args":{"consulta":"prioridad por mora"}}],None),
                    ("consulta_sistema",[{"tool":"leer_caso","args":{"caso":"MC-001"}}],None),
                    ("escritura_aprobada",[{"tool":"actualizar_caso","args":{"caso":"MC-001","estado":"en_revision"}}],True),
                    ("escritura_rechazada",[{"tool":"actualizar_caso","args":{"caso":"MC-001","estado":"cerrado"}}],False),
                    ("limite",[{"tool":"leer_caso","args":{"caso":"MC-001"}}]*4,None)]
                prompts = ["¿Qué prioridad corresponde a una mora?", "Consultá el caso MC-001.",
                           "Pasá MC-001 a en_revision.", "Cerrá MC-001.", "Consultá cuatro veces MC-001."]
                for (tid,plan,approval), prompt in zip(cases, prompts):
                    config = {"configurable":{"thread_id":tid}}
                    before = backend.leer("MC-001")
                    state = {"mensajes":[{"role":"user","content":prompt}],"usuario":"gestor",
                             "pasos":0,"indice":0,"pendiente_aprobacion":False,"plan":plan,"fin":""}
                    result = await graph.ainvoke(state,config)
                    paused = None
                    if approval is not None:
                        assert "__interrupt__" in result
                        assert backend.leer("MC-001") == before
                        paused = {"thread_id":tid,"interrupt":result["__interrupt__"][0].value,
                                  "sin_escritura":True}
                        # Rebuild graph using the persisted checkpoint, same thread.
                        async with AsyncSqliteSaver.from_conn_string(cp) as new_saver:
                            resumed_graph = crear_grafo(new_saver,backend,session,max_pasos=3)
                            recovered = await resumed_graph.aget_state(config)
                            assert recovered.next == ("pedir_aprobacion",)
                            result = await resumed_graph.ainvoke(Command(resume={"actor":"supervisor","aprobar":approval}),config)
                    evidence[tid] = {"thread_id":tid,"consulta":prompt,"pausa":paused,"traza":result["traza"],
                                     "antes":before,"despues":backend.leer("MC-001"),"fin":result["fin"],"mensajes":result["mensajes"],"respuesta_final":result["mensajes"][-1]["content"]}
                    if tid=="consulta_documental":
                        assert result["resultado"]["fuentes"], "RAG debe devolver evidencia"
                    if approval is True:
                        assert backend.leer("MC-001")["estado"]=="en_revision"
                    if approval is False:
                        assert backend.leer("MC-001") == before
                    if tid=="limite":
                        assert result["pasos"]==3 and result["fin"]=="limite"
                with backend.connect() as c:
                    evidence["auditoria"] = c.execute("SELECT evento,detalle FROM auditoria ORDER BY seq").fetchall()
        output.joinpath("conversaciones.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(evidence,ensure_ascii=False,indent=2))
if __name__=="__main__":
    asyncio.run(main())
