"""Private stdio MCP server. Approval ledger is never exposed as a tool."""
import os
from typing import Literal
from mcp.server.fastmcp import FastMCP
from src.pe4.backend import Backend
mcp = FastMCP("MicroCreditos11")
def backend():
    return Backend(os.environ.get("PE4_DB", ".runtime/pe4.sqlite"))
@mcp.tool()
def leer_caso(caso: str) -> dict:
    """Lee el estado de un caso sintético, sin modificarlo."""
    return backend().leer(caso)
@mcp.tool()
def actualizar_caso(operacion: str, caso: str, estado: Literal["pendiente", "en_revision", "cerrado"]) -> dict:
    """Actualiza un caso únicamente con aprobación registrada y vinculada."""
    return backend().escribir(operacion, caso, estado)
if __name__ == "__main__":
    mcp.run(transport="stdio")
