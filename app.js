'use strict';

const ids = ['payments','retail','retention','appointments','economy'];
const primaryMetric = {payments:1,retail:0,retention:1,appointments:2,economy:0};
const colors = {payments:'#087d79',retail:'#247d90',retention:'#537d39',appointments:'#a16646',economy:'#2f6286'};
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
let projects = [], filter = 'all', selected = null;

const format = (n, unit) => unit === 'ZAR' ? 'R' + n.toLocaleString('en-ZA',{maximumFractionDigits:2}) : unit === '%' ? n.toLocaleString('en-ZA',{maximumFractionDigits:2})+'%' : n.toLocaleString('en-ZA',{maximumFractionDigits:2}) + (unit && unit !== 'count' ? ' '+unit : '');
const axisText = (n, unit) => {
  if(unit==='ZAR') return Math.abs(n)>=1000 ? 'R'+(n/1000).toFixed(0)+'k' : 'R'+Math.round(n);
  return (Math.abs(n)>=1000 ? (n/1000).toFixed(1)+'k' : Number(n.toFixed(1)))+(unit==='%'?'%':'');
};
const shortLabel = (text, many) => {
  const str=String(text);
  if(!many) return str.length>19?str.slice(0,18)+'…':str;
  const month=str.match(/^(?:20\d\d[- ]?)(\d\d)$/);
  if(month) return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][Number(month[1])-1] || str;
  return str.length>8?str.slice(0,7)+'…':str;
};

// Render summary-chart series without a remote chart library. Keep zero in the
// scale for bars and support negatives; every mark contains its exact value.
function chartSVG(chart, color, mode='detail') {
  const values=chart.values.map(Number), labels=chart.labels;
  const hero=mode==='hero', preview=mode==='preview', compact=preview||hero;
  const w=520,h=compact?170:250,l=compact?42:60,r=13,t=14,b=compact?30:(labels.length>7?49:42);
  const plotW=w-l-r,plotH=h-t-b;
  let low=Math.min(0,...values),high=Math.max(0,...values);
  if(high===low) high=low+1;
  const span=high-low,step=span/4,power=Math.pow(10,Math.floor(Math.log10(step)));
  const normalized=step/power,nice=(normalized<=1?1:normalized<=2?2:normalized<=2.5?2.5:normalized<=5?5:10)*power;
  low=Math.floor(low/nice)*nice;high=Math.ceil(high/nice)*nice;
  if(high===low)high=low+nice;
  const y=v => t+((high-v)/(high-low))*plotH;
  const x=i=>l+(i+.5)*plotW/Math.max(1,values.length);
  const fg=hero?'#b4d2cb':'#647b76',grid=hero?'#42625f':'#dde7df',stroke=hero?'#ace8b6':color;
  const count=Math.round((high-low)/nice);
  let ticks='';
  for(let i=0;i<=count;i++){
    const v=low+i*nice,yy=y(v);
    ticks+='<line x1="'+l+'" x2="'+(w-r)+'" y1="'+yy+'" y2="'+yy+'" stroke="'+grid+'" stroke-width="'+(Math.abs(v)<1e-8?1.5:0.8)+'"/><text x="'+(l-6)+'" y="'+(yy+4)+'" text-anchor="end" fill="'+fg+'" font-size="10">'+esc(axisText(v,chart.unit))+'</text>';
  }
  let marks='';
  if(chart.type==='line'){
    marks='<polyline points="'+values.map((v,i)=>x(i)+','+y(v)).join(' ')+'" fill="none" stroke="'+stroke+'" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>';
    marks+=values.map((v,i)=>'<circle cx="'+x(i)+'" cy="'+y(v)+'" r="'+(compact?3:4)+'" fill="'+stroke+'" stroke="'+(hero?'#102728':'white')+'" stroke-width="1"><title>'+esc(labels[i]+': '+format(v,chart.unit))+'</title></circle>').join('');
  }else{
    const barW=Math.min(64,plotW/values.length*.58);
    marks=values.map((v,i)=>'<rect x="'+(x(i)-barW/2)+'" y="'+Math.min(y(v),y(0))+'" width="'+barW+'" height="'+Math.max(.7,Math.abs(y(v)-y(0)))+'" rx="3" fill="'+stroke+'" opacity="'+(i%2?'.78':'1')+'"><title>'+esc(labels[i]+': '+format(v,chart.unit))+'</title></rect>').join('');
  }
  const labelMarks=labels.map((name,i)=>{
    if(compact && labels.length>7 && i%2!==0 && i!==labels.length-1)return '';
    const label=shortLabel(name,labels.length>6);
    const rotate=!compact&&labels.length>7&&label.length>3;
    return '<text x="'+x(i)+'" y="'+(t+plotH+17)+'" text-anchor="'+(rotate?'end':'middle')+'" '+(rotate?'transform="rotate(-35 '+x(i)+' '+(t+plotH+17)+')"':'')+' fill="'+fg+'" font-size="'+(compact?10:11)+'">'+esc(label)+'</text>';
  }).join('');
  return '<svg role="img" aria-label="'+esc(chart.title+'; exact values in data table')+'" viewBox="0 0 '+w+' '+h+'" xmlns="http://www.w3.org/2000/svg"><title>'+esc(chart.title)+'</title>'+ticks+marks+labelMarks+'</svg>';
}

