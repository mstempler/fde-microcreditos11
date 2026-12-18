"""Local identity authority. Passwords are hashed; scoped assertions are signed."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from filelock import FileLock

class AuthError(PermissionError):
    pass

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)

class Authority:
    def __init__(self, directory):
        self.directory=Path(directory)
        self.directory.mkdir(parents=True,exist_ok=True)
        key=self.directory/"signing.key"
        with FileLock(str(key)+".lock",timeout=15):
            if not key.exists():
                fd=os.open(key,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
                with os.fdopen(fd,"wb") as f: f.write(secrets.token_bytes(32))
            self.key=key.read_bytes()
            if len(self.key)!=32: raise AuthError("Invalid signing key")
        self.users_path=self.directory/"users.json"
    def provision(self, username, password, roles, cases):
        if len(password)<16 or not username or not set(roles)<={"read","request","approve"}:
            raise ValueError("Invalid identity configuration")
        users=json.loads(self.users_path.read_text()) if self.users_path.exists() else {}
        if username in users: raise ValueError("Identity already exists")
        salt=secrets.token_hex(16)
        digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),600000).hex()
        users[username]={"salt":salt,"digest":digest,"roles":sorted(roles),"cases":sorted(cases)}
        temporary=self.users_path.with_suffix(".new")
        temporary.write_text(canonical(users),encoding="utf-8")
        os.chmod(temporary,0o600)
        os.replace(temporary,self.users_path)
    def sign(self, claims):
        body=base64.urlsafe_b64encode(canonical(claims).encode()).decode()
        signature=hmac.new(self.key,body.encode(),hashlib.sha256).hexdigest()
        return body+"."+signature
    def verify(self, token, purpose):
        try:
            body,signature=token.rsplit(".",1)
            expected=hmac.new(self.key,body.encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature,expected): raise AuthError("Invalid signature")
            claims=json.loads(base64.urlsafe_b64decode(body))
            if claims["purpose"]!=purpose or claims["exp"]<=time.time(): raise AuthError("Expired or invalid assertion")
            users=json.loads(self.users_path.read_text())
            user=users[claims["sub"]]
            if claims["roles"]!=user["roles"] or claims["cases"]!=user["cases"]:
                raise AuthError("Identity permissions changed")
            return claims
        except (KeyError,ValueError,TypeError,AttributeError,FileNotFoundError) as exc:
            raise AuthError("Invalid assertion") from exc
    def login(self, username, password, ttl=900):
        try:
            user=json.loads(self.users_path.read_text())[username]
            digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(user["salt"]),600000).hex()
            if not hmac.compare_digest(digest,user["digest"]): raise AuthError("Authentication failed")
        except (KeyError,FileNotFoundError):
            raise AuthError("Authentication failed") from None
        return self.sign({"purpose":"session","sub":username,"roles":user["roles"],
                          "cases":user["cases"],"exp":time.time()+ttl})
    def require(self, token, role, case):
        claims=self.verify(token,"session")
        if role not in claims["roles"] or case not in claims["cases"]: raise AuthError("Access denied")
        return claims
    def approval(self, session, operation, digest, decision, ttl=300, thread_id=""):
        claims=self.verify(session,"session")
        if "approve" not in claims["roles"] or type(decision) is not bool:
            raise AuthError("Reviewer authorization required")
        return self.sign({**claims,"purpose":"approval","operation":operation,
                          "digest":digest,"decision":decision,"thread_id":thread_id,"exp":time.time()+ttl})
