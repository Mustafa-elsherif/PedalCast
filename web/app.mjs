import {parse,summarize} from './plan.mjs';
const $=id=>document.getElementById(id);
const [rows,metrics]=await Promise.all([fetch('replay.csv').then(r=>r.text()),fetch('metrics.json').then(r=>r.json())]);
const days=parse(rows), time=h=>String(h).padStart(2,'0')+':00';
for(const day of days.keys())$('day').add(new Option(day,day));
$('day').value='2012-10-03';
function draw(){
 const day=days.get($('day').value), cap=+$('cap').value,key=$('model').value,h=+$('hour').value;
 const s=summarize(day,cap,key);
 $('value').textContent=cap;
 $('stats').innerHTML=[['Predicted peak',Math.round(s.peak[key])],['Peak hour',time(s.peak.hour)],['Hours over threshold',s.alerts],['Missed busy hours',s.missed]].map(([k,v])=>`<span>${k}<b>${v}</b></span>`).join('');
 const x=i=>51+i*29.8,y=v=>267-v/4.5;
 let svg='';
 for(let n=0;n<=1000;n+=200)svg+=`<path d="M48 ${y(n)}H745" stroke="#dae3dc"/><text x="3" y="${y(n)+5}" fill="#46574f">${n}</text>`;
 for(let i=0;i<24;i+=3)svg+=`<text x="${x(i)-10}" y="292" fill="#46574f">${time(i)}</text>`;
 day.forEach((r,i)=>{
  if(!r){svg+=`<rect x="${x(i)-9}" y="32" width="18" height="235" fill="#ddd"/>`;return}
  const prev=day[i-1];
  if(prev&&key==='forecast')svg+=`<polygon fill="#ccebdc" points="${x(i-1)},${y(prev.lower)} ${x(i)},${y(r.lower)} ${x(i)},${y(r.upper)} ${x(i-1)},${y(prev.upper)}"/>`;
 });
 svg+=`<path d="M48 ${y(cap)}H745" stroke="#ab470f" stroke-width="2" stroke-dasharray="6 5"/><path d="M${x(h)} 20V267" stroke="#727e79"/>`;
 for(const [k,c] of [[key,'#087758'],['actual','#644acf']])day.forEach((r,i)=>{
  if(!r)return;
  if(day[i-1])svg+=`<path d="M${x(i-1)} ${y(day[i-1][k])}L${x(i)} ${y(r[k])}" fill="none" stroke="${c}" stroke-width="3"/>`;
  svg+=`<circle cx="${x(i)}" cy="${y(r[k])}" r="${i===h?6:3}" fill="${c}"/>`;
 });
 $('chart').innerHTML=svg;
 $('band').hidden=key!=='forecast';
 const r=day[h];
 $('focus').textContent=time(h)+(r?' · Forecast '+Math.round(r[key])+' · Observed '+r.actual+(key==='forecast'?' · Interval '+Math.round(r.lower)+'–'+Math.round(r.upper):''):' · Missing observation');
 $('note').textContent='Daily mean absolute error: '+s.mae.toFixed(1)+' rentals across '+day.filter(Boolean).length+' observed hours. Gaps are excluded. The Extra Trees interval targeted 90% coverage and reached '+(metrics.coverage*100).toFixed(1)+'% on the full test set.';
}
for(const id of ['cap','day','hour','model'])$(id).oninput=draw;
document.querySelector('tbody').innerHTML=Object.entries(metrics.test_metrics).map(([k,v])=>`<tr><td>${k.replace('_',' ')}</td><td>${v.mae.toFixed(2)}</td><td>${v.rmse.toFixed(2)}</td><td>${(v.wape*100).toFixed(1)}%</td></tr>`).join('');
draw();
