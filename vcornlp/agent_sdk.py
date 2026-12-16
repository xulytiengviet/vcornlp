"""VCorNLP v1 agent boundary. SDK authored by Long Ngo, MIT.
No upstream CDCABI binary or converter is bundled. Native adapter is opt-in
through a trusted operator-configured library, never an agent-supplied path.
"""
from __future__ import annotations
import ctypes as C
import hashlib
import json
import math
import os
from pathlib import Path

CONTRACT=json.loads(Path(__file__).with_name("agent_contract.json").read_text(encoding="utf-8"))
ABI=CONTRACT["schema"]
COMMON={x["name"]:x for x in CONTRACT["common_tools"]}
LOCAL={x["name"]:x for x in CONTRACT["local_tools"]}
TOOLS={**COMMON,**LOCAL}
MAX_BYTES=CONTRACT["limits"]["message_bytes"]

class SDKError(Exception):
    def __init__(self,code,message):super().__init__(message);self.code=code

def require(ok,message="Invalid argument"):
    if not ok:raise SDKError("INVALID_ARGUMENT",message)

def configured(name):
    p=os.environ.get(name)
    if not p or not Path(p).is_file():raise SDKError("UNAVAILABLE",f"Configure {name} to a trusted local file")
    return Path(p)

def verify_lock():
    wire={k:v for k,v in CONTRACT.items() if k not in ("stats","release_status","source_commit","wire_sha256")}
    h=hashlib.sha256(json.dumps(wire,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    if h!=CONTRACT["wire_sha256"]:raise SDKError("INCOMPATIBLE","ABI lock mismatch")
    return h

def validate(schema,v):
    t=schema["type"]
    if t=="object":
        require(type(v) is dict,"Expected object");p=schema.get("properties",{})
        require(all(x in v for x in schema.get("required",[])),"Missing required argument")
        require(not(set(v)-set(p)),"Unexpected argument")
        for k,x in v.items():validate(p[k],x)
    elif t=="string":
        require(type(v) is str and schema.get("minLength",0)<=len(v)<=schema.get("maxLength",4096),"Invalid string length")
        if "pattern" in schema:
            import re
            require(re.fullmatch(schema["pattern"],v) is not None,"Invalid Base27 alphabet")
    elif t=="array":
        require(type(v) is list and len(v)<=schema.get("maxItems",4096),"Invalid list length")
        for x in v:validate(schema["items"],x)
    elif t in ("integer","number"):
        require(type(v) is int or (t=="number" and type(v) is float and math.isfinite(v)),"Invalid numeric type")
        require(schema["minimum"]<=v<=schema["maximum"],"Number out of range")
    else:raise SDKError("INTERNAL","Unsupported schema")
    if "enum" in schema:require(v in schema["enum"],"Unknown mode")

class NativeCDC:
    """Strict ABI discovery, no implicit fallback after native mismatch."""
    def __init__(self,path):
        self.lib=C.CDLL(str(Path(path).resolve()))
        pin=CONTRACT["cdcabi"]
        for name in pin["symbols"]:
            if not hasattr(self.lib,name):raise SDKError("INCOMPATIBLE",f"Missing {name}")
        u8=C.c_uint8;i8=C.c_int8;u32=C.c_uint32;u64=C.c_uint64;size=C.c_size_t;i32=C.c_int32
        self._sig("cdc_abi_version",u32,[]);self._sig("cdc_get_interface_version",u32,[])
        self._sig("cdc_get_capabilities",u64,[]);self._sig("cdc_is_compatible",C.c_int,[u32,u64])
        require_native=(self.lib.cdc_abi_version()==pin["legacy"] and self.lib.cdc_get_interface_version()==pin["interface"] and self.lib.cdc_get_capabilities()==pin["capabilities"] and self.lib.cdc_is_compatible(pin["interface"],pin["capabilities"])==1)
        if not require_native:raise SDKError("INCOMPATIBLE","CDCABI discovery does not match frozen candidate contract")
        self._sig("cdc_b27_encode",C.c_int,[u8,C.POINTER(i8)])
        self._sig("cdc_b27_decode",C.c_int,[C.POINTER(i8),C.POINTER(u8)])
        self._sig("cdc_crt_split",C.c_int,[u8,C.POINTER(u8),C.POINTER(u8)])
        self._sig("cdc_crt_join",C.c_int,[u8,u8,C.POINTER(u8)])
        self._sig("cdc_t5_pack",C.c_int,[C.POINTER(i8),size,C.POINTER(u8),size])
        self._sig("cdc_t5_unpack",C.c_int,[C.POINTER(u8),size,C.POINTER(i8),size])
        self._sig("cdc_trit_dot_i8",C.c_int,[C.POINTER(i8),C.POINTER(i8),size,C.POINTER(i32)])
    def _sig(self,name,ret,args):
        f=getattr(self.lib,name);f.restype=ret;f.argtypes=args
    @staticmethod
    def ck(status):
        if status!=0:raise SDKError("INVALID_ARGUMENT",f"CDCABI rejected argument: {status}")
    def execute(self,name,p):
        if name=="b27_encode":
            result=[]
            for ch in p["text"]:
                out=(C.c_int8*3)();self.ck(self.lib.cdc_b27_encode(ord(ch),out));result.extend(out)
            return result
        if name=="b27_decode":
            r=[];a=p["trits"];require(len(a)%3==0,"Incomplete tryte")
            for i in range(0,len(a),3):
                out=C.c_uint8();self.ck(self.lib.cdc_b27_decode((C.c_int8*3)(*a[i:i+3]),C.byref(out)));r.append(chr(out.value))
            return "".join(r)
        if name=="crt_split":
            a,b=C.c_uint8(),C.c_uint8();self.ck(self.lib.cdc_crt_split(p["x"],C.byref(a),C.byref(b)));return {"a":a.value,"b":b.value}
        if name=="crt_join":
            o=C.c_uint8();self.ck(self.lib.cdc_crt_join(p["a"],p["b"],C.byref(o)));return o.value
        if name=="t5_pack":
            a=p["trits"];n=len(a);cap=(n+4)//5;out=(C.c_uint8*max(1,cap))();self.ck(self.lib.cdc_t5_pack((C.c_int8*max(1,n))(*a),n,out,cap));return list(out)[:cap]
        if name=="t5_unpack":
            a=p["bytes"];n=p["n"];out=(C.c_int8*max(1,n))();self.ck(self.lib.cdc_t5_unpack((C.c_uint8*max(1,len(a)))(*a),len(a),out,n));return list(out)[:n]
        if name=="dot_i8":
            x,w=p["x"],p["w"];require(len(x)==len(w),"Unequal length");out=C.c_int32();n=len(x);self.ck(self.lib.cdc_trit_dot_i8((C.c_int8*max(1,n))(*x),(C.c_int8*max(1,n))(*w),n,C.byref(out)));return out.value
        raise SDKError("INTERNAL","No native mapping")

def reference(name,p):
    if name=="b27_encode":
        result=[]
        for ch in p["text"]:
            d=26 if ch==" " else ord(ch)-97;result.extend([d//9-1,d%9//3-1,d%3-1])
        return result
    if name=="b27_decode":
        a=p["trits"];require(len(a)%3==0,"Incomplete tryte")
        return "".join(" " if (d:=9*(a[i]+1)+3*(a[i+1]+1)+a[i+2]+1)==26 else chr(97+d) for i in range(0,len(a),3))
    if name=="crt_split":return {"a":p["x"]%4,"b":p["x"]%27}
    if name=="crt_join":return (81*p["a"]+28*p["b"])%108
    if name=="t5_pack":
        a=p["trits"];out=[]
        for i in range(0,len(a),5):
            row=a[i:i+5];row+= [-1]*(5-len(row));v=0
            for t in row:v=3*v+t+1
            out.append(v)
        return out
    if name=="t5_unpack":
        a=p["bytes"];n=p["n"];require(len(a)==(n+4)//5,"Incorrect length")
        out=[]
        for b in a:
            out.extend([(b//d)%3-1 for d in (81,27,9,3,1)])
        require(all(t==-1 for t in out[n:]),"Noncanonical padding")
        return out[:n]
    if name=="dot_i8":require(len(p["x"])==len(p["w"]),"Unequal length");return sum(x*w for x,w in zip(p["x"],p["w"]))
    raise SDKError("INTERNAL","Unknown operation")

class AgentSDK:
    def __init__(self):
        verify_lock()
        self.native=NativeCDC(configured("CDCABI_LIBRARY")) if os.environ.get("CDCABI_LIBRARY") else None
        self.model=None
    @property
    def backend(self):return "cdcabi-native-verified-discovery" if self.native else "portable-reference"
    def call(self,name,args=None):
        if not isinstance(name,str) or name not in TOOLS:raise SDKError("INVALID_ARGUMENT","Unknown tool")
        args={} if args is None else args;validate(TOOLS[name]["inputSchema"],args)
        op=name.removeprefix("vcornlp_")
        if op=="abi":
            r={"schema":ABI,"wire_version":CONTRACT["wire_version"],"wire_sha256":CONTRACT["wire_sha256"],"cdcabi":CONTRACT["cdcabi"],"cvnss":CONTRACT["cvnss"],"backend":self.backend,"profile":"local"}
        elif op=="corpus_status":r=CONTRACT["stats"]
        elif op in ("convert","faq","restore","annotation"):
            from .taskbank import TaskBank,TextConverter
            if op=="convert":
                with TextConverter(configured("VCORNLP_CONVERTER")) as c:r={"cqn":args["text"],"cvnss":c.texts([args["text"]])[0]}
            elif op=="faq":
                with TaskBank(configured("VCORNLP_DB"),read_only=True) as b:r=b.answer(args["question"],args.get("mode","cqn"))
            elif op=="annotation":
                from .annotation import annotations
                with TaskBank(configured("VCORNLP_DB"),read_only=True) as b,TextConverter(configured("VCORNLP_CONVERTER")) as c:r=annotations(b,args["occurrence_id"],c)
            else:
                from .context_restore import ContextRestorer
                from .confidence import restore_selective
                if self.model is None:
                    p=configured("VCORNLP_MODEL")
                    h=hashlib.sha256(p.read_bytes()).hexdigest()
                    if h!="d165d03225620749bd61aa70573356d78853291f7194d0c14f108ab8f2031f4d":raise SDKError("INCOMPATIBLE","Use pinned v0.4 model; model migration required")
                    self.model=ContextRestorer.load(p)
                mode=args.get("mode","viterbi")
                r=restore_selective(self.model,args["text"],args.get("threshold",3 if mode=="viterbi" else 4),mode)
        else:r=self.native.execute(op,args) if self.native else reference(op,args)
        return {"abi":ABI,"data":r}
