"""File RPC for an actual PE3 retrieval executed in GitHub Actions."""
import json
import time
from pathlib import Path
from uuid import uuid4

class RagRemoto:
    def __init__(self, directory, timeout=300):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True,exist_ok=True)
        self.timeout = timeout
        self.llamadas = []
    def __call__(self, consulta, usuario, k=3):
        request = {"id":str(uuid4()),"consulta":consulta,"usuario":usuario,"k":k}
        target = self.directory / (request["id"]+".request.json")
        target.write_text(json.dumps(request,ensure_ascii=False,indent=2),encoding="utf-8")
        response_path = self.directory / (request["id"]+".response.json")
        print("RAG_REMOTO_SOLICITADO "+request["id"],flush=True)
        deadline = time.monotonic()+self.timeout
        while not response_path.exists():
            if time.monotonic()>deadline:
                raise TimeoutError("No llegó la respuesta del RAG remoto")
            time.sleep(0.25)
        data = json.loads(response_path.read_text(encoding="utf-8"))
        for field in ("id","consulta","usuario","k"):
            if data.get(field)!=request[field]:
                raise ValueError("La respuesta RAG no corresponde a la solicitud")
        if not data.get("ci",{}).get("run_id"):
            raise ValueError("Falta procedencia de ejecución CI")
        self.llamadas.append({"solicitud":request,"ci":data["ci"],"fuentes":data["fuentes"]})
        return data["fuentes"]