function renderHero() {
  const p=projects.find(p=>p.id==='payments');if(!p)return;
  $('heroMetrics').innerHTML=p.metrics.slice(1,4).map(m=>'<div><strong>'+esc(m.value)+'</strong><span>'+esc(m.label)+'</span></div>').join('');
  const chart=p.charts.find(x=>x.type==='line')||p.charts[0];
  $('heroChart').innerHTML='<p style="color:#bdd4ce;font-size:12px;margin:8px 0 0">'+esc(chart.title)+'</p>'+chartSVG(chart,'#82d6c2','hero');
}

function renderProjects() {
  const shown=projects.filter(p=>filter==='all'||(filter==='public'?p.id==='economy':p.id!=='economy'));
  $('projects').innerHTML=shown.map(p=>{
    const m=p.metrics[primaryMetric[p.id]]||p.metrics[0];
    const chart=p.charts[0];
    return '<article class="project-card"><div class="project-top"><span class="project-type">'+esc(p.domain)+'</span><span class="badge '+(p.id==='economy'?'public':'')+'">'+(p.id==='economy'?'World Bank data':'Synthetic data')+'</span></div><h3>'+esc(p.title)+'</h3><p>'+esc(p.subtitle)+'</p><div class="preview-card"><div class="preview-label">KEY MEASURE</div><div class="preview-metric"><strong>'+esc(m.value)+'</strong><span>'+esc(m.label)+'</span></div><div class="preview-label">'+esc(chart.title)+(chart.unit?' · '+esc(chart.unit):'')+'</div>'+chartSVG(chart,colors[p.id],'preview')+'</div><div class="tags">'+p.tools.map(t=>'<span class="tag">'+esc(t)+'</span>').join('')+'</div><button class="card-open" data-case="'+esc(p.id)+'" aria-label="Open '+esc(p.title)+' case study"><span>Explore case study</span><span>View analysis</span></button></article>';
  }).join('')||'<p class="muted">No projects match this filter.</p>';
}

function chartPanel(c,p,i) {
  const id=p.id+'-chart-'+i;
  return '<article class="chart-panel"><h3>'+esc(c.title)+'</h3><p>'+esc(c.unit||'Value')+' · '+esc(c.type==='line'?'Trend':'Comparison')+'</p><div class="chart-toolbar" role="group" aria-label="Display '+esc(c.title)+'"><button class="chart-toggle" aria-pressed="true" data-chart="'+id+'" data-mode="visual">Chart</button><button class="chart-toggle" aria-pressed="false" data-chart="'+id+'" data-mode="table">Data table</button></div><div id="'+id+'-visual">'+chartSVG(c,colors[p.id])+'</div><div id="'+id+'-table" hidden><table class="data-table"><caption class="muted">'+esc(c.title)+'</caption><thead><tr><th scope="col">Category</th><th scope="col">'+esc(c.unit||'Value')+'</th></tr></thead><tbody>'+c.labels.map((name,j)=>'<tr><th scope="row">'+esc(name)+'</th><td>'+esc(format(Number(c.values[j]),c.unit))+'</td></tr>').join('')+'</tbody></table></div></article>';
}

