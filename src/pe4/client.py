import os
import sys
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

@asynccontextmanager
async def cliente(db):
    env = dict(os.environ, PE4_DB=str(db))
    params = StdioServerParameters(command=sys.executable, args=["-m", "src.pe4.server"], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session
async def llamar(session, nombre, parametros):
    result = await session.call_tool(nombre, parametros)
    if result.isError:
        raise RuntimeError(str(result.content))
    return result.model_dump(mode="json")
