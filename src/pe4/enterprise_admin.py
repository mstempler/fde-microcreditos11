"""Operator CLI: initialize credentials and sign a displayed approval request."""
import argparse
import getpass
import json
import os
from pathlib import Path
from .enterprise_backend import EnterpriseBackend

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["provision","review","verify","backup"])
    parser.add_argument("--db",required=True)
    parser.add_argument("--user")
    parser.add_argument("--roles",nargs="+",default=["read","request"])
    parser.add_argument("--cases",nargs="+",default=["MC-001"])
    parser.add_argument("--request")
    parser.add_argument("--output")
    args=parser.parse_args()
    b=EnterpriseBackend(args.db)
    if args.action=="provision":
        if not args.user: parser.error("--user required")
        password=getpass.getpass("New identity password (16+ characters): ")
        if password!=getpass.getpass("Repeat password: "): raise ValueError("Passwords differ")
        b.auth.provision(args.user,password,args.roles,args.cases)
        print("Identity provisioned; password not logged.")
    elif args.action=="review":
        if not all([args.user,args.request,args.output]): parser.error("--user --request --output required")
        session=b.login(args.user,getpass.getpass("Reviewer password: "))
        request=json.loads(Path(args.request).read_text(encoding="utf-8"))
        p=request["parametros"]
        b.auth.require(session,"approve",p["caso"])
        print(json.dumps(request,ensure_ascii=False,indent=2))
        choice=input("Type APPROVE or REJECT: ").strip()
        if choice not in ("APPROVE","REJECT"): raise ValueError("Explicit decision required")
        digest=b.digest(p["caso"],p["estado"],p["version_esperada"],request["solicitante"])
        token=b.auth.approval(session,p["operacion"],digest,choice=="APPROVE",thread_id=request["thread_id"])
        target=Path(args.output)
        if target.exists(): raise FileExistsError(target)
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f: json.dump({"token":token},f)
        print("Scoped decision saved to private file; expires after five minutes.")
    elif args.action=="verify":
        valid=b.verify_audit()
        print(json.dumps({"audit_valid":valid}))
        if not valid: raise SystemExit(1)
    elif args.action=="backup":
        if not args.output: parser.error("--output required")
        print(json.dumps(b.backup(args.output)))
if __name__=="__main__": main()
