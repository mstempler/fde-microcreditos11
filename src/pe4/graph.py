import asyncio
import json
import operator
from typing import Annotated, TypedDict
from uuid import uuid4
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

class Estado(TypedDict, total=False):
    mensajes: Annotated[list[dict], operator.add]
    usuario: str
    pasos: int
    pendiente_aprobacion: bool
    plan: list[dict]
    indice: int
    accion: dict
    resultado: dict
    fin: str
    traza: Annotated[list[dict], operator.add]

def crear_grafo(checkpointer, backend, session, max_pasos=6, buscar=None, planner=None):
    if type(max_pasos) is not int or not 1 <= max_pasos <= 30:
        raise ValueError("MAX_PASOS debe estar entre 1 y 30")
    if buscar is None:
        from src.rag.busqueda import buscar as buscar_pe3
        buscar = buscar_pe3
    def decidir(s):
        pasos = s.get("pasos", 0)
        i = s.get("indice", 0)
        if pasos >= max_pasos:
            return {"fin": "limite", "traza": [{"nodo":"decidir","decision":"limite","pasos":pasos}]}
        if planner is None and i >= len(s.get("plan", [])):
            return {"fin":"completo"}
        try:
            action = planner(s) if planner else dict(s["plan"][i])
        except Exception as exc:
            backend.audit("planificador_error", {"tipo":type(exc).__name__})
            return {"fin":"error_planificador", "traza":[{"nodo":"decidir","error":type(exc).__name__}]}
        if action["tool"] == "responder":
            return {"fin":"completo", "traza":[{"nodo":"decidir","decision":"responder","motivo":action.get("motivo","Fin del plan")}] }
        if action["tool"] not in ("buscar_documentos", "leer_caso", "actualizar_caso"):
            return {"fin":"herramienta_denegada"}
        if action["tool"] == "actualizar_caso":
            action["args"]["operacion"] = action["args"].get("operacion", str(uuid4()))
        if hasattr(backend,"validar_accion"):
            try:
                action=backend.validar_accion(action,s)
            except PermissionError as exc:
                backend.audit("policy_denied",{"type":type(exc).__name__})
                return {"fin":"herramienta_denegada","traza":[{"nodo":"decidir","decision":"policy_denied"}]}
        return {"accion":action, "pasos":pasos+1, "pendiente_aprobacion":action["tool"]=="actualizar_caso",
                "traza":[{"nodo":"decidir","tool":action["tool"],"pasos":pasos+1,"motivo":action.get("motivo","Escenario reproducible")}]}
    def pedir_aprobacion(s):
        a = s["accion"]
        payload={"accion":a["tool"],"parametros":a["args"],"aprobador":"supervisor"}
        if hasattr(backend,"aprobar_firmada"):
            payload.update(solicitante=backend.auth.verify(backend.session,"session")["sub"],thread_id=backend.thread_id,autenticacion_requerida=True)
        decision = interrupt(payload)
        p = a["args"]
        if hasattr(backend,"aprobar_firmada"):
            try:
                review=backend.aprobar_firmada(p,decision)
                approved=review["approved"]
                visible_decision={"actor":review["actor"],"aprobar":approved,"autenticada":True}
            except PermissionError:
                approved=False
                visible_decision={"aprobar":False,"autenticada":False}
        else:
            valid = isinstance(decision, dict) and decision.get("actor")=="supervisor" and type(decision.get("aprobar")) is bool
            approved = valid and decision["aprobar"] is True
            backend.aprobar(p["operacion"], p["caso"], p["estado"], "supervisor", bool(approved))
            visible_decision=decision
        return {"mensajes":[
                    {"role":"assistant","content":"Solicito aprobación: " + json.dumps({"accion":a["tool"],"parametros":p},ensure_ascii=False)},
                    {"role":"user","content":json.dumps(visible_decision,ensure_ascii=False),"origen":"decision_de_reanudacion"}],
                "pendiente_aprobacion":False, "fin":"" if approved else "rechazado",
                "traza":[{"nodo":"pedir_aprobacion","aprobada":approved}]}
    async def ejecutar_herramienta(s):
        from src.pe4.client import llamar
        a = s["accion"]
        try:
            if a["tool"] == "buscar_documentos":
                result = {"fuentes":await asyncio.to_thread(buscar,a["args"]["consulta"], s["usuario"], k=3)}
            else:
                result = await llamar(session, a["tool"], a["args"])
        except Exception as exc:
            backend.audit("fallo", {"tipo":type(exc).__name__})
            return {"fin":"error_herramienta","traza":[{"nodo":"ejecutar_herramienta","error":type(exc).__name__}]}
        backend.audit("herramienta", {"tool":a["tool"]})
        return {"resultado":result, "indice":s.get("indice",0)+1,
                "traza":[{"nodo":"ejecutar_herramienta","tool":a["tool"],"resultado":result}]}
    def responder(s):
        fin = s.get("fin") or "completo"
        if fin == "limite":
            text = f"Derivación humana: se alcanzó el límite de {s['pasos']} pasos."
        elif fin == "rechazado":
            text = "La propuesta fue rechazada. No se ejecutó la escritura solicitada."
        elif fin != "completo":
            text = "No se completó la solicitud; requiere revisión humana. Motivo: " + fin
        else:
            parts = []
            for event in s.get("traza", []):
                if event.get("nodo") != "ejecutar_herramienta" or "resultado" not in event:
                    continue
                result = event["resultado"]
                if event.get("tool") == "buscar_documentos":
                    for source in result.get("fuentes", []):
                        parts.append(f"[{source['documento']}/{source['seccion']}] {source['texto']}")
                else:
                    data = result.get("structuredContent")
                    if not data:
                        chunks = [c.get("text","") for c in result.get("content",[]) if c.get("type")=="text"]
                        try:
                            data = json.loads("".join(chunks))
                        except (ValueError, TypeError):
                            data = None
                    if isinstance(data, dict) and "caso" in data and "estado" in data:
                        verb = "Actualización aprobada y ejecutada" if event["tool"]=="actualizar_caso" else "Estado consultado"
                        parts.append(f"{verb}: caso {data['caso']}, estado {data['estado']}.")
            text = "\n".join(parts) if parts else "La solicitud terminó sin ejecutar herramientas."
        return {"mensajes":[{"role":"assistant","content":text}],
                "traza":[{"nodo":"responder","fin":fin}]}
    g = StateGraph(Estado)
    for name, node in [("decidir",decidir),("pedir_aprobacion",pedir_aprobacion),("ejecutar_herramienta",ejecutar_herramienta),("responder",responder)]:
        g.add_node(name,node)
    g.add_edge(START,"decidir")
    g.add_conditional_edges("decidir",lambda s: "responder" if s.get("fin") else ("pedir_aprobacion" if s.get("pendiente_aprobacion") else "ejecutar_herramienta"),
                            ["responder","pedir_aprobacion","ejecutar_herramienta"])
    g.add_conditional_edges("pedir_aprobacion",lambda s:"responder" if s.get("fin") else "ejecutar_herramienta",["responder","ejecutar_herramienta"])
    g.add_edge("ejecutar_herramienta","decidir")
    g.add_edge("responder",END)
    return g.compile(checkpointer=checkpointer)
