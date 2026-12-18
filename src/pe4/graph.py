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
            return {"fin":"completo"}
        if action["tool"] not in ("buscar_documentos", "leer_caso", "actualizar_caso"):
            return {"fin":"herramienta_denegada"}
        if action["tool"] == "actualizar_caso":
            action["args"]["operacion"] = action["args"].get("operacion", str(uuid4()))
        return {"accion":action, "pasos":pasos+1, "pendiente_aprobacion":action["tool"]=="actualizar_caso",
                "traza":[{"nodo":"decidir","tool":action["tool"],"pasos":pasos+1,"motivo":action.get("motivo","Escenario reproducible")}]}
    def pedir_aprobacion(s):
        a = s["accion"]
        decision = interrupt({"accion":a["tool"], "parametros":a["args"], "aprobador":"supervisor"})
        valid = isinstance(decision, dict) and decision.get("actor")=="supervisor" and type(decision.get("aprobar")) is bool
        approved = valid and decision["aprobar"] is True
        p = a["args"]
        backend.aprobar(p["operacion"], p["caso"], p["estado"], "supervisor", bool(approved))
        return {"pendiente_aprobacion":False, "fin":"" if approved else "rechazado",
                "traza":[{"nodo":"pedir_aprobacion","aprobada":approved}]}
    async def ejecutar_herramienta(s):
        from src.pe4.client import llamar
        a = s["accion"]
        try:
            if a["tool"] == "buscar_documentos":
                result = {"fuentes":buscar(a["args"]["consulta"], s["usuario"], k=3)}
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
        return {"mensajes":[{"role":"assistant","content": "Derivación humana: límite de pasos." if fin=="limite" else (fin + ": " + str(s.get("resultado", {})))}],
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
