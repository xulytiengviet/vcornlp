"""MCP stdio profile: no listen socket, no external calls, no arbitrary paths."""
import json,sys
from .agent_sdk import ABI,CONTRACT,TOOLS,AgentSDK,SDKError,MAX_BYTES

SERVER={"name":"vcornlp-cdcabi","version":"1.0.0"}
def err(i,code,message):return {"jsonrpc":"2.0","id":i,"error":{"code":code,"message":message}}
def content(obj,error=False):return {"content":[{"type":"text","text":json.dumps(obj,ensure_ascii=False,separators=(",",":"))}],"isError":error}
def handle(m,sdk):
    if not isinstance(m,dict) or m.get("jsonrpc")!="2.0" or not isinstance(m.get("method"),str):return err(None,-32600,"Invalid Request")
    i=m.get("id");method=m["method"];p=m.get("params",{})
    if "id" not in m:return None
    if not isinstance(p,dict):return err(i,-32602,"Invalid params")
    if method=="initialize":
        ver=p.get("protocolVersion");r={"protocolVersion":ver if ver in CONTRACT["protocol_versions"] else "2025-11-25","serverInfo":SERVER,"capabilities":{"tools":{"listChanged":False}}}
    elif method=="server/discover":r={"supportedVersions":["2026-07-28"],"capabilities":{"tools":{}},"serverInfo":SERVER}
    elif method=="ping":r={}
    elif method=="tools/list":r={"tools":list(TOOLS.values())}
    elif method=="tools/call":
        try:r=content(sdk.call(p.get("name"),p.get("arguments",{})))
        except SDKError as e:r=content({"abi":ABI,"error":{"code":e.code,"message":str(e)}},True)
        except Exception:r=content({"abi":ABI,"error":{"code":"INTERNAL","message":"Local tool failed. Check configured trusted data and dependencies."}},True)
    else:return err(i,-32601,"Method not found")
    return {"jsonrpc":"2.0","id":i,"result":r}
def main():
    try:sdk=AgentSDK()
    except Exception:
        print("VCorNLP MCP startup: incompatible or unavailable SDK configuration",file=sys.stderr);return 2
    inp=sys.stdin.buffer
    while True:
        line=inp.readline(MAX_BYTES+1)
        if not line:break
        if len(line)>MAX_BYTES:
            while not line.endswith(b"\n"):
                line=inp.readline(MAX_BYTES+1)
                if not line:break
            response=err(None,-32600,"Request too large")
        else:
            try:req=json.loads(line);response=handle(req,sdk)
            except (ValueError,UnicodeError):response=err(None,-32700,"Parse error")
            except Exception:response=err(None,-32603,"Internal error")
        if response is not None:
            print(json.dumps(response,ensure_ascii=False,separators=(",",":")),flush=True)
    return 0
if __name__=="__main__":raise SystemExit(main())
