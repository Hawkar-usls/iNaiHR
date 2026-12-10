(function(root){
'use strict';
const PATH='./janus-synth/state/JANUS_NATIVE_UPLINK_LATEST.json';
const SCHEMA='janus.inaihr.native_uplink.v1';
const normalize=s=>String(s||'').trim().toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
function validate(feed,now=Date.now()){
 if(!feed||feed.schema!==SCHEMA||feed.status!=='READY_NATIVE_RANKED'||feed.authority_delta!==0||feed.paid_calls!==0||feed.production_promoted!==false||!Array.isArray(feed.candidates)||feed.candidates.length>32)throw Error('NATIVE_FEED_HOLD');
 if(!/^[a-f0-9]{40}$/.test(feed.native_commit)||!/^[a-f0-9]{64}$/.test(feed.checkpoint_sha256)||!/^[a-f0-9]{64}$/.test(feed.source_state_sha256))throw Error('NATIVE_LINEAGE');
 const t=Date.parse(feed.generated_at);if(!Number.isFinite(t)||t>now+60000||now-t>12*3600000)throw Error('NATIVE_STALE');
 for(const x of feed.candidates){
  if(!x||!/^syn:[a-f0-9]{20}$/.test(x.id)||typeof x.label!=='string'||x.label.length>110||!x.label.trim()||typeof x.bridge!=='string'||x.bridge.length>250||!Number.isFinite(x.native_nll)||x.native_nll<0||!Array.isArray(x.source_ids)||x.source_ids.length!==2||x.source_ids.some(z=>typeof z!=='string'||!z.startsWith('obj:'))||x.authority!==false)throw Error('NATIVE_CANDIDATE_SCHEMA');
 }
 return feed;
}
async function load(){
 const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),8500);
 try{
  const res=await fetch(PATH,{method:'GET',cache:'no-store',credentials:'omit',redirect:'error',signal:ctrl.signal,headers:{Accept:'application/json'}});
  if(!res.ok)throw Error('NATIVE_HTTP_'+res.status);
  const body=await res.text();if(body.length>128000)throw Error('NATIVE_FEED_BOUND');
  return validate(JSON.parse(body));
 }finally{clearTimeout(timer);}
}
function pair(feed,ids){
 const key=[...ids].map(String).sort().join('|');
 return feed.candidates.find(x=>[...x.source_ids].sort().join('|')===key)||null;
}
function related(feed,label){
 const q=normalize(label);if(q.length<4)return [];
 // Only explicit label matches; no invented fallback association.
 return feed.candidates.filter(x=>x.source_labels.some(z=>normalize(z)===q)).slice(0,4);
}
const api={PATH,validate,load,pair,related};root.JANUSNativeSynthUplink=api;if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
