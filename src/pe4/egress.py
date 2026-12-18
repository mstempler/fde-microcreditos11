"""Only an explicit OpenAI Responses request can open an outbound connection."""
import socket
import threading
from contextlib import contextmanager
import httpx2

_local=threading.local()
_original={}
blocked=[]
def install():
    if _original: return
    for name in ("connect","connect_ex","sendto"):
        original=getattr(socket.socket,name)
        _original[name]=original
        def guarded(self,*args,_original=original,**kwargs):
            if not getattr(_local,"provider",False):
                blocked.append("unauthorized_network_blocked")
                raise PermissionError("Outbound connection outside authorized provider request")
            return _original(self,*args,**kwargs)
        setattr(socket.socket,name,guarded)
def restore():
    for name,original in _original.items(): setattr(socket.socket,name,original)
    _original.clear()
@contextmanager
def provider_request():
    previous=getattr(_local,"provider",False)
    _local.provider=True
    try: yield
    finally: _local.provider=previous

class ProviderClient(httpx2.Client):
    def __init__(self,**kwargs):
        super().__init__(follow_redirects=False,timeout=20,**kwargs)
    def send(self,request,*args,**kwargs):
        if request.url.scheme!="https" or request.url.host!="api.openai.com" or request.url.path!="/v1/responses":
            blocked.append("unauthorized_url_blocked")
            raise PermissionError("Only the authorized OpenAI Responses endpoint is allowed")
        with provider_request(): return super().send(request,*args,**kwargs)
