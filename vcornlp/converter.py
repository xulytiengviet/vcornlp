"""Pinned CVNSS external converter, batched and cached at the database boundary."""
import hashlib
import json
from pathlib import Path
import subprocess

SHA256 = "8137cdf0949444f5e7cec215befc9391d768701c9dafc5f93adcf3d0e58ba708"

class Converter:
    def __init__(self,path):
        path=Path(path).resolve()
        if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA256:
            raise ValueError("Unexpected converter SHA-256; migrate a new database explicitly")
        self.proc=subprocess.Popen(["node",str(Path(__file__).with_name("bridge.cjs")),str(path)],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8")
        try:
            self.audit=self.query({"op":"audit"})
            if not self.audit["self_test"]["ok"] or self.audit["sha256"]!=SHA256:
                raise ValueError("Converter audit failed")
        except BaseException:
            self.close()
            raise

    def query(self,req):
        self.proc.stdin.write(json.dumps(req,ensure_ascii=False)+"\n")
        self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Converter stopped")
        obj=json.loads(line)
        if "error" in obj: raise ValueError(obj["error"])
        return obj

    def forms(self,forms):
        if not forms: return []
        result=self.query({"tokens":forms})["tokens"]
        if [r["vi"] for r in result]!=forms:
            raise ValueError("Converter cardinality/order mismatch")
        return result

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()

    def __enter__(self): return self
    def __exit__(self,*exc): self.close()
