"""Verify frozen wire and optional upstream source pin. No network or writes."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from vcornlp.agent_sdk import CONTRACT,verify_lock
def main():
    assert verify_lock()==(ROOT/'abi/LOCK.sha256').read_text().split()[0]
    assert CONTRACT==json.loads((ROOT/'agent_web/agent_contract.json').read_text())
    if len(sys.argv)>1:
        ext=Path(sys.argv[1])
        expected={
        'include/cdcabi.h':CONTRACT['cdcabi']['header_sha256'],
        'spec/abi-contract.json':CONTRACT['cdcabi']['upstream_contract_sha256'],
        'src/cdcabi.c':'2923844653d158d6d215ac5266376d9e701bd3457c301b74176c577a865a739d'}
        for name,digest in expected.items():
            assert hashlib.sha256((ext/name).read_bytes()).hexdigest()==digest,name
        symbols=json.loads((ext/'spec/abi-symbols.json').read_text())
        assert symbols['symbols']==CONTRACT['cdcabi']['symbols']
        print('CDCABI source and discovery manifest: PASS')
    print('Wire ABI and web mirror: PASS',verify_lock())
if __name__=='__main__':main()
