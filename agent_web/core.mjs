// MIT, Long Ngo. Independent portable reference, not the upstream CDCABI binary.
export function makeCore(contract) {
  const tools=contract.common_tools;
  const abi=contract.schema;
  const err=(code,message)=>Object.assign(new Error(message),{code});
  function require(ok,msg="Invalid argument"){if(!ok)throw err("INVALID_ARGUMENT",msg)}
  function validate(s,v){
    if(s.type==="object"){
      require(!!v&&typeof v==="object"&&!Array.isArray(v),"Expected object");
      require((s.required||[]).every(k=>Object.hasOwn(v,k)),"Missing required argument");
      require(Object.keys(v).every(k=>Object.hasOwn(s.properties,k)),"Unexpected argument");
      for(const [k,x] of Object.entries(v))validate(s.properties[k],x);
    }else if(s.type==="string"){
      require(typeof v==="string","Expected string");const n=[...v].length;
      require(typeof v==="string"&&n>=(s.minLength??0)&&n<=(s.maxLength??4096),"Invalid string length");
      if(s.pattern)require(!/[^a-z ]/.test(v),"Invalid Base27 alphabet")
    }else if(s.type==="integer"||s.type==="number"){
      require(typeof v==="number"&&Number.isFinite(v)&&(s.type!=="integer"||Number.isInteger(v))&&v>=s.minimum&&v<=s.maximum,"Invalid numeric type or range");
    }else if(s.type==="array"){
      require(Array.isArray(v)&&v.length<=s.maxItems,"Invalid list length");
      v.forEach(x=>validate(s.items,x));
    }else throw err("INTERNAL","Unsupported schema");
    if(s.enum)require(s.enum.includes(v),"Unknown mode");
  }
  function call(name,args={}){
    const t=tools.find(t=>t.name===name);require(t,"Unknown tool");
    validate(t.inputSchema,args);
    let data;
    switch(name){
      case "vcornlp_abi": data={schema:abi,wire_version:contract.wire_version,wire_sha256:contract.wire_sha256,cdcabi:contract.cdcabi,cvnss:contract.cvnss,backend:"portable-reference",profile:"cloud"};break;
      case "vcornlp_corpus_status": data=contract.stats;break;
      case "vcornlp_b27_encode":data=[...args.text].flatMap(c=>{const d=c===" "?26:c.charCodeAt(0)-97;return [Math.floor(d/9)-1,Math.floor(d%9/3)-1,d%3-1]});break;
      case "vcornlp_b27_decode":{const a=args.trits;require(a.length%3===0,"Incomplete tryte");data="";for(let i=0;i<a.length;i+=3){const d=9*(a[i]+1)+3*(a[i+1]+1)+a[i+2]+1;data+=d===26?" ":String.fromCharCode(97+d)}break;}
      case "vcornlp_crt_split":data={a:args.x%4,b:args.x%27};break;
      case "vcornlp_crt_join":data=(81*args.a+28*args.b)%108;break;
      case "vcornlp_t5_pack":{const a=args.trits;data=[];for(let i=0;i<a.length;i+=5){let v=0;for(let j=0;j<5;j++)v=3*v+(a[i+j]??-1)+1;data.push(v)}break;}
      case "vcornlp_t5_unpack":{const {bytes,n}=args;require(bytes.length===Math.ceil(n/5),"Incorrect length");const a=bytes.flatMap(b=>[81,27,9,3,1].map(d=>Math.floor(b/d)%3-1));require(a.slice(n).every(x=>x===-1),"Noncanonical padding");data=a.slice(0,n);break;}
      case "vcornlp_dot_i8":require(args.x.length===args.w.length,"Unequal length");data=args.x.reduce((s,x,i)=>s+x*args.w[i],0);break;
      default:throw err("INVALID_ARGUMENT","Unknown tool")
    }
    return {abi,data}
  }
  const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}});
  function rpc(m){
    if(!m||typeof m!=="object"||Array.isArray(m)||m.jsonrpc!=="2.0"||typeof m.method!=="string")return error(null,-32600,"Invalid Request");
    if(!Object.hasOwn(m,"id"))return null;
    const p=m.params??{};if(!p||typeof p!=="object"||Array.isArray(p))return error(m.id,-32602,"Invalid params");
    let result;const serverInfo={name:"vcornlp-cdcabi",version:"1.0.0"};
    switch(m.method){
      case "server/discover":result={supportedVersions:["2026-07-28"],capabilities:{tools:{}},serverInfo};break;
      case "initialize":result={protocolVersion:contract.protocol_versions.includes(p.protocolVersion)?p.protocolVersion:"2025-11-25",serverInfo,capabilities:{tools:{listChanged:false}}};break;
      case "ping":result={};break;
      case "tools/list":result={tools};break;
      case "tools/call":{
        let data,failed=false;
        try{data=call(p.name,p.arguments??{})}catch(e){failed=true;data={abi,error:{code:e.code||"INTERNAL",message:e.code?e.message:"Tool failed"}}}
        result={content:[{type:"text",text:JSON.stringify(data)}],isError:failed};break;
      }
      default:return error(m.id,-32601,"Method not found")
    }
    return {jsonrpc:"2.0",id:m.id,result}
  }
  return {call,rpc,tools}
}
