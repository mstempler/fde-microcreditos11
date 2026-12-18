"""Fault-injection worker. Exit 23 deliberately models a process crash."""
import asyncio
import json
import os
import sys
from pathlib import Path
from .enterprise_backend import EnterpriseBackend

async def main(root,stage):
    from .offline import install
    install()
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    from langgraph.types import Command
    from .enterprise_client import cliente
    from .graph import crear_grafo
    root=Path(root)
    plain=EnterpriseBackend(root/"business.sqlite")
    password=os.environ["PE4_TEST_PASSWORD"]
    session=plain.login("requester",password)
    review=plain.login("reviewer",password)
    b=EnterpriseBackend(root/"business.sqlite",session,"recovery-thread",[("MC-001","en_revision")])
    config={"configurable":{"thread_id":b.thread_id}}
    async with cliente(b.path,session,b.thread_id) as tools:
        async with AsyncSqliteSaver.from_conn_string(str(root/"checkpoint.sqlite")) as saver:
            graph=crear_grafo(saver,b,tools,buscar=lambda *a,**k: [])
            if stage=="pause":
                result=await graph.ainvoke({"mensajes":[{"role":"user","content":"Revisar MC-001 y proponer en_revision"}],
                    "usuario":"gestor","pasos":0,"indice":0,"fin":"","pendiente_aprobacion":False,
                    "plan":[{"tool":"leer_caso","args":{"caso":"MC-001"}},
                            {"tool":"actualizar_caso","args":{"caso":"MC-001","estado":"en_revision"}}]},config)
                assert "__interrupt__" in result
                assert b.leer("MC-001")["version"]==0
                print(json.dumps({"stage":stage,"thread_id":b.thread_id,"paused":True,"version":0}),flush=True)
            elif stage=="approve-crash":
                snapshot=await graph.aget_state(config)
                params=snapshot.values["accion"]["args"]
                token=b.emitir_decision(params,True,review)
                b.aprobar_firmada(params,token)
                print(json.dumps({"stage":stage,"approval_committed":True,"thread_id":b.thread_id}),flush=True)
                os._exit(23)
            elif stage=="resume":
                snapshot=await graph.aget_state(config)
                params=snapshot.values["accion"]["args"]
                result=await graph.ainvoke(Command(resume=b.emitir_decision(params,True,review)),config)
                assert result["fin"]=="completo"
                assert b.leer("MC-001")["version"]==1
                print(json.dumps({"stage":stage,"thread_id":b.thread_id,"version":1,"fin":result["fin"]}),flush=True)
            elif stage=="replay":
                result=await graph.ainvoke(None,config)
                with b.connect() as c: writes=c.execute("SELECT count(*) FROM audit_v1 WHERE event='write_executed'").fetchone()[0]
                assert writes==1 and b.leer("MC-001")["version"]==1 and b.verify_audit()
                print(json.dumps({"stage":stage,"thread_id":b.thread_id,"write_events":writes,"version":1,"audit_valid":True}),flush=True)
if __name__=="__main__": asyncio.run(main(sys.argv[1],sys.argv[2]))
