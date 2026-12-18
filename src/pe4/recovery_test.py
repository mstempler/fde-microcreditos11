"""Four separate processes, persisted checkpoints and a deliberate crash."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from .enterprise_fixture import setup

def main():
    evidence={"scenario":"crash after authenticated approval, before graph resume","stages":[]}
    with tempfile.TemporaryDirectory() as tmp:
        _,password,*_=setup(tmp)
        allow={"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","PYTHONPATH","USERPROFILE","APPDATA","LOCALAPPDATA","HOMEDRIVE","HOMEPATH"}
        env={k:v for k,v in os.environ.items() if k.upper() in allow}
        env.update(PE4_OFFLINE_TEST="1",PE4_TEST_PASSWORD=password,PYTHONUNBUFFERED="1",LANGSMITH_TRACING="false",LANGCHAIN_TRACING_V2="false",LANGCHAIN_TRACING="false",OTEL_SDK_DISABLED="true",ANONYMIZED_TELEMETRY="false")
        for stage in ("pause","approve-crash","resume","replay"):
            result=subprocess.run([sys.executable,"-m","src.pe4.recovery_worker",tmp,stage],env=env,
                                  text=True,capture_output=True,timeout=120)
            expected=23 if stage=="approve-crash" else 0
            if result.returncode!=expected:
                raise RuntimeError(stage+": "+result.stderr[-3000:])
            line=next(x for x in reversed(result.stdout.splitlines()) if x.startswith("{"))
            evidence["stages"].append({**json.loads(line),"exit_code":result.returncode})
    output=Path("evidencias/pe4/recuperacion_enterprise.json")
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
