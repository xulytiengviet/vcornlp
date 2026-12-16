// Public GitHub Pages UI. Runtime reference is the single frozen SDK core.
import {makeCore} from "./core.mjs";
const $=id=>document.getElementById(id);
const presets={
vcornlp_b27_encode:{text:"abc "},vcornlp_b27_decode:{trits:[-1,-1,-1,-1,-1,0]},vcornlp_crt_split:{x:107},vcornlp_crt_join:{a:3,b:26},vcornlp_t5_pack:{trits:[1,0,-1,1,0]},vcornlp_t5_unpack:{bytes:[196],n:5},vcornlp_dot_i8:{x:[20,-10,4],w:[1,-1,0]},vcornlp_abi:{},vcornlp_corpus_status:{}};
const os={
windows:{title:"Windows · cài môi trường độc lập",code:`git clone https://github.com/xulytiengviet/vcornlp.git
cd vcornlp
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install .
.\\.venv\\Scripts\\python.exe -c "from vcornlp.agent_sdk import AgentSDK; print(AgentSDK().call('vcornlp_crt_join', {'a':3,'b':26}))"`,note:"Dòng kiểm tra trả về data: 107. Không cần thay đổi chính sách chạy script PowerShell."},
linux:{title:"Linux / macOS · cài môi trường độc lập",code:`git clone https://github.com/xulytiengviet/vcornlp.git
cd vcornlp
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -c "from vcornlp.agent_sdk import AgentSDK; print(AgentSDK().call('vcornlp_crt_join', {'a':3,'b':26}))"`,note:"Dòng kiểm tra trả về data: 107. Reference Python không cần CDCABI binary."}};
const agents={
chatgpt:{title:"ChatGPT · plugin riêng",intro:"Mở plugin VCorNLP | CDCABI Agent SDK trong tài khoản được cấp quyền. Kết nối plugin và gọi vcornlp_abi hoặc vcornlp_crt_join để xác minh.",code:"https://vcornlp-cdcabi-agent-sdk.kimphatngogia.chatgpt.site/mcp",note:"Đã kiểm thử thực tế từ ChatGPT: vcornlp_abi và vcornlp_crt_join(a=3,b=26) → 107. MCP cloud chỉ có 9 tool chung."},
claude:{title:"Claude · MCP stdio local",intro:"Sau khi cài SDK, thêm cấu hình mcpServers vào MCP client hỗ trợ stdio. Thay đường dẫn Windows mẫu bên dưới bằng executable thực tế; Linux/macOS dùng đường dẫn tuyệt đối .venv/bin/vcornlp-mcp.",code:JSON.stringify({mcpServers:{vcornlp:{command:"C:\\path\\vcornlp\\.venv\\Scripts\\vcornlp-mcp.exe",args:[]}}},null,2),note:"Khởi động lại client, kiểm tra tools/list và gọi vcornlp_abi. Chưa nghiệm thu tài khoản Claude thực tế."},
deepseek:{title:"DeepSeek · function calling bridge",intro:"API model không mặc nhiên là MCP client. Dùng MCP-capable host hoặc import examples/deepseek_tools.py để cung cấp specs cho function tools và execute lệnh local.",code:`python examples/deepseek_tools.py
# Host: specs() -> function tool schemas
# Host: execute(sdk, name, arguments) -> JSON result`,note:"Không cần API key để in schema. Khi gọi model thực, tự cấu hình API hợp lệ ở host; chưa nghiệm thu tài khoản DeepSeek."}};
function setupTabs(key,values,render){
 const buttons=[...document.querySelectorAll("[data-"+key+"]")];
 function select(btn,focus=false){const val=btn.dataset[key];render(values[val]);buttons.forEach(b=>{const active=b===btn;b.setAttribute("aria-selected",String(active));b.tabIndex=active?0:-1;});$(key+"-panel").setAttribute("aria-labelledby",btn.id);if(focus)btn.focus();}
 buttons.forEach((b,i)=>{b.addEventListener("click",()=>select(b));b.addEventListener("keydown",e=>{let idx;if(e.key==="ArrowRight")idx=(i+1)%buttons.length;else if(e.key==="ArrowLeft")idx=(i+buttons.length-1)%buttons.length;else if(e.key==="Home")idx=0;else if(e.key==="End")idx=buttons.length-1;else return;e.preventDefault();select(buttons[idx],true);});});select(buttons[0]);
}
setupTabs("os",os,v=>{$("os-title").textContent=v.title;$("os-code").textContent=v.code;$("os-hint").textContent=v.note;});
setupTabs("agent",agents,v=>{$("agent-title").textContent=v.title;$("agent-intro").textContent=v.intro;$("agent-code").textContent=v.code;$("agent-note").textContent=v.note;});
document.querySelectorAll("[data-copy]").forEach(b=>b.addEventListener("click",async()=>{const el=$(b.dataset.copy);try{await navigator.clipboard.writeText(el.textContent);b.textContent="Đã chép";}catch{const range=document.createRange();range.selectNodeContents(el);const sel=window.getSelection();sel.removeAllRanges();sel.addRange(range);b.textContent="Đã chọn";}setTimeout(()=>b.textContent="Copy",1800);}));
try{
 const response=await fetch(new URL("./agent_contract.json",import.meta.url));
 if(!response.ok)throw new Error("Không tải được contract ("+response.status+")");
 const contract=await response.json(), core=makeCore(contract);
 $("abiHash").textContent=contract.wire_sha256;
 const operation=$("operation"),arg=$("arg"),out=$("result"),help=$("help");
 function invoke(){try{out.textContent="$ "+operation.value+"\n"+JSON.stringify(core.call(operation.value,JSON.parse(arg.value)),null,2);}catch(e){out.textContent="$ "+operation.value+"\nERROR ["+(e.code||"INVALID_JSON")+"]: "+e.message;}}
 function preset(){arg.value=JSON.stringify(presets[operation.value],null,2);help.textContent=core.tools.find(v=>v.name===operation.value).description;invoke();}
 operation.addEventListener("change",preset);$("run").addEventListener("click",invoke);$("reset").addEventListener("click",preset);preset();
}catch(e){$("result").textContent="ERROR: "+e.message;$("run").disabled=true;$("reset").disabled=true;}
