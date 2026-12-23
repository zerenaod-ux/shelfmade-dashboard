/* My trades (2026-12-22, owner by voice: "to have my data calculated, every trade what I do, every day"). One file, used by the Studio app on the
   phone and by the V3 page on the laptop, so both do the same math. It only reads and adds up. It never talks to a broker and never sends anything.
   DATA {fills:[{s,side:'B'|'S',q,p,t,k}], hand:[{id,day,s,buy,sell,n}], fees:{day:dollars}}   t = New York time, 2026-12-22T09:31:05
   A TRADE = from the first share bought until none is left (partial fills are one trade). Profit = money in from sells minus money paid.
   A hand entry is left out when the Webull file has the same stock on the same day, so nothing counts twice. */
var Trades=(function(){
function num(x){var v=parseFloat(String(x==null?'':x).replace(/[@$,\s]/g,''));return isFinite(v)?v:null}
function csv(text){var R=[],r=[],c='',q=false;text=String(text).replace(/^\uFEFF/,'');
  for(var i=0;i<text.length;i++){var h=text[i];if(q){if(h==='"'){if(text[i+1]==='"'){c+='"';i++}else q=false}else c+=h}
    else if(h==='"')q=true;else if(h===','||h==='\t'){r.push(c);c=''}else if(h==='\n'||h==='\r'){if(h==='\r'&&text[i+1]==='\n')i++;r.push(c);c='';if(r.some(function(x){return x.trim()}))R.push(r);r=[]}else c+=h}
  r.push(c);if(r.some(function(x){return x.trim()}))R.push(r);return R}
function when(x){var s=String(x||'').trim(),m;
  if(m=/^(\d{1,2})\/(\d{1,2})\/(\d{4})[ ,T]+(\d{1,2}):(\d\d)(?::(\d\d))?\s*(AM|PM)?\s*([A-Z]{2,4})?/i.exec(s))m=[0,m[3],m[1],m[2],m[4],m[5],m[6],m[7],m[8]];
  else if(!(m=/^(\d{4})-(\d\d)-(\d\d)[ T](\d{1,2}):(\d\d)(?::(\d\d))?(?:\.\d+)?\s*(AM|PM)?\s*([A-Z]{1,4})?/i.exec(s)))return null;
  var h=+m[4],z=(m[8]||'').toUpperCase();if(/pm/i.test(m[7]||'')&&h<12)h+=12;if(/am/i.test(m[7]||'')&&h===12)h=0;
  var add=/^C[SD]T$/.test(z)?1:/^M[SD]T$/.test(z)?2:/^P[SD]T$/.test(z)?3:0;if(z&&!add&&!/^(E[SD]T|ET)$/.test(z))return null;      // an unknown time zone is refused, never guessed
  var d=new Date(Date.UTC(+m[1],m[2]-1,+m[3],h+add,+m[5],+(m[6]||0)));return isNaN(d)?null:d.toISOString().slice(0,19)}
function parse(text){var R=csv(text),out={fills:[],skipped:0,bad:0,error:''};if(!R.length){out.error='The file is empty.';return out}
  var H=-1,col={},want={s:['symbol','ticker'],side:['side','action'],st:['status'],f:['filled','filled qty','filled quantity'],tq:['total qty','quantity','qty'],ap:['avg price','average price','filled price','avg fill price'],pr:['price'],t:['filled time','fill time','executed time','time filled']};
  for(var i=0;i<Math.min(R.length,15)&&H<0;i++){var L=R[i].map(function(x){return x.trim().toLowerCase()}),c={};for(var k in want)want[k].some(function(n){var j=L.indexOf(n);if(j>=0)c[k]=j;return j>=0});if(c.s!=null&&c.side!=null&&c.t!=null){H=i;col=c}}
  if(H<0){out.error='This does not look like a Webull orders file. It needs the columns Symbol, Side and Filled Time.';return out}
  var seen={};
  R.slice(H+1).forEach(function(r){var g=function(k){return col[k]==null?'':(r[col[k]]||'').trim()},st=g('st').toLowerCase(),q=num(g('f'));
    if(q==null&&col.f==null)q=num(g('tq'));if(q===0||(st&&!/fill/.test(st)&&!(q>0&&g('t')))){out.skipped++;return}      // a cancelled order can be partly filled first: 12 of 2,363 in his first real file
    
    var sd=g('side').toLowerCase(),side=/^buy/.test(sd)?'B':/^sell/.test(sd)?'S':/^short/.test(sd)?'S':'',p=num(g('ap'));if(p==null)p=num(g('pr'));var t=when(g('t')),s=g('s').toUpperCase();
    if(!s||!side||!(q>0)||!(p>0)||!t){out.bad++;return}
    var b=[s,side,q,p,t].join('|');seen[b]=(seen[b]||0)+1;out.fills.push({s:s,side:side,q:q,p:p,t:t,k:b+'|'+seen[b]})});
  if(!out.fills.length&&!out.error)out.error='No filled orders were found in this file.';return out}
function clean(d){d=d||{};return {fills:Array.isArray(d.fills)?d.fills:[],hand:Array.isArray(d.hand)?d.hand:[],fees:d.fees&&typeof d.fees==='object'?d.fees:{}}}
function merge(d,fills){d=clean(d);var h={};d.fills.forEach(function(f){h[f.k]=1});var n=fills.filter(function(f){return !h[f.k]});return {data:{fills:d.fills.concat(n),hand:d.hand,fees:d.fees},added:n.length,had:fills.length-n.length}}
function pair(d){d=clean(d);var by={},T=[],open=[],un=[],days={};
  d.fills.slice().sort(function(a,b){return a.t<b.t?-1:a.t>b.t?1:a.side<b.side?-1:1}).forEach(function(f){(by[f.s]=by[f.s]||[]).push(f);days[f.s+f.t.slice(0,10)]=1});
  Object.keys(by).forEach(function(s){var o=null;by[s].forEach(function(f){var q=f.q;
    if(f.side==='B'){if(!o)o={s:s,in:f.t,n:0,left:0,cost:0,got:0,sold:0};o.n+=q;o.left+=q;o.cost+=q*f.p;return}
    if(o){var x=Math.min(q,o.left);o.left=+(o.left-x).toFixed(6);o.got+=x*f.p;o.sold+=x;q=+(q-x).toFixed(6);o.out=f.t;if(o.left<=1e-6){T.push(done(o));o=null}}
    if(q>1e-6)un.push({s:s,t:f.t,n:q,p:f.p})});
    if(o)open.push({s:s,in:o.in,n:o.left,buy:o.cost/o.n,sold:o.sold,got:o.got})});
  d.hand.forEach(function(h){if(days[h.s+h.day])return;if(h.sell>0)T.push(done({s:h.s,in:h.day+'T'+(h.t||'00:00:00'),out:h.day+'T'+(h.t||'00:00:00'),n:h.n,cost:h.n*h.buy,got:h.n*h.sell,hand:h.id}));else open.push({s:h.s,in:h.day+'T00:00:00',n:h.n,buy:h.buy,sold:0,hand:h.id})});
  T.sort(function(a,b){return a.out<b.out?1:-1});return {trades:T,open:open,unmatched:un}}
function done(o){var pl=o.got-o.cost;return {s:o.s,in:o.in,out:o.out,day:o.out.slice(0,10),n:o.n,buy:o.cost/o.n,sell:o.got/o.n,cost:o.cost,pl:pl,pct:100*pl/o.cost,hand:o.hand}}
function stats(T,fees,from,to){T=T.filter(function(x){return x.day>=from&&x.day<=to});var f=0;Object.keys(fees||{}).forEach(function(k){if(k>=from&&k<=to)f+=+fees[k]||0});
  var W=T.filter(function(x){return x.pl>0.004}),L=T.filter(function(x){return x.pl<-0.004}),sum=function(A,k){return A.reduce(function(s,x){return s+x[k]},0)};
  return {n:T.length,w:W.length,l:L.length,gross:sum(T,'pl'),fees:f,net:sum(T,'pl')-f,rate:W.length+L.length?100*W.length/(W.length+L.length):null,aw:W.length?sum(W,'pl')/W.length:null,al:L.length?sum(L,'pl')/L.length:null,awp:W.length?sum(W,'pct')/W.length:null,alp:L.length?sum(L,'pct')/L.length:null}}
var NAME={pop:'Quiet pop',news:'Early news',EARLY:'Early',STRONG:'Strong',CHECK:'Check',WEAK:'Weak'};
function alertFor(x,A){if(x.hand)return null;var b=null;(A||[]).forEach(function(a){if(a.s===x.s&&a.day===x.in.slice(0,10)&&a.t<=x.in.slice(11,19)&&(!b||a.t>b.t))b=a});return b}
function byAlert(T,A){var g={};T.forEach(function(x){var a=alertFor(x,A),k=a?(NAME[a.k]||a.k):'No alert before it';g[k]=g[k]||{k:k,n:0,w:0,pl:0};g[k].n++;g[k].w+=x.pl>0.004?1:0;g[k].pl+=x.pl});return Object.keys(g).map(function(k){return g[k]}).sort(function(a,b){return b.pl-a.pl})}
function today(){return new Date().toLocaleDateString('en-CA',{timeZone:'America/New_York'})}
function monday(d){var x=new Date(d+'T12:00:00Z');x.setUTCDate(x.getUTCDate()-(x.getUTCDay()+6)%7);return x.toISOString().slice(0,10)}
/* ---- the page ---- */
var CSS='.mt{--g:var(--good,var(--ok));--b:var(--bad)}.mt h3{font-size:18px;font-weight:600;margin:26px 0 8px}.mt .tsub{line-height:1.4;color:var(--mut);font-size:14px;margin:4px 0}.mt .pos{color:var(--g)}.mt .neg{color:var(--b)}'
+'.mt .seg{display:flex;gap:6px;margin:0 0 14px}.mt button,.mt .file{font:inherit;font-size:15px;color:inherit;background:none;border:1px solid var(--line);border-radius:10px;padding:9px 14px;min-height:44px;cursor:pointer;display:inline-flex;align-items:center}.mt .seg button{flex:1;justify-content:center}.mt .seg button[aria-pressed=true]{border-color:var(--ink);font-weight:600}.mt .main{background:var(--ink);color:var(--bg);border-color:var(--ink);font-weight:600}'
+'.mt .big{font-size:40px;font-weight:600;line-height:1.1;font-variant-numeric:tabular-nums}.mt dl{display:grid;grid-template-columns:1fr auto;gap:0;margin:14px 0 0;font-variant-numeric:tabular-nums}.mt dt,.mt dd{margin:0;padding:9px 0;border-bottom:1px solid var(--line);font-weight:400;color:var(--ink)}.mt dt{color:var(--mut)}.mt dd{text-align:right}'
+'.mt .act{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 6px}.mt .file input{position:absolute;width:1px;height:1px;opacity:0}.mt .file:focus-within{outline:3px solid var(--g);outline-offset:2px}.mt form{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:12px 0;align-items:end}.mt label{font-size:14px;color:var(--mut)}.mt form input{display:block;width:100%;margin-top:4px;font:inherit;font-size:16px;color:var(--ink);background:transparent;border:1px solid var(--line);border-radius:10px;padding:10px;min-height:44px}'
+'.mt .tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 14px;padding:11px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}.mt .tr b{font-weight:600;font-size:17px}.mt .tr .r{text-align:right}.mt .tr .x{min-height:44px;padding:4px 12px;font-size:14px}.mt .tmsg{padding:12px 14px;border:1px solid var(--line);border-radius:10px;margin:10px 0}.mt [hidden]{display:none}';
function mount(root,o){          // o = {load():Promise(data), save(data):Promise, alerts:[...]|null, note:''}
  if(!document.getElementById('mt-css')){var st=document.createElement('style');st.id='mt-css';st.textContent=CSS;document.head.appendChild(st)}
  var D=clean(null),per='w',msg='',form='',all=false;
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
  function money(v,s){return v==null?'none yet':(v<0?'-$':(s&&v>0?'+$':'$'))+Math.abs(v).toFixed(2)}
  function pc(v){return v==null?'':(v>0?'+':'')+v.toFixed(1)+'%'}
  function px(v){return '$'+(+v.toFixed(4))}
  function cls(v){return v>0.004?'pos':v<-0.004?'neg':''}
  function btn(t,f,c){var b=el('button',c||'',t);b.type='button';b.onclick=f;return b}
  function keep(d,m){return Promise.resolve(o.save(d)).then(function(){D=d;msg=m||'';form='';draw()}).catch(function(e){msg='Not saved: '+(e&&e.message||e);draw()})}
  function fields(L,go,label){var f=el('form','');L.forEach(function(x){var l=el('label','',x[1]),i=document.createElement('input');i.name=x[0];i.type=x[2]||'number';if(i.type==='number'){i.step='any';i.min='0';i.inputMode='decimal'}i.value=x[3]||'';i.required=!x[4];l.appendChild(i);f.appendChild(l)});
    var s=el('button','main',label);s.type='submit';f.appendChild(s);f.onsubmit=function(e){e.preventDefault();var v={};L.forEach(function(x){v[x[0]]=f.elements[x[0]].value});go(v)};return f}
  function read(file){file.text().then(function(t){var r=parse(t);if(r.error){msg=r.error;draw();return}var m=merge(D,r.fills);
      keep(m.data,m.added+' filled orders added.'+(m.had?' '+m.had+' were here already.':'')+(r.bad?' '+r.bad+' lines could not be read.':''))}).catch(function(){msg='The file could not be opened.';draw()})}
  function draw(){root.textContent='';root.classList.add('mt');var t=today(),P=pair(D),R={d:[t,t],w:[monday(t),t],a:['0000','9999']}[per],S=stats(P.trades,D.fees,R[0],R[1]);
    var sg=el('div','seg');[['d','Today'],['w','This week'],['a','All time']].forEach(function(x){var b=btn(x[1],function(){per=x[0];draw()});b.setAttribute('aria-pressed',String(per===x[0]));sg.appendChild(b)});root.appendChild(sg);
    if(!P.trades.length&&!P.open.length&&!P.unmatched.length)root.appendChild(el('p','','No trades yet. In the Webull app: Account, History, Filter, pick the dates and Fully Filled, then the download arrow and Submit. Webull emails you a file. Add it here.'));
    else{root.appendChild(el('div','big '+cls(S.net),money(S.net,1)));root.appendChild(el('p','tsub',(S.fees?'after '+money(S.fees)+' in fees':'before fees')+', '+S.n+(S.n===1?' finished trade':' finished trades')));
      if(S.n){var dl=el('dl','');[['Wins and losses',S.w+' won, '+S.l+' lost'],['Win rate',S.rate==null?'none yet':S.rate.toFixed(0)+'%'],['Average win',S.aw==null?'none yet':money(S.aw)+'  '+pc(S.awp)],['Average loss',S.al==null?'none yet':money(S.al)+'  '+pc(S.alp)],
        ['Win size to loss size',S.aw!=null&&S.al!=null?(S.aw/-S.al).toFixed(1)+' to 1':'none yet']].forEach(function(x){dl.appendChild(el('dt','',x[0]));dl.appendChild(el('dd','',x[1]))});root.appendChild(dl)}}
    if(msg){var ms=el('p','tmsg',msg);ms.setAttribute('role','status');root.appendChild(ms)}
    var ac=el('div','act'),fl=el('label','file main','Add Webull file'),fi=document.createElement('input');fi.type='file';fi.accept='.csv,text/csv,text/plain,text/comma-separated-values';fi.onchange=function(){if(fi.files[0])read(fi.files[0])};fl.appendChild(fi);ac.appendChild(fl);
    ac.appendChild(btn('Add by hand',function(){form=form==='h'?'':'h';msg='';draw()}));ac.appendChild(btn('Add fees',function(){form=form==='f'?'':'f';msg='';draw()}));root.appendChild(ac);
    if(form==='h')root.appendChild(fields([['s','Stock','text'],['day','Day','date',t],['buy','Buy price'],['sell','Sell price (empty if open)','number','',1],['n','Shares']],function(v){var h={id:Date.now().toString(36),day:v.day,s:v.s.trim().toUpperCase(),buy:+v.buy,sell:+v.sell||0,n:+v.n};
      if(!/^[A-Z.]{1,6}$/.test(h.s)||!(h.buy>0)||!(h.n>0)||!h.day){msg='Check the stock, buy price and shares.';draw();return}keep({fills:D.fills,hand:[h].concat(D.hand),fees:D.fees},h.s+' added.')},'Save trade'));
    if(form==='f')root.appendChild(fields([['day','Day','date',t],['fee','All fees that day, in dollars']],function(v){var f=Object.assign({},D.fees);if(+v.fee>0)f[v.day]=+v.fee;else delete f[v.day];keep({fills:D.fills,hand:D.hand,fees:f},'Fees saved for '+v.day+'.')},'Save fees'));
    if(o.note)root.appendChild(el('p','tsub',o.note));
    if(P.open.length){root.appendChild(el('h3','','Still open'));P.open.forEach(function(x){var r=el('div','tr'),a=el('div','');a.appendChild(el('b','',x.s));a.appendChild(el('div','tsub',x.n+' shares at '+px(x.buy)+', bought '+x.in.slice(5,10).replace('-','/')+(x.sold?', '+x.sold+' already sold':'')));r.appendChild(a);if(x.hand)r.appendChild(rm(x.hand,x.s));root.appendChild(r)})}
    var T=P.trades.filter(function(x){return x.day>=R[0]&&x.day<=R[1]});
    if(o.alerts&&T.length){root.appendChild(el('h3','','Which alert came before your trade'));byAlert(T,o.alerts).forEach(function(g){var r=el('div','tr');r.appendChild(el('div','',g.k));r.appendChild(el('div','r '+cls(g.pl),money(g.pl,1)));r.appendChild(el('div','tsub',g.w+' won of '+g.n));root.appendChild(r)})}
    if(T.length){var dy={};T.forEach(function(x){dy[x.day]=1});var ds=Object.keys(dy).sort().reverse();if(ds.length>1){root.appendChild(el('h3','','Day by day'));ds.slice(0,all?999:10).forEach(function(k){var z=stats(P.trades,D.fees,k,k),r=el('div','tr');r.appendChild(el('div','',new Date(k+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'})));r.appendChild(el('div','r '+cls(z.net),money(z.net,1)));r.appendChild(el('div','tsub',z.w+' won, '+z.l+' lost'));root.appendChild(r)})}
      root.appendChild(el('h3','','Trades'));T.slice(0,all?9999:12).forEach(function(x){var r=el('div','tr'),a=el('div',''),q=alertFor(x,o.alerts);a.appendChild(el('b','',x.s));a.appendChild(el('div','tsub',x.day.slice(5).replace('-','/')+(x.hand?', by hand':' '+x.in.slice(11,16)+' to '+x.out.slice(11,16)+' ET')+', '+(+x.n.toFixed(4))+' shares, '+px(x.buy)+' to '+px(x.sell)+(q?', after '+(NAME[q.k]||q.k)+' at '+q.t.slice(0,5):'')));r.appendChild(a);
        var c=el('div','r');c.appendChild(el('b',cls(x.pl),money(x.pl,1)));c.appendChild(el('div','tsub',pc(x.pct)));if(x.hand)c.appendChild(rm(x.hand,x.s));r.appendChild(c);root.appendChild(r)});
      if(T.length>12||ds.length>10)root.appendChild(btn(all?'Show less':'Show all',function(){all=!all;draw()}))}
    if(P.unmatched.length)root.appendChild(el('p','tmsg',(P.unmatched.length===1?'1 sell has':P.unmatched.length+' sells have')+' no buy in your files ('+P.unmatched.slice(0,4).map(function(x){return x.s}).join(', ')+'). The shares were bought before the first day in the file, so this is not counted. Export from an earlier date to include it.'))}
  function rm(id,s){return btn('Remove',function(){keep({fills:D.fills,hand:D.hand.filter(function(h){return h.id!==id}),fees:D.fees},s+' removed.')},'x')}
  draw();Promise.resolve(o.load()).then(function(d){D=clean(d);draw()}).catch(function(e){msg=String(e&&e.message||e);draw()});
  return {alerts:function(a){o.alerts=a;draw()}}}
return {parse:parse,merge:merge,pair:pair,stats:stats,byAlert:byAlert,alertFor:alertFor,clean:clean,monday:monday,mount:mount}})();
if(typeof module!=='undefined')module.exports=Trades;
