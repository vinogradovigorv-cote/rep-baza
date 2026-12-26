const tg = window.Telegram.WebApp; tg.expand();
const uid = 9235947433;
let nextDt = null, tickId = null;

function fmt(ts){return new Date(ts*1000).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});}

function renderTimer(){
  const el = document.getElementById('timer');
  const d = new Date(nextDt*1000) - Date.now();
  if(d<=0){el.innerHTML='Занятие сейчас!';clearInterval(tickId);return;}
  const dd=Math.floor(d/86400000),hh=Math.floor(d/3600000)%24,mm=Math.floor(d/60000)%60,ss=Math.floor(d/1000)%60;
  el.innerHTML=[[dd,'дней'],[hh,'часов'],[mm,'мин'],[ss,'сек']]
    .map(([v,l])=>`<div class="u"><b>${String(v).padStart(2,'0')}</b><span>${l}</span></div>`).join('');
}

fetch(`/api/me?tg_id=${uid}`).then(r=>r.json()).then(d=>{
  document.getElementById('status').innerHTML =
    `<div class="row"><span class="big">${d.user.name}</span><span class="pill">баланс: ${d.user.balance}</span></div>`;
  const L=d.lessons;
  document.getElementById('lessons').innerHTML = L.length ? L.map(l=>{
    if(l===L[0] && l.dt*1000>Date.now()) nextDt=l.dt;
    return `<div class="card"><div class="row"><b>${l.subject}</b><span class="pill ${l.status}">${l.status}</span></div>
      <div class="muted">${fmt(l.dt)}</div></div>`;
  }).join('') : '<p class="muted">Нет запланированных занятий.</p>';
  document.getElementById('pays').innerHTML = d.payments.length ? d.payments.map(p=>
    `<div class="card"><div class="row"><span>${p.amount}₽ · ${p.lessons_count} зан.</span><span class="pill ${p.status}">${p.status}</span></div>
     <div class="muted">${fmt(p.created_at)}</div></div>`).join('') : '<p class="muted">Нет платежей.</p>';
  if(nextDt){document.getElementById('timerBlock').style.display='block';renderTimer();tickId=setInterval(renderTimer,1000);}
});
