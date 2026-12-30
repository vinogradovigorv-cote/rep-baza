const tg = window.Telegram.WebApp; tg.expand();
const INIT = tg.initData || '';
const uid = (tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user.id : null;
if(!uid){document.getElementById('status').innerHTML='<p style=color:red>Откройте через Telegram</p>';throw new Error('no user');}

const statusEl = document.getElementById('status');
if(statusEl) statusEl.innerHTML = `<p style="font-size:12px;color:#888">uid: ${uid}</p>`;

let nextDt = null, tickId = null;
let day = new Date(); day.setHours(0,0,0,0);
let myLessons = [];

function fmt(ts){return new Date(ts*1000).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});}
function iso(d){return d.toISOString().slice(0,10);}
function label(d){return d.toLocaleDateString('ru-RU',{weekday:'long',day:'2-digit',month:'long'});}

function renderTimer(){
  const el=document.getElementById('timer'); if(!el) return;
  if(!nextDt){el.innerHTML='';return;}
  const diff=new Date(nextDt*1000)-Date.now();
  if(diff<=0){el.innerHTML='Занятие сейчас!';clearInterval(tickId);return;}
  const dd=Math.floor(diff/86400000),hh=Math.floor(diff/3600000)%24,mm=Math.floor(diff/60000)%60,ss=Math.floor(diff/1000)%60;
  el.innerHTML=[[dd,'дней'],[hh,'ч'],[mm,'мин'],[ss,'сек']].map(([v,l])=>`<div class="u"><b>${String(v).padStart(2,'0')}</b><span>${l}</span></div>`).join('');
}

function renderCal(){
  const box=document.getElementById('lessons'); if(!box) return;
  if(!document.getElementById('cal')){
    box.innerHTML='<div class="nav"><button class="btn ghost" id="prev">←</button><b id="daylabel"></b><button class="btn ghost" id="next">→</button></div><div class="cal" id="cal"></div>';
    document.getElementById('prev').onclick=()=>{day.setDate(day.getDate()-1);renderCal();};
    document.getElementById('next').onclick=()=>{day.setDate(day.getDate()+1);renderCal();};
  }
  document.getElementById('daylabel').textContent=label(day);
  const cal=document.getElementById('cal'); cal.innerHTML='';
  for(let h=8;h<=20;h++) cal.insertAdjacentHTML('beforeend',`<div class="hour"><span>${String(h).padStart(2,'0')}:00</span></div>`);
  myLessons.filter(l=>iso(new Date(l.dt*1000))===iso(day)).forEach(l=>{
    const d=new Date(l.dt*1000), top=(d.getHours()-8)*60+d.getMinutes();
    cal.insertAdjacentHTML('beforeend',`<div class="ev" style="top:${top}px"><b>${d.toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})}</b> ${l.subject} <span class="pill">${l.status}</span></div>`);
  });
}

fetch(`/api/me`,{headers:{'X-Telegram-Init-Data':INIT}}).then(r=>{
  if(statusEl) statusEl.innerHTML += `<p style="font-size:12px;color:#888">HTTP: ${r.status}</p>`;
  return r.json();
}).then(d=>{
  if(!d.user){
    if(statusEl) statusEl.innerHTML += `<p style="font-size:12px;color:red">Нет доступа. uid=${uid}</p>`;
    return;
  }
  if(statusEl) statusEl.innerHTML=`<div class="row"><span class="big">${d.user.name}</span><span class="pill">баланс: ${d.user.balance}</span></div>`;
  myLessons=d.lessons||[];
  const up=myLessons.filter(l=>l.dt*1000>Date.now()).sort((a,b)=>a.dt-b.dt);
  if(up.length){nextDt=up[0].dt;const tb=document.getElementById('timerBlock');if(tb)tb.style.display='block';renderTimer();tickId=setInterval(renderTimer,1000);}
  renderCal();
  document.getElementById('pays').innerHTML=(d.payments&&d.payments.length)?d.payments.map(p=>`<div class="card"><div class="row"><span>${p.lessons_count} зан.</span><span class="pill ${p.status}">${p.status}</span></div><div class="muted">${fmt(p.created_at)}</div></div>`).join(''):'<p class="muted">Нет платежей.</p>';
}).catch(e=>{
  if(statusEl) statusEl.innerHTML += `<p style="font-size:12px;color:red">Error: ${e.message}</p>`;
});
