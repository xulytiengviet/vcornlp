"""Build standalone Worker ESM and static assets from the same tracked sources."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def build(dest):
    core=(ROOT/"core.mjs").read_text();contract=json.loads((ROOT/"agent_contract.json").read_text())
    assets={"/":(ROOT/"index.html").read_text(),"/index.html":(ROOT/"index.html").read_text(),"/app.mjs":(ROOT/"app.mjs").read_text(),"/core.mjs":core,"/agent_contract.json":json.dumps(contract,ensure_ascii=False)}
    code=core+"\nconst contract="+json.dumps(contract,ensure_ascii=False)+";\nconst assets="+json.dumps(assets,ensure_ascii=False)+";\n"+r'''
const core=makeCore(contract);
const noStore={"cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer"};
function json(value,status=200){return new Response(JSON.stringify(value),{status,headers:{...noStore,"content-type":"application/json; charset=utf-8"}})}
const invalid=(code,message)=>({jsonrpc:"2.0",id:null,error:{code,message}});
async function bounded(request){
  const reader=request.body?.getReader();if(!reader)return "";
  const parts=[];let total=0;
  while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>65536){await reader.cancel();throw new Error("Request too large")}parts.push(value)}
  const b=new Uint8Array(total);let at=0;for(const p of parts){b.set(p,at);at+=p.byteLength}
  return new TextDecoder("utf-8",{fatal:true}).decode(b)
}
export default {async fetch(request){
  const url=new URL(request.url),path=url.pathname;
  if(path==="/mcp"){
    if(request.method!=="POST")return new Response("Stateless JSON-RPC POST only",{status:405,headers:{...noStore,"allow":"POST"}});
    if(!request.headers.get("content-type")?.toLowerCase().includes("application/json"))return json(invalid(-32600,"Expected JSON content type"),415);
    let raw;try{raw=await bounded(request)}catch(e){return json(invalid(-32600,"Invalid or oversized body"),413)}
    let m;try{m=JSON.parse(raw)}catch{return json(invalid(-32700,"Parse error"),400)}
    const response=core.rpc(m);return response===null?new Response(null,{status:202,headers:noStore}):json(response)
  }
  if(request.method!=="GET"&&request.method!=="HEAD")return new Response("Method not allowed",{status:405,headers:{...noStore,"allow":"GET, HEAD"}});
  if(!Object.hasOwn(assets,path))return new Response("Not found",{status:404,headers:noStore});
  const mime=path.endsWith(".mjs")?"text/javascript; charset=utf-8":path.endsWith(".json")?"application/json; charset=utf-8":"text/html; charset=utf-8";
  return new Response(request.method==="HEAD"?null:assets[path],{headers:{...noStore,"content-type":mime,"Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self' https://chatgpt.com"}})
}};
'''
    dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(code,encoding="utf-8")
if __name__=="__main__":
    import sys
    build(sys.argv[1] if len(sys.argv)>1 else ROOT/"dist/server/index.js")
