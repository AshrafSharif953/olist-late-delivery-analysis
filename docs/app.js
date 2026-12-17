'use strict';
const $=id=>document.getElementById(id);
const fmt=new Intl.NumberFormat('en-US');
const pct=(x,n)=>n?`${(x/n*100).toFixed(1)}%`:'—';
const name=code=>code==='Unassigned'?'Unassigned seller state':code;
const theme={paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'system-ui, sans-serif',color:'#251f21'},margin:{l:46,r:14,t:14,b:48},hoverlabel:{bgcolor:'#254f47',font:{color:'white'}}};
const cfg={responsive:true,displayModeBar:false,scrollZoom:false};
const teal='#34796b';
function options(el,values,all){ const parts=all?[new Option(all,'*')]:[]; el.replaceChildren(...parts,...values.map(v=>new Option(name(v),v))); }
function table(id,rows,columns){
  const body=$(id); body.replaceChildren();
  if(!rows.length){ const tr=body.insertRow();const td=tr.insertCell();td.colSpan=columns;td.textContent='No rows match these filters.';return; }
  for(const values of rows){const tr=body.insertRow(); for(const value of values)tr.insertCell().textContent=value;}
}
function roll(rows,key){
  const groups=new Map();
  for(const row of rows){const k=key(row);const d=groups.get(k)||{key:k,orders:0,late:0};d.orders+=row[3];d.late+=row[4];groups.set(k,d);}
  return [...groups.values()];
}
async function init(){
  const resp=await fetch('data.json'); if(!resp.ok)throw new Error(`Cannot load aggregate data (${resp.status})`);
  const {rows,review,cost,handoff,causes,cost_assumptions,drivers}=await resp.json();
  const money=new Intl.NumberFormat('en-US',{style:'currency',currency:'BRL',maximumFractionDigits:0});
  const money2=new Intl.NumberFormat('en-US',{style:'currency',currency:'BRL',minimumFractionDigits:2,maximumFractionDigits:2});
  if(!Array.isArray(rows)||!rows.length)throw new Error('No dashboard data was returned');
  const months=[...new Set(rows.map(r=>r[0]))].sort();
  const codes=i=>[...new Set(rows.map(r=>r[i]))].sort();
  options($('start'),months); options($('end'),months); options($('origin'),codes(1),'All seller states'); options($('dest'),codes(2),'All customer states');
  const defaultFilters=()=>{ $('start').value=months[0];$('end').value=months.at(-1);$('origin').value='*';$('dest').value='*';$('sort').value='late';$('min').value='100'; };
  defaultFilters();
  const plot=!!window.Plotly;
  if(!plot) for(const id of ['trend','route-chart','review'])$(id).hidden=true;
  function render(){
    const lo=$('start').value, hi=$('end').value, origin=$('origin').value, dest=$('dest').value;
    const chosen=rows.filter(([m,a,b])=>m>=lo&&m<=hi&&(origin==='*'||origin===a)&&(dest==='*'||dest===b));
    const counts=chosen.reduce((s,r)=>[s[0]+r[3],s[1]+r[4]],[0,0]);
    const [n,late]=counts;
    $('orders').textContent=fmt.format(n);$('late').textContent=fmt.format(late);$('rate').textContent=pct(late,n);
    $('status').textContent=lo>hi?'The start month is after the end month. Change one of the dates.':
      !n?'There were no recorded delivered orders for this selection.':`${lo} through ${hi}. ${origin==='*'?'All seller states':name(origin)} → ${dest==='*'?'all customer states':dest}.${plot?'':' Charts are unavailable; the tables below still work.'}`;
    const byMonth=roll(chosen,r=>r[0]); const lookup=new Map(byMonth.map(d=>[d.key,d]));
    const points=months.filter(m=>m>=lo&&m<=hi).map(m=>lookup.get(m)||{key:m,orders:0,late:0});
    table('monthly-table',points.map(d=>[d.key,fmt.format(d.orders),fmt.format(d.late),pct(d.late,d.orders)]),4);
    if(plot) Plotly.react('trend',[{x:points.map(d=>d.key),y:points.map(d=>d.orders?d.late/d.orders:null),customdata:points.map(d=>[d.late,d.orders]),type:'scatter',mode:'lines+markers',line:{color:teal,width:3},marker:{size:7},hovertemplate:'%{x}<br>%{y:.1%} late<br>%{customdata[0]:,} of %{customdata[1]:,}<extra></extra>'}],{...theme,height:305,xaxis:{type:'category',nticks:7,automargin:true},yaxis:{tickformat:'.0%',rangemode:'tozero',gridcolor:'#eae9ea',automargin:true}},cfg);
    const assigned=chosen.filter(r=>r[1]!=='Unassigned');
    const all=roll(assigned,r=>`${r[1]} → ${r[2]}`);const totalLate=all.reduce((s,d)=>s+d.late,0);
    const min=Number($('min').value), metric=$('sort').value;
    const key=d=>metric==='rate'?d.late/d.orders:metric==='orders'?d.orders:d.late;
    const eligible=all.filter(d=>d.orders>=min).sort((a,b)=>key(b)-key(a)||b.orders-a.orders||a.key.localeCompare(b.key));
    const ranked=eligible.slice(0,12);
    $('route-status').textContent=ranked.length?`Showing ${ranked.length} of ${eligible.length} eligible routes. Share denominator: ${fmt.format(totalLate)} assigned late deliveries before the minimum-volume cut.`:'No assigned routes meet this selection and minimum volume.';
    table('routes-table',ranked.map(d=>[d.key,fmt.format(d.orders),fmt.format(d.late),pct(d.late,d.orders),pct(d.late,totalLate)]),5);
    causesView(chosen);
    const bars=ranked.slice(0,8).reverse();
    if(plot) Plotly.react('route-chart',[{x:bars.map(key),y:bars.map(d=>d.key),orientation:'h',type:'bar',marker:{color:teal},customdata:bars.map(d=>[d.orders,d.late,pct(d.late,d.orders)]),hovertemplate:'%{y}<br>Delivered: %{customdata[0]:,}<br>Late: %{customdata[1]:,} (%{customdata[2]})<extra></extra>'}],{...theme,height:305,margin:{l:75,r:12,t:8,b:49},xaxis:{title:{text:metric==='rate'?'Late rate':metric==='orders'?'Delivered orders':'Late deliveries'},tickformat:metric==='rate'?'.0%':',d',gridcolor:'#eae9ea',rangemode:'tozero'},yaxis:{automargin:true}},cfg);
  }
  function causesView(chosen){
    const late=chosen.reduce((s,r)=>s+r[4],0);
    const transit=chosen.reduce((s,r)=>s+r[5],0), seller=chosen.reduce((s,r)=>s+r[6],0);
    const both=chosen.reduce((s,r)=>s+r[7],0), unknown=chosen.reduce((s,r)=>s+r[8],0);
    $('cause-status').textContent=`${fmt.format(late)} late orders in this selection: ${pct(transit+both,late)} involve transit beyond the window left by an on-time handoff and ${pct(seller+both,late)} involve a missed seller handoff deadline.`+
      (unknown?` ${fmt.format(unknown)} late order has no recorded carrier handoff.`:'');
    const groups=new Map();
    for(const r of chosen){
      if(r[1]==='Unassigned')continue;
      const k=`${r[1]} → ${r[2]}`;const d=groups.get(k)||{key:k,late:0,transit:0,seller:0,both:0};
      d.late+=r[4];d.transit+=r[5];d.seller+=r[6];d.both+=r[7];groups.set(k,d);
    }
    const ranked=[...groups.values()].sort((a,b)=>b.late-a.late||a.key.localeCompare(b.key)).slice(0,10);
    table('cause-table',ranked.map(d=>[d.key,fmt.format(d.late),fmt.format(d.transit),fmt.format(d.seller),fmt.format(d.both),
      pct(d.seller+d.both,d.late),pct(d.transit+d.both,d.late)]),7);
    if(plot){
      const bars=[...ranked].reverse();
      const trace=(label,key,color)=>({name:label,x:bars.map(d=>d[key]),y:bars.map(d=>d.key),orientation:'h',type:'bar',marker:{color},hovertemplate:`${label}<br>%{y}<br>%{x:,} late orders<extra></extra>`});
      Plotly.react('cause-chart',[trace('Transit only','transit','#34796b'),trace('Both','both','#778987'),trace('Seller handoff only','seller','#c9a227')],
        {...theme,height:320,barmode:'stack',margin:{l:75,r:12,t:8,b:49},xaxis:{title:{text:'Late orders'},gridcolor:'#eae9ea',rangemode:'tozero'},yaxis:{automargin:true},legend:{orientation:'h',y:-0.18}},cfg);
    }
  }
  for(const id of ['start','end','origin','dest','sort','min'])$(id).addEventListener('change',render);
  $('reset').addEventListener('click',()=>{defaultFilters();render();});
  render();
  if(drivers){
    const d=drivers.summary,bf=d.black_friday;
    $('driver-answer').textContent=`${(d.late_share_slow_transit*100).toFixed(0)}% of late orders were slower than the typical delivery for their distance, while ${(d.late_share_promise_too_tight*100).toFixed(1)}% can be explained by a promise shorter than that typical delivery. The median late order lands ${d.median_days_past_promise} days past the promise, and one in ten lands ${d.p90_days_past_promise} days past it.`;
    table('band-table',drivers.bands.map(b=>[b.band,fmt.format(b.orders),pct(b.late_rate,1),b.median_promised,b.median_actual,(b.median_gap>0?'+':'')+b.median_gap]),6);
    table('driver-table',drivers.groups.map(g=>[g.driver,g.group,fmt.format(g.orders),pct(g.late_rate,1)]),4);
    $('driver-note').textContent=`Black Friday week: ${pct(bf.late_rate,1)} late against a ${pct(bf.baseline_late_rate,1)} baseline, with the median actual delivery at ${bf.median_actual} days versus ${bf.baseline_actual}, while the promise moved only from ${bf.baseline_promised} to ${bf.median_promised} days. That is capacity, not a mis-set estimate.`;
    if(plot) Plotly.react('driver-chart',[
      {name:'Median promised days',x:drivers.bands.map(b=>b.band),y:drivers.bands.map(b=>b.median_promised),type:'bar',marker:{color:'#c9d6d2'}},
      {name:'Median actual days',x:drivers.bands.map(b=>b.band),y:drivers.bands.map(b=>b.median_actual),type:'bar',marker:{color:teal}}],
      {...theme,height:300,barmode:'group',yaxis:{title:{text:'Calendar days'},gridcolor:'#eae9ea',rangemode:'tozero'},xaxis:{automargin:true},legend:{orientation:'h',y:-0.25},margin:{l:46,r:14,t:14,b:70}},cfg);
  }
  if(handoff){ table('handoff-table',handoff.map(h=>[h.band,fmt.format(h.orders),fmt.format(h.late),pct(h.rate,1)]),4); }
  if(cost){
    const wanted=['All late orders','Sao Paulo to Rio de Janeiro late orders'];
    const rowsCost=wanted.map(label=>{
      const set=cost.filter(c=>c.population===label); if(!set.length)return null;
      const pick=s=>set.find(c=>c.scenario===s);
      return [label,fmt.format(pick('mid').late_orders),money.format(pick('low').total),money.format(pick('mid').total),money.format(pick('high').total),money2.format(pick('mid').per_late_order)];
    }).filter(Boolean);
    table('cost-table',rowsCost,6);
  }
  if(cost_assumptions){ table('assumption-table',cost_assumptions.map(a=>[a.parameter,a.low,a.mid,a.high,a.basis]),5); }
  $('review-summary').textContent=review.map(x=>`${x.label}: ${x.gap.toFixed(1)} percentage points, ${fmt.format(x.n)} reviews`).join(' · ')+`. Same ${review[0].cells} comparison cells.`;
  if(plot) Plotly.newPlot('review',[{x:review.map(x=>x.gap),y:review.map(x=>x.label),customdata:review.map(x=>x.n),type:'bar',orientation:'h',marker:{color:['#778987',teal]},hovertemplate:'%{y}<br>%{x:.1f} percentage points<br>%{customdata:,} reviews<extra></extra>'}],{...theme,height:230,margin:{l:140,r:10,t:10,b:51},yaxis:{automargin:true,autorange:'reversed'},xaxis:{title:{text:'Gap (percentage points)'},rangemode:'tozero',gridcolor:'#eae9ea'}},cfg);
}
init().catch(error=>{$('status').textContent=`${error.message}. Use the aggregate CSV or try reloading.`;});
