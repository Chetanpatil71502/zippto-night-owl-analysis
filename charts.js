// Visuals use published aggregates. Each view states which filters apply.
const ink='#192f4b',teal='#087b72',rust='#bb482d',blue='#595cbd';
const label=(x,y,t,fill=ink,style='',anchor='middle')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${fill}" style="${style}">${t}</text>`;
const line=(x,y,u,v,c,dash='')=>`<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${c}" stroke-dasharray="${dash}"/>`;
const rect=(x,y,w,h,c)=>`<rect x="${x}" y="${y}" width="${w}" height="${Math.max(0,h)}" fill="${c}" rx="3"/>`;
const svg=(id,html,h=242)=>el(id).innerHTML=`<svg viewBox="0 0 560 ${h}" role="img" aria-label="${el(id).dataset.label}" style="width:100%;font:13px system-ui">${html}</svg>`;
function waterfall(r){
 let [rev,rider,pack,store,fee]=r.slice(18,23).map(Number), net=+r[10];
 let items=[rev-fee,fee,-rider,-pack,-store,net],steps=['Goods','Fee','Rider','Pack','Store','CM'];
 let y=v=>37+(rev-v)*141/(rev-Math.min(0,net)),cur=0,body=line(0,y(0),556,y(0),ink,'4,3');
 items.forEach((v,i)=>{
   let x=13+i*92,prev=i===5?0:cur;cur=prev+v;
   let top=Math.min(y(prev),y(cur)),color=i===5?ink:v>0?teal:rust;
   body+=rect(x,top,69,Math.abs(y(prev)-y(cur)),color)+label(x+34,top-8,(v>0?'+':'')+v.toFixed(2),color,'font-weight:bold')+label(x+34,207,steps[i]);
   if(i<4)body+=line(x+69,y(cur),x+92,y(cur),'#91acb0','3,2');
 });
 svg('bridge',body,218);
 let openings=(r[0]=='All'?16:4)*(r[2]=='All'?56:7);
 el('breakeven').textContent=r[1]=='Night'&&r[3]=='All'?
 'Actual '+(r[7]/openings).toFixed(1)+' orders per store-night · break-even '+(2300/(net+store)).toFixed(1)+' at this mix.':
 'CM includes shared store costs allocated to actual deliveries. The dashed line is zero.';
}
function plot(id,series,ticks,range){
 let values=series.flatMap(s=>s.v).concat(range?range.flat():[]).filter(x=>x!=null);
 let lo=Math.min(...values),hi=Math.max(...values),pad=(hi-lo)*.13||.01;
 lo=Math.max(lo-pad,0);hi+=pad;
 let X=i=>64+i*471/(ticks.length-1),Y=v=>185-(v-lo)*156/(hi-lo),body='';
 for(let k=0;k<5;k++){let v=lo+(hi-lo)*k/4;body+=line(60,Y(v),549,Y(v),'#dce4e6')+label(51,Y(v)+4,v.toFixed(hi<1?3:0),ink,'','end')}
 ticks.forEach((v,i)=>body+=label(X(i),207,v));
 if(range){
   const pts=range.map(([a,b],j)=>X(8+j)+','+Y(b)).concat(range.map(([a,b],j)=>X(8+j)+','+Y(a)).reverse());
   body+='<polygon points="'+pts.join(' ')+'" fill="#d0efe9"/>'+line(X(7.5),18,X(7.5),187,teal,'3,3');
 }
 series.forEach(({v,c,title,dash})=>v.forEach((n,i)=>{
   if(n==null)return;
   if(v[i-1]!=null)body+='<g stroke-width="3">'+line(X(i-1),Y(v[i-1]),X(i),Y(n),c,dash)+'</g>';
   body+='<circle cx="'+X(i)+'" cy="'+Y(n)+'" r="4" fill="'+c+'"><title>'+title+' · '+ticks[i]+' · '+(hi<1?n.toFixed(5):n)+'</title></circle>'
 }));
 svg(id,body,219)
}
let forecastData=[];
async function chartData(){
 async function csv(path){let r=await fetch(path,{cache:'no-cache'});if(!r.ok)throw Error(path);return (await r.text()).trim().split(/\r?\n/).slice(1).map(s=>s.split(','))}
 const [t,f,ret,days]=await Promise.all(['experiment','forecast','retention','daytime'].map(x=>csv(x+'.csv')));
 let w=t.filter(r=>r[0].startsWith('Week '));
 plot('trial',[{v:w.map(r=>+r[1]),c:teal,title:'Free'},{v:w.map(r=>+r[2]),c:blue,title:'Control'}],w.map((_,i)=>'W'+(i+1)));
 forecastData=f;
 let cohorts='<table><tr><th>First week</th><th>Buyers</th>'+Array.from({length:8},(_,i)=>'<th>+'+i+'</th>').join('')+'</tr>';
 for(let i=1;i<=8;i++){
   let rows=ret.filter(r=>r[0]==i);
   cohorts+='<tr><td>Week '+i+'</td><td>'+rows[0][1]+'</td>'+rows.map(r=>'<td title="'+r[3]+' active buyers" style="background:rgba(8,123,114,'+Math.min(.46,Math.max(.06,(r[4]-25)/24))+')">'+Number(r[4]).toFixed(1)+'%</td>').join('')+'</tr>';
 }
 el('cohort').innerHTML=cohorts+'</table>';
 el('days').innerHTML='<table><tr><th>City</th><th>Night buyers</th><th>Others</th><th>Adjusted gap</th><th>95% bounds</th></tr>'+days.map(r=>'<tr><td>'+r[0]+'</td>'+[5,6,7].map(i=>'<td>'+Number(r[i]).toFixed(3)+'</td>').join('')+'<td>'+Number(r[8]).toFixed(3)+' to '+Number(r[9]).toFixed(3)+'</td></tr>').join('')+'</table>';
 demand();
}
function demand(){
 if(!forecastData.length)return;
 let city=el('f0').value,f=forecastData.filter(r=>r[0]==city);
 let actual=data.filter(r=>r[6]=='total'&&r[0]==city&&r[1]=='Night'&&r[2]!='All'&&r[3]=='All').sort((a,b)=>a[2]-b[2]).map(r=>+r[7]);
 let empty=Array(8).fill(null);
 plot('outlook',[{v:actual,c:ink,title:'Actual'},{v:empty.concat(f.map(r=>+r[3])),c:teal,title:'Baseline'},{v:empty.concat(f.map(r=>+r[6])),c:rust,title:'Paid',dash:'5,3'}],Array.from({length:12},(_,i)=>'W'+(i+1)),f.map(r=>[+r[4],+r[5]]));
 el('plan').textContent=city+' · '+(4*f[0][3]).toLocaleString('en-IN')+' expected over four weeks, or '+(4*f[0][6]).toLocaleString('en-IN')+' at ₹25. Week 12 baseline range '+f[3][4]+'–'+f[3][5]+'.';
}
