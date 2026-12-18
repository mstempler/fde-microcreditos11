import os
import sys
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class Session:
    def __init__(self,raw,token,thread):
        self.raw,self.token,self.thread=raw,token,thread
    async def call_tool(self,name,args):
        return await self.raw.call_tool(name,{**args,"sesion":self.token,"thread_id":self.thread})
    async def list_tools(self): return await self.raw.list_tools()

@asynccontextmanager
async def cliente(db,token,thread):
    allow={"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","PYTHONPATH","PYTHONUNBUFFERED","USERPROFILE","APPDATA","LOCALAPPDATA","HOMEDRIVE","HOMEPATH"}
    env={k:v for k,v in os.environ.items() if k.upper() in allow}
    env["PE4_ENTERPRISE_DB"]=str(db)
    env["PE4_OFFLINE_TEST"]=os.environ.get("PE4_OFFLINE_TEST","0")
    env.update(LANGSMITH_TRACING="false",LANGCHAIN_TRACING_V2="false",LANGCHAIN_TRACING="false",OTEL_SDK_DISABLED="true",ANONYMIZED_TELEMETRY="false")
    params=StdioServerParameters(command=sys.executable,args=["-m","src.pe4.enterprise_server"],env=env)
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as raw:
            await raw.initialize()
            yield Session(raw,token,thread)
