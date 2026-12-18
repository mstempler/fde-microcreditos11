"""Enterprise stdio MCP v1; sessions are injected by the trusted host."""
import os
from typing import Annotated
from pydantic import Field
from mcp.server.fastmcp import FastMCP
from .enterprise_backend import EnterpriseBackend
from .contracts import Case, Receipt, State

mcp=FastMCP("MicroCreditos11-enterprise-v1")
def backend(): return EnterpriseBackend(os.environ["PE4_ENTERPRISE_DB"])
@mcp.tool()
def leer_caso(caso: str, sesion: str, thread_id: str) -> Case:
    """Read an authorized case using an authenticated identity and owned thread."""
    return Case(**backend().leer(caso,sesion,thread_id))
@mcp.tool()
def actualizar_caso(operacion: str, caso: str, estado: State,
                    version_esperada: Annotated[int,Field(strict=True,ge=0)],
                    sesion: str, thread_id: str) -> Receipt:
    """Apply a signed approval once, with expected-version concurrency control."""
    return Receipt(**backend().escribir(operacion,caso,estado,version_esperada,sesion,thread_id))
async def serve():
    if os.environ.get("PE4_OFFLINE_TEST")=="1":
        from .offline import install
        install()
    await mcp.run_stdio_async()
if __name__=="__main__":
    import asyncio
    asyncio.run(serve())
