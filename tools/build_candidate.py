"""Fail-closed patch against exact upstream source; never edits input."""
from pathlib import Path
import argparse, hashlib
p=argparse.ArgumentParser(); p.add_argument('source',nargs='?',default='lab.original.html'); p.add_argument('output',nargs='?',default='lab.candidate.html'); a=p.parse_args()
b=Path(a.source).read_bytes(); sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
if sha!='3a6e058f92a2c85e08354b6d5f3c9d31ba90cba5': raise SystemExit('Upstream changed; review patch before rebasing: '+sha)
if Path(a.source).resolve()==Path(a.output).resolve(): raise SystemExit('Refusing to overwrite input')
s=b.decode()
def replace(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new)
replace('v0.2 experimental','v0.2.1 candidate')
replace('button{cursor:pointer}', 'select{max-width:100%;min-width:0}button{cursor:pointer}')
replace('<button id="reset">Reset view & motion</button>','<button id="reset">Reset view & motion</button><button id="measure" hidden>Measure A and B</button>')
replace('Frame intervals are measured across both scenes on this page and are not isolated per-scene GPU benchmarks.','Performance uses sequential, counterbalanced single-viewport windows. These measure browser frame intervals and CPU-side stalls, not isolated GPU execution.')
replace('samples=[],views=[];','samples=[],views=[],trialId=0,currentJudgment=null,measurement=null,bench=null;')
replace('const reset=()=>{angle=.55;dist=6;t0=performance.now();samples=[];last=t0;};','')
replace("const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');","const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');\nconst reset=()=>{invalidateMeasurement();angle=.55;dist=6;t0=performance.now();samples=[];last=t0;};")
replace("$('answer').textContent=selected()[3]==='stall'?'Performance lesson: injected stalls affect the shared page loop; per-view attribution is not supported. Record inconclusive.':revealed?", "$('measure').hidden=c[3]!=='stall';$('measure').disabled=revealed||!!bench||!!currentJudgment;$('answer').textContent=revealed?")
replace("choice=null;rebuild();}","choice=null;currentJudgment=null;trialId++;rebuild();}")
replace("$('reveal').onclick=()=>{revealed=true;labels()}","$('reveal').onclick=()=>{cancelMeasurement();revealed=true;labels()}")
replace("if(selected()[3]==='stall')n=2;choice=n;history.push({criterion:selected()[0],choice:n===2?'INCONCLUSIVE':n===0?'A':'B',defect:bad===0?'A':'B',correct:n===2?null:n!==bad});revealed=true;labels();", "if(selected()[3]==='stall'){if(bench){return;}if(n!==2&&measurement?.status!=='complete'){$('answer').textContent='Run the measurement before judging A or B, or record inconclusive.';return;}}choice=n;currentJudgment={trialId,criterion:selected()[0],choice:n===2?'INCONCLUSIVE':n===0?'A':'B',defect:bad===0?'A':'B',correct:n===2?null:n!==bad};history.push(currentJudgment);revealed=true;labels();")
replace("version:'0.2',criterion:selected()[0],requirement:selected()[5],trial:history.at(-1)?.criterion===selected()[0]?history.at(-1):null,history,environment:{viewport:[innerWidth,innerHeight],pixelRatio:devicePixelRatio},measurement:{sharedFrameP95Ms:percentile(samples,.95)}", "version:'0.2.1',trialId,criterion:selected()[0],requirement:selected()[5],trial:currentJudgment,history,environment:{viewport:[innerWidth,innerHeight],pixelRatio:devicePixelRatio},measurement:selected()[3]==='stall'?measurement:null")
# Keep measured evidence after scoring/reset; reset of an unfinished run cancels it. Prevent new trials inheriting measurement.
replace('trialId++;rebuild();','trialId++;measurement=null;rebuild();')
replace('let frame=0;function render(now){if(document.hidden){last=now;requestAnimationFrame(render);return;}','''// Sequential crossover: one active renderer per window, equal render count, ABBA or BAAB.
const WARMUP=20, COUNT=60, STALL_MS=28, STALL_EVERY=5;
function cancelMeasurement(){if(bench){bench=null;measurement=null; $('measure').disabled=revealed||!!currentJudgment; $('metric0').textContent='Measurement canceled';$('metric1').textContent='Measurement canceled';}}
function invalidateMeasurement(){if(bench){cancelMeasurement();}else if(!currentJudgment&&!revealed){measurement=null;}}
document.addEventListener('visibilitychange',()=>{if(document.hidden)invalidateMeasurement()});
window.addEventListener('resize',invalidateMeasurement);
$('measure').onclick=()=>{if(bench||revealed||choice!==null||selected()[3]!=='stall')return;
  const first=Math.random()<.5?0:1;const order=[first,1-first,1-first,first];
  // Same logical dimensions even when the responsive grid rounds differently.
  const width=Math.min(...views.map(v=>v.host.clientWidth)),height=Math.min(...views.map(v=>v.host.clientHeight));
  if(!width||!height||document.hidden)return;
  // Fixed camera and viewport throughout each run; snapshot device environment.
  bench={trialId,order,index:0,rendered:0,previous:null,blocks:[],width,height,dpr:devicePixelRatio,angle,dist};
  measurement=null;$('measure').disabled=true;
  $('metric0').textContent=$('metric1').textContent='Measuring sequentially…';
};
function benchFrame(){const now=performance.now();const b=bench;if(!b)return;
  if(b.trialId!==trialId||document.hidden||devicePixelRatio!==b.dpr){cancelMeasurement();return;}
  const side=b.order[b.index],v=views[side];
  if(b.rendered===0)b.blocks.push({side:side===0?'A':'B',intervalsMs:[],cpuRenderMs:[]});
  const block=b.blocks.at(-1);
  // Interval is attributed to the PREVIOUS render in this same window.
  if(b.previous!==null&&b.rendered>WARMUP){block.intervalsMs.push(now-b.previous);}
  if(block.intervalsMs.length===COUNT){
    b.index++;b.rendered=0;b.previous=null;
    if(b.index===b.order.length){
      const perSide={};for(const side of ['A','B']){const blocks=b.blocks.filter(x=>x.side===side);const xs=blocks.flatMap(x=>x.intervalsMs);const cpu=blocks.flatMap(x=>x.cpuRenderMs);perSide[side]={count:xs.length,p50Ms:percentile(xs,.5),p95Ms:percentile(xs,.95),cpuP95Ms:percentile(cpu,.95)};}
      measurement={status:'complete',trialId,method:'sequential-single-renderer-crossover-v1',order:b.order.map(x=>x===0?'A':'B'),warmupFrames:WARMUP,samplesPerBlock:COUNT,stallMs:STALL_MS,stallEvery:STALL_EVERY,viewport:[b.width,b.height],pixelRatio:Math.min(b.dpr,1.5),blocks:b.blocks,perSide};bench=null;$('measure').disabled=false;
      for(const [i,side] of ['A','B'].entries())$('metric'+i).textContent='p95 frame interval: '+perSide[side].p95Ms.toFixed(1)+' ms (n='+perSide[side].count+')';return;
    }
    return; // No cross-window interval or second renderer in this callback.
  }
  if(b.rendered===0){v.renderer.setSize(b.width,b.height,false);v.camera.aspect=b.width/b.height;v.camera.updateProjectionMatrix();v.camera.position.set(Math.sin(b.angle)*b.dist,2.3,Math.cos(b.angle)*b.dist);v.camera.lookAt(0,.65,0);}
  const start=performance.now();v.renderer.render(v.scene,v.camera);
  if(v.defect&&b.rendered%STALL_EVERY===0){const end=performance.now()+STALL_MS;while(performance.now()<end){}}
  if(b.rendered>=WARMUP)block.cpuRenderMs.push(performance.now()-start);
  b.previous=now;b.rendered++;
}
function render(now){if(document.hidden){last=now;requestAnimationFrame(render);return;}if(bench){benchFrame();requestAnimationFrame(render);return;}''')
replace("k==='stall'?'Shared p95 frame interval: '+(percentile(samples,.95)?.toFixed(1)??'—')+' ms':''", "k==='stall'?(measurement?.status==='complete'?'p95 frame interval: '+measurement.perSide[i===0?'A':'B'].p95Ms.toFixed(1)+' ms (n='+measurement.perSide[i===0?'A':'B'].count+')':'Not measured — use Measure A and B') :''")
replace("if(k==='stall'&&frame++%5===0){const end=performance.now()+28;while(performance.now()<end){}}",'')
# Invalidation on interaction while running, including material changes. Reset may keep completed measurement, but evidence refers to frozen camera.
replace("if(down){angle+=", "if(down){invalidateMeasurement();angle+=")
replace("e.preventDefault();dist=", "e.preventDefault();invalidateMeasurement();dist=")
replace("$('color').onchange=()=>views.forEach(v=>{if(!(v.defect&&selected()[3]==='control'))v.ball.material.color.setHex(parseInt($('color').value,16))});", "$('color').onchange=()=>{invalidateMeasurement();if(!currentJudgment)measurement=null;views.forEach(v=>{if(!(v.defect&&selected()[3]==='control'))v.ball.material.color.setHex(parseInt($('color').value,16))});};")
# Capture actual camera and color for reproducibility.
replace("viewport:[b.width,b.height],pixelRatio:","viewport:[b.width,b.height],camera:{angle:b.angle,distance:b.dist},color:$('color').value,pixelRatio:")
Path(a.output).write_bytes(s.encode())
