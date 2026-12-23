// node trades_test.js . The math of the My trades page. No network. The Webull lines are made up from its column names; the real file must still be tried.
const T=require('../docs/app/trades.js');let n=0;const ok=(c,m)=>{if(!c)throw Error('FAIL '+JSON.stringify(m));n++},near=(a,b)=>Math.abs(a-b)<1e-6;
const H='Name,Symbol,Side,Status,Filled,Total Qty,Price,Avg Price,Time-in-Force,Placed Time,Filled Time\n';
const f=H+`"Acme, Inc.",AAA,Buy,Filled,100,100,@1.00,1.00,DAY,12/21/2026 09:30:00 EST,12/21/2026 09:31:05 EST
Acme,AAA,Sell,Filled,60,60,@1.20,1.20,DAY,12/21/2026 09:40:00 EST,12/21/2026 09:40:05 EST
Acme,AAA,Sell,Filled,40,40,@1.10,1.10,DAY,12/21/2026 09:41:00 EST,12/21/2026 09:41:05 EST
Beta,BBB,Buy,Filled,"1,000",1000,0.50,0.50,DAY,12/22/2026 08:30:00 EST,12/22/2026 08:31:00 EST
Beta,BBB,Sell,Filled,1000,1000,0.45,0.45,DAY,12/22/2026 08:32:00 CST,12/22/2026 08:33:00 CST
Beta,BBB,Buy,Cancelled,0,1000,0.40,,DAY,12/22/2026 08:35:00 EST,
Old,OLD,Sell,Filled,10,10,2,2,DAY,12/22/2026 10:00:00 EST,12/22/2026 10:00:00 EST
Hold,HLD,Buy,Filled,5,5,3,3,DAY,12/22/2026 10:00:00 EST,12/22/2026 10:00:00 EST
`;
let r=T.parse(f);ok(r.fills.length===7&&r.skipped===1&&!r.bad&&!r.error,r);ok(r.fills[4].t==='2026-12-22T09:33:00','Central becomes Eastern');ok(r.fills[3].q===1000,'comma');
let m=T.merge(null,r.fills),d=m.data;ok(m.added===7,m);ok(T.merge(d,T.parse(f).fills).added===0,'the same file twice changes nothing');
let p=T.pair(d);ok(p.trades.length===2,p);let a=p.trades.find(x=>x.s==='AAA'),b=p.trades.find(x=>x.s==='BBB');
ok(near(a.pl,16)&&near(a.pct,16)&&a.day==='2026-12-21','partial sells are one trade');ok(near(b.pl,-50)&&near(b.pct,-10),b);ok(p.open.length===1&&p.open[0].s==='HLD'&&p.unmatched.length===1&&p.unmatched[0].s==='OLD',p);
let s=T.stats(p.trades,{'2026-12-22':2.5},'0000','9999');ok(near(s.net,-36.5)&&s.w===1&&s.l===1&&s.rate===50,s);ok(T.stats(p.trades,{'2026-12-22':2.5},'2026-12-21','2026-12-21').net===a.pl,'fees stay on their day');
// two identical fills in one file are two fills
let two=H+'A,CCC,Buy,Filled,10,10,1,1,DAY,x,12/22/2026 09:31:05 EST\n'.repeat(2);ok(T.merge(null,T.parse(two).fills).data.fills.length===2,'twins kept');
// by hand: counted, but not when the file has that stock that day
let h={fills:d.fills,hand:[{id:'1',day:'2026-12-22',s:'BBB',buy:.5,sell:.45,n:1000},{id:'2',day:'2026-12-22',s:'ZZZ',buy:1,sell:1.2,n:10},{id:'3',day:'2026-12-22',s:'YYY',buy:1,sell:0,n:10}],fees:{}};p=T.pair(h);ok(p.trades.length===3&&p.open.length===2,p);
// alert before the buy, same day, the latest one; an alert after the buy does not count
let A=[{day:'2026-12-21',s:'AAA',t:'09:10:00',k:'STRONG'},{day:'2026-12-21',s:'AAA',t:'09:30:59',k:'pop'},{day:'2026-12-21',s:'AAA',t:'09:32:00',k:'EARLY'},{day:'2026-12-21',s:'BBB',t:'08:00:00',k:'news'}];
ok(T.alertFor(a,A).k==='pop'&&T.alertFor(b,A)===null,'match');let g=T.byAlert([a,b],A);ok(g[0].k==='Quiet pop'&&g[0].w===1&&g[1].k==='No alert before it',g);
ok(T.parse('a,b\n1,2').error&&T.parse('').error,'wrong file is refused');ok(T.parse(H+'A,CCC,Buy,Filled,10,10,1,1,DAY,x,12/22/2026 09:31:05 XYZ').bad===1,'unknown time zone is refused');ok(T.monday('2026-12-27')==='2026-12-21'&&T.monday('2026-12-21')==='2026-12-21','week');
ok(T.pair({fills:[{s:'A',side:'B',q:1,p:1,t:'2026-12-21T09:00:00',k:1},{s:'A',side:'S',q:1,p:2,t:'2026-12-21T09:01:00',k:2},{s:'A',side:'B',q:1,p:3,t:'2026-12-21T09:02:00',k:3},{s:'A',side:'S',q:1,p:2,t:'2026-12-21T09:03:00',k:4}]}).trades.length===2,'in and out twice = two trades');
r=T.parse(H+'A,CCC,Buy,Cancelled,7,10,1,1,DAY,x,12/22/2026 09:31:05 EST\nA,CCC,Buy,Cancelled,0,10,1,,DAY,x,');ok(r.fills.length===1&&r.fills[0].q===7&&r.skipped===1,'partly filled, then cancelled');
console.log(n+' checks pass');
