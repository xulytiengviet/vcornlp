"use strict";
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto"), readline=require("node:readline");
const file=path.resolve(process.argv[2]);
const sha256=crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
const c=require(file);
if(c.VERSION!=="5.0.0-audit-safe" || !c.selfTest().ok) throw new Error("Converter audit failed");
readline.createInterface({input:process.stdin,crlfDelay:Infinity}).on("line",line=>{
  try {
    const request=JSON.parse(line);
    if(request.op==="audit") console.log(JSON.stringify({sha256,audit:c.audit(),self_test:c.selfTest()}));
    else {
      if(!Array.isArray(request.texts)||request.texts.some(x=>typeof x!=="string")) throw new Error("Expected texts");
      console.log(JSON.stringify({codes:request.texts.map(x=>c.fromCqn(x).cvss)}));
    }
  } catch(e){ console.log(JSON.stringify({error:String(e.message)})); }
});
