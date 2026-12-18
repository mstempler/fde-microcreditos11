"""Fail-closed network guard for deterministic validation, after loop startup."""
import socket
attempts=[]
def install():
    def deny(*args,**kwargs):
        attempts.append("network_call_blocked")
        raise PermissionError("Network is disabled in offline validation")
    socket.socket.connect=deny
    socket.socket.connect_ex=deny
    socket.socket.sendto=deny
    socket.create_connection=deny
