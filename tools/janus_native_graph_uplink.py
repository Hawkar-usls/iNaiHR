"""Rank original iNaiHR public association candidates using pinned native JANUS weights.
No remote LLM, no training, no source graph mutation or evidence promotion."""
import hashlib,json,os,sys,math
from datetime import datetime,timezone
from pathlib import Path
import torch
import torch.nn.functional as F
from janus_model.train_registry import load_checkpoint
from janus_model.model import ByteTokenizer
PIN="06d7e6228ca9aef2dc58eb55fe1c805aa3b66e4f8fb90b0e946ce6af47b1a662"
COMMIT="d1628730a7bb5cd3dcc4fa654e64d5bde4b0cebf"
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    state=Path("janus-synth/state/JANUS_SYNTH_LATEST.json").read_bytes()
    obj=json.loads(state);assert obj["schema"]=="janus.inaihr.semantic_evolution.v2"
    model,_=load_checkpoint(Path("inputs/demiurge/janus_model/checkpoints/promoted.pt"),expected_sha256=PIN);model.eval()
    candidates=[]
    for c in obj["candidates"][-32:]:
        if c["status"]!="CANDIDATE_AWAITING_CORROBORATION" or any(c["authority"].values()):continue
        records=c["meaning"]["evidence"]["source_records"]
        if len(records)!=2:continue
        ids=[x["id"] for x in records]
        if any(not x.startswith("obj:") for x in ids):continue
        # Existing graph proposal is scored, not falsely described as native-generated text.
        label=c["label"][:110];bridge=c["meaning"]["mechanism"][:250]
        if not label.strip():continue
        data=ByteTokenizer.encode(label,bos=True,eos=True)
        n=model.config.context_length
        losses=[]
        with torch.no_grad():
            for i in range(0,len(data)-1,n):
                a=torch.tensor([data[i:i+n]],dtype=torch.long);b=torch.tensor([data[i+1:i+n+1]],dtype=torch.long)
                a=a[:,:b.shape[1]]
                logits,_=model(a);losses.append((float(F.cross_entropy(logits.reshape(-1,logits.shape[-1]),b.reshape(-1),reduction="sum")),b.numel()))
        score=sum(x for x,_ in losses)/sum(y for _,y in losses)
        assert math.isfinite(score) and score>=0
        candidates.append({"id":c["id"],"label":label,"bridge":bridge,"source_ids":ids,"source_labels":[Path(x["path"]).stem for x in records],"native_nll":score,"authority":False})
    candidates.sort(key=lambda x:(x["native_nll"],x["id"]))
    feed={"schema":"janus.inaihr.native_uplink.v1","status":"READY_NATIVE_RANKED" if candidates else "HOLD","generated_at":datetime.now(timezone.utc).isoformat(),"run_id":os.environ["GITHUB_RUN_ID"],"native_commit":COMMIT,"checkpoint_sha256":PIN,"source_state_sha256":sha(state),"candidates":candidates,"authority_delta":0,"paid_calls":0,"production_promoted":False,"native_text_generated":False,"ranking_is_utility_evidence":False}
    path=Path("janus-synth/state/JANUS_NATIVE_UPLINK_LATEST.json")
    path.write_text(json.dumps(feed,ensure_ascii=False,sort_keys=True)+"\n")
    print("NATIVE_UPLINK_RESULT",json.dumps({"status":feed["status"],"count":len(candidates),"feed_sha256":sha(path.read_bytes()),"checkpoint":PIN},sort_keys=True))
if __name__=="__main__":main()
