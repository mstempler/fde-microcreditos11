"""Bootstrap after event-loop creation; graph and MCP remain offline."""
import asyncio
import json
import os
from pathlib import Path

async def main():
    for name in ["LANGSMITH_TRACING","LANGCHAIN_TRACING","LANGCHAIN_TRACING_V2","ANONYMIZED_TELEMETRY"]:
        os.environ[name]="false"
    os.environ["LANGSMITH_TEST_TRACKING"]="false"
    os.environ["OTEL_SDK_DISABLED"]="true"
    from src.pe4.offline import install,attempts
    install()
    from src.pe4.enterprise_adaptive import main as scenario
    try:
        await scenario(remote=True)
    finally:
        target=Path("evidencias/pe4/incidente_egreso.json")
        target.write_text(json.dumps({"host_policy":"deny_all_network","mcp_policy":"deny_all_network",
         "provider_policy":"isolated_python_-I_stdlib_fixed_https_no_redirect",
         "provider_destination":"https://api.openai.com/v1/responses",
         "host_blocked_network_attempts":attempts,
         "optional_telemetry_enabled":False},indent=2),encoding="utf-8")
if __name__=="__main__": asyncio.run(main())