const list=(items,ordered=false)=>'<'+(ordered?'ol':'ul')+'>'+items.map(item=>'<li>'+esc(item)+'</li>').join('')+'</'+(ordered?'ol':'ul')+'>';
function openCase(id, scroll=true) {
  const p=projects.find(item=>item.id===id);if(!p)return;
  selected=id;
  const links=p.files.map(f=>'<a download href="projects/'+p.id+'/'+encodeURI(f.path)+'">'+esc(f.label)+'</a>').join('');
  $('caseContent').innerHTML='<div class="case-shell"><button class="back" id="back">Return to all projects</button><div class="project-top"><span class="project-type">'+esc(p.domain)+'</span><span class="badge '+(p.id==='economy'?'public':'')+'">'+(p.id==='economy'?'PUBLIC DATA':'SYNTHETIC DEMONSTRATION')+'</span></div><h2 id="caseTitle">'+esc(p.title)+'</h2><p class="case-description">'+esc(p.subtitle)+'</p><div class="case-question"><strong>BUSINESS QUESTION</strong>'+esc(p.question)+'</div><div class="tags">'+p.tools.map(t=>'<span class="tag">'+esc(t)+'</span>').join('')+'</div><div class="metrics-grid">'+p.metrics.map(m=>'<div class="metric"><span>'+esc(m.label)+'</span><strong>'+esc(m.value)+'</strong><small>'+esc(m.detail)+'</small></div>').join('')+'</div><div class="charts-grid">'+p.charts.map((c,i)=>chartPanel(c,p,i)).join('')+'</div><div class="case-notes"><div class="note-card"><h3>What the data shows</h3>'+list(p.findings)+'</div><div class="note-card"><h3>Recommendations</h3>'+list(p.recommendations)+'</div></div><div class="note-card"><h3>How the analysis was conducted</h3>'+list(p.method,true)+'</div><div class="case-source"><strong>Data source & limitations</strong><p>'+esc(p.source)+'</p></div><div class="downloads"><h3>Reproduce this project</h3><p class="muted">Download the data, run the Python script or open the notebook in Google Colab. These are independent learning projects.</p><div class="download-list"><a href="projects/'+p.id+'/project.zip" download>Download full project ZIP</a>'+links+'</div></div></div>';
  $('case').hidden=false;
  if(scroll){$('case').scrollIntoView({behavior:'smooth',block:'start'});}
}

function closeCase() {
  selected=null;$('case').hidden=true;$('caseContent').innerHTML='';location.hash='work';
}
document.querySelector('.filters').addEventListener('click',e=>{
  const button=e.target.closest('[data-filter]');if(!button)return;
  filter=button.dataset.filter;
  document.querySelectorAll('[data-filter]').forEach(btn=>{const on=btn===button;btn.classList.toggle('active',on);btn.setAttribute('aria-pressed',String(on));});
  renderProjects();
});
$('projects').addEventListener('click',e=>{
  const button=e.target.closest('[data-case]');if(button)location.hash='case-'+button.dataset.case;
});
$('case').addEventListener('click',e=>{
  if(e.target.closest('#back')){closeCase();return;}
  const button=e.target.closest('[data-chart]');if(!button)return;
  const id=button.dataset.chart,mode=button.dataset.mode;
  document.querySelectorAll('[data-chart="'+id+'"]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  $(id+'-visual').hidden=mode!=='visual';$(id+'-table').hidden=mode!=='table';
});
function syncHash(){
  const match=location.hash.match(/^#case-(\w+)$/);
  if(match && ids.includes(match[1]))openCase(match[1]);
  else if(selected){selected=null;$('case').hidden=true;$('caseContent').innerHTML='';}
}
window.addEventListener('hashchange',syncHash);
Promise.all(ids.map(id=>fetch('projects/'+id+'/summary.json').then(r=>{if(!r.ok)throw Error(id+' did not load');return r.json();}))).then(data=>{
  projects=data;renderHero();renderProjects();syncHash();
}).catch(error=>{$('projects').innerHTML='<p role="alert">Project summaries could not be loaded. Try refreshing. '+esc(error.message)+'</p>';});
