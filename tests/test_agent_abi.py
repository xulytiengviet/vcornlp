import hashlib,json,os,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vcornlp.agent_sdk import AgentSDK,NativeCDC,CONTRACT,COMMON,TOOLS,SDKError,verify_lock,reference
from vcornlp.agent_mcp import handle
ROOT=Path(__file__).resolve().parents[1]
class AgentABITests(unittest.TestCase):
    def test_fingerprint(self):
        self.assertEqual(verify_lock(),(ROOT/"abi/LOCK.sha256").read_text().split()[0])
        self.assertEqual(CONTRACT,json.loads((ROOT/"agent_web/agent_contract.json").read_text()))
        self.assertEqual(len(CONTRACT["cdcabi"]["symbols"]),17)
    def test_reference_roundtrip(self):
        s=AgentSDK();chars="abcdefghijklmnopqrstuvwxyz "
        self.assertEqual(s.call("vcornlp_b27_decode",{"trits":s.call("vcornlp_b27_encode",{"text":chars})["data"]})["data"],chars)
        for i in range(108):
            a=s.call("vcornlp_crt_split",{"x":i})["data"];self.assertEqual(s.call("vcornlp_crt_join",a)["data"],i)
        for b in range(243):
            a=s.call("vcornlp_t5_unpack",{"bytes":[b],"n":5})["data"];self.assertEqual(s.call("vcornlp_t5_pack",{"trits":a})["data"],[b])
        self.assertEqual(s.call("vcornlp_dot_i8",{"x":[-128,127],"w":[-1,1]})["data"],255)
    def test_reject_bad_args(self):
        s=AgentSDK()
        for name,args in [("b27_encode",{"text":"Đi"}),("b27_decode",{"trits":[0]}),("t5_unpack",{"bytes":[1],"n":2}),("t5_unpack",{"bytes":[243],"n":5}),("crt_split",{"x":108}),("dot_i8",{"x":[True],"w":[1]}),("dot_i8",{"x":[1],"w":[]}),("abi",{"path":"x"}),("b27_encode",{"text":1})]:
            with self.subTest(name=name,args=args),self.assertRaises(SDKError):s.call("vcornlp_"+name,args)
    def test_rpc(self):
        s=AgentSDK()
        def req(m,p={}):return handle({"jsonrpc":"2.0","id":99,"method":m,"params":p},s)
        self.assertEqual(req("initialize",{"protocolVersion":"2025-11-25"})["result"]["protocolVersion"],"2025-11-25")
        self.assertEqual(req("server/discover")["result"]["supportedVersions"],["2026-07-28"])
        self.assertEqual(len(req("tools/list")["result"]["tools"]),13)
        self.assertEqual(req("tools/call",{"name":"vcornlp_crt_join","arguments":{"a":3,"b":26}})["result"]["isError"],False)
        self.assertTrue(req("tools/call",{"name":"vcornlp_crt_join","arguments":{"a":20,"b":2}})["result"]["isError"])
        self.assertIsNone(handle({"jsonrpc":"2.0","method":"notifications/initialized"},s))
        self.assertEqual(req("not-a-method")["error"]["code"],-32601)
    def test_stdio_subprocess(self):
        reqs=[{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,m,p in [(1,"initialize",{"protocolVersion":"2024-11-05"}),(2,"tools/list",{}),(3,"tools/call",{"name":"vcornlp_dot_i8","arguments":{"x":[4,5],"w":[1,-1]}})]]
        proc=subprocess.run([sys.executable,"-m","vcornlp.agent_mcp"],input="\n".join(json.dumps(x) for x in reqs)+"\n",text=True,capture_output=True,timeout=30,check=True)
        out=[json.loads(x) for x in proc.stdout.splitlines()]
        self.assertEqual(len(out),3)
        self.assertEqual(json.loads(out[2]["result"]["content"][0]["text"])["data"],-1)
    def test_reference_native_js_parity(self):
        path=os.environ.get("CDCABI_LIBRARY")
        if not path:self.skipTest("Native evidence: configure pinned library")
        n=NativeCDC(path)
        cases=[]
        for ch in "abcdefghijklmnopqrstuvwxyz ":cases.append(("b27_encode",{"text":ch}))
        for x in range(108):cases.extend([("crt_split",{"x":x}),("crt_join",{"a":x%4,"b":x%27})])
        for b in range(243):cases.append(("t5_unpack",{"bytes":[b],"n":5}));cases.append(("t5_pack",{"trits":reference("t5_unpack",{"bytes":[b],"n":5})}))
        rng=random.Random(4105)
        for i in range(100):
            n_=rng.randrange(1,129);cases.append(("dot_i8",{"x":[rng.randrange(-128,128) for _ in range(n_)],"w":[rng.randrange(-1,2) for _ in range(n_)]}))
        for name,p in cases:self.assertEqual(n.execute(name,p),reference(name,p))
        js = """import fs from 'node:fs';import {makeCore} from './agent_web/core.mjs';const c=makeCore(JSON.parse(fs.readFileSync('vcornlp/agent_contract.json','utf8')));const a=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(a.map(([n,p])=>c.call('vcornlp_'+n,p).data)))"""
        got=json.loads(subprocess.run(["node","--input-type=module","-e",js],cwd=ROOT,input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=30).stdout)
        self.assertEqual(got,[reference(name,p) for name,p in cases])
        print(f"PARITY_CASES={len(cases)}")
    def test_local_faq_readonly(self):
        p=os.environ.get("VCORNLP_DB")
        if not p:self.skipTest("Local FAQ DB not supplied")
        before=hashlib.sha256(Path(p).read_bytes()).hexdigest()
        r=AgentSDK().call("vcornlp_faq",{"question":"Thu do cua Viet Nam la thanh pho nao?"})["data"]
        self.assertEqual(r["answer"],"Hà Nội.")
        self.assertEqual(before,hashlib.sha256(Path(p).read_bytes()).hexdigest())
    def test_local_converter(self):
        if not os.environ.get("VCORNLP_CONVERTER"):self.skipTest("Converter not supplied")
        r=AgentSDK().call("vcornlp_convert",{"text":"Hà Nội."})["data"];self.assertEqual(r["cvnss"],"Hal Noif.")
    def test_local_model(self):
        if not os.environ.get("VCORNLP_MODEL"):self.skipTest("Model not supplied")
        r=AgentSDK().call("vcornlp_restore",{"text":"Toi yeu tieng Viet.","threshold":3})["data"]
        self.assertEqual(r["restored"],"Tôi yêu tiếng Việt.");self.assertEqual(r["accepted_units"],4)
    def test_local_annotation(self):
        p=os.environ.get("VCORNLP_ANNOT_DB")
        if not p or not os.environ.get("VCORNLP_CONVERTER"):self.skipTest("Label DB or converter not supplied")
        import sqlite3
        with sqlite3.connect(p) as b:i=b.execute("select id from occurrence where provenance like '%annotation_rows%' limit 1").fetchone()[0]
        with patch.dict(os.environ,{"VCORNLP_DB":p}):r=AgentSDK().call("vcornlp_annotation",{"occurrence_id":i})["data"]
        self.assertTrue(r["tokens"]);self.assertIn("token_cvnss",r["tokens"][0])
if __name__=="__main__":unittest.main()
