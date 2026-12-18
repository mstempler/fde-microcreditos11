"""Run both profiles and export exact unittest outcomes as machine evidence."""
import json
import sys
import unittest
from datetime import datetime,timezone
from pathlib import Path

class EvidenceResult(unittest.TextTestResult):
    def __init__(self,*a,**k):
        super().__init__(*a,**k); self.records=[]
    def addSuccess(self,test):
        super().addSuccess(test); self.records.append({"test":test.id(),"status":"passed"})
    def addFailure(self,test,error):
        super().addFailure(test,error); self.records.append({"test":test.id(),"status":"failed"})
    def addError(self,test,error):
        super().addError(test,error); self.records.append({"test":test.id(),"status":"error"})

def main():
    suite=unittest.defaultTestLoader.discover("tests",pattern="test_pe4*.py")
    result=unittest.TextTestRunner(verbosity=2,resultclass=EvidenceResult).run(suite)
    evidence={"utc":datetime.now(timezone.utc).isoformat(),"tests_run":result.testsRun,
              "failures":len(result.failures),"errors":len(result.errors),"cases":result.records}
    out=Path("evidencias/pe4/enterprise_tests.json")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(evidence,ensure_ascii=False))
    if not result.wasSuccessful(): raise SystemExit(1)
if __name__=="__main__": main()
