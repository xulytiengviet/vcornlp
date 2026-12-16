"""Host-side bridge for DeepSeek function calling, no API key or external traffic.
Use specs() in a chat completion tools field. Execute returned model function
arguments locally via execute(); then pass results through your host's tool message.
Same ABI; no claim that DeepSeek's bare API speaks MCP.
"""
import json
from vcornlp.agent_sdk import TOOLS,AgentSDK,SDKError,ABI
def specs():
    return [{"type":"function","function":{"name":t["name"],"description":t["description"],"parameters":t["inputSchema"]}} for t in TOOLS.values()]
def execute(sdk:AgentSDK,name:str,arguments:str):
    try:return json.dumps(sdk.call(name,json.loads(arguments)),ensure_ascii=False)
    except (ValueError,SDKError) as e:return json.dumps({"abi":ABI,"error":{"code":getattr(e,"code","INVALID_ARGUMENT"),"message":"Invalid or unavailable tool argument"}},ensure_ascii=False)
if __name__=="__main__":
    print(json.dumps(specs(),ensure_ascii=False,indent=2))
