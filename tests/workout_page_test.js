// node tests/workout_page_test.js . The Workout tab's plan: every move has its text, its pictures and a swap that exists; the app shell knows the file.
const fs=require('fs'),path=require('path'),A=path.join(__dirname,'../docs/app/'),W=require(A+'workout.js');let n=0;
const ok=(c,m)=>{if(!c)throw Error('FAIL '+m);n++};
ok(W.PLAN.length===6,'six days');
for(const p of W.PLAN){ok(p.x.length===6,p.t);ok(W.mins(p)<=60,p.t+' fits in an hour');
  for(const x of p.x)for(const id of [x.id,x.alt]){const e=W.EX[id];ok(e&&e.n&&e.m.length&&e.how.length,id);
    for(const k of e.p>1?['start','peak']:['main'])ok(fs.existsSync(A+'workout/'+id+'-'+k+'.webp'),id+' picture '+k)}}
const h=fs.readFileSync(A+'index.html','utf8'),s=fs.readFileSync(A+'sw.js','utf8'),v=h.match(/workout\.js\?v=\w+/)[0];
ok(s.includes(v),'service worker keeps the same version');ok(fs.readFileSync(A+'workout.js','utf8').includes('Exercise data by RepDB (repdb.co)'),'credit');
console.log('ok',n);
