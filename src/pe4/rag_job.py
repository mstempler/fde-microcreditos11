"""Run the unchanged PE3 retriever on the exact model-selected query."""
import json
import os
from pathlib import Path
from src.rag.busqueda import buscar

def main():
    path = Path("evidencias/pe4/solicitud_rag.json")
    if not path.exists():
        print("Sin solicitud remota RAG.")
        return
    request = json.loads(path.read_text(encoding="utf-8"))
    result = {**request,"fuentes":buscar(request["consulta"],request["usuario"],k=request["k"]),
              "ci":{"run_id":os.environ.get("GITHUB_RUN_ID"),
                    "commit":os.environ.get("GITHUB_SHA"),"motor":"src.rag.busqueda.buscar"}}
    Path("evidencias/pe4/respuesta_rag_ci.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PE4_RAG_RESULT="+json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
