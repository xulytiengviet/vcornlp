"""Projection for multi-task students; preserve namespaces and explicit masks."""
from .db import TASKS,stable

def project(row,profile,representation="cvnss"):
    if representation not in {"cvnss","cqn"}: raise ValueError("Bad representation")
    if not profile or any(task not in TASKS for task in profile): raise ValueError("Explicit task profile required")
    outputs=[]
    all_units=[]
    for token in row["tokens"]:
        values={};masks={}
        for task,rule in profile.items():
            if not rule.get("scheme") or not rule.get("kinds"): raise ValueError("Profile needs scheme and kinds")
            candidates={a["stable_key"]:a for a in token["annotations"] if a["task"]==task and a["scheme"]==rule["scheme"]
                        and a["kind"] in rule["kinds"]}
            if len(candidates)>1: raise ValueError("Conflicting labels: select an explicit run")
            selected=next(iter(candidates.values()),None)
            values[task]=None if selected is None else {"id":selected["stable_key"],"value":selected["value"]}
            masks[task]=int(selected is not None)
        tid=token["occurrence_id"]
        outputs.append({"id":tid,"form":token[representation],"form_key":token["stable_key"],"labels":values,"masks":masks})
        for u in token["units"]:
            all_units.append({"id":stable("unit",tid,u["position"]),"parent_token_id":tid,
                              "form":u[representation],"form_key":u["stable_key"],"ws":u["ws"],
                              "ws_mask":int(row["boundary_kind"]!="unknown")})
    return {"id":row["id"],"split":row["split"],"source_id":row["source_id"],"schema_version":row["schema_version"],
            "converter_sha256":row["converter_sha256"],"representation":representation,
            "boundary_kind":row["boundary_kind"],"tokens":outputs,"units":all_units,
            "profile":profile,"license":row["license"],"attribution":row["attribution"],
            "source_url":row["url"],"provenance":row["metadata"]}

def ngrams(rows,n=2,representation="cvnss",level="unit"):
    if not 1<=n<=5 or representation not in {"cvnss","cqn"} or level not in {"unit","token"}:
        raise ValueError("Invalid ngram options")
    for row in rows:
        seq=[t[representation] for t in row["tokens"]] if level=="token" else [u[representation] for t in row["tokens"] for u in t["units"]]
        for i in range(len(seq)-n+1): yield tuple(seq[i:i+n])
