export function parse(text) {
  const days=new Map();
  for(const row of text.trim().split(/\r?\n/).slice(1)){
    const [time,...fields]=row.split(',');
    const [day,h]=time.split('T');
    if(!days.has(day))days.set(day,Array(24).fill(null));
    const [actual,forecast,baseline,lower,upper]=fields.map(Number);
    days.get(day)[+h]={hour:+h,actual,forecast,baseline,lower,upper};
  }
  return days;
}
export function summarize(day,capacity,key){
  const rows=day.filter(Boolean);
  if(!rows.length)return null;
  return {peak:rows.reduce((a,b)=>a[key]>b[key]?a:b),
    alerts:rows.filter(r=>r[key]>capacity).length,
    missed:rows.filter(r=>r[key]<=capacity&&r.actual>capacity).length,
    mae:rows.reduce((s,r)=>s+Math.abs(r.actual-r[key]),0)/rows.length};
}
