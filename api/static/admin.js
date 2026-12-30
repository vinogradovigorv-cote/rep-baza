const tg = window.Telegram.WebApp; tg.expand();
const INIT = tg.initData || '';
const H = {'Content-Type':'application/json','X-Telegram-Init-Data':INIT};
let day = new Date(); day.setHours(0,0,0,0);
let students = [];

const iso = d => d.toISOString().slice(0,10);
const label = d => d.toLocaleDateString('ru-RU',{weekday:'long',day:'2-digit',month:'long'});

function showTab(name){
  document.getElementById('tab-cal').style.display = name==='cal'?'block':'none';
  document.getElementById('tab-students').style.display = name==='students'?'block':'none';
  document.getElementById('tabCalBtn').classList.toggle('active', name==='cal');
  document.getElementById('tabStuBtn').classList.toggle('active', name==='students');
}

async function loadStudents(){
  const r = await fetch('/admin/students_full',{headers:H});
  console.log('students_full status:', r.status, 'initData:', INIT.length);
  if(!r.ok){ document.getElementById('stTable').innerHTML = '<tr><td colspan=6>Ошибка '+r.status+': '+(await r.text())+'</td></tr>'; return; }
  students = await r.json();
  document.getElementById('stSelect').innerHTML = students.map(s=>`<option value="${s.tg_id}">${s.name} (${s.phone})</option>`).join('');
  document.getElementById('stTable').innerHTML =
    '<tr><td colspan=6><button class="btn" onclick="addStudent()">+ ученик</button></td></tr><tr><th>Имя</th><th>Тел</th><th>Проведено</th><th>Оплачено</th><th>Сумма</th><th></th></tr>' +
    students.map(s=>`<tr><td>${s.name}</td><td>${s.phone}</td><td>${s.done}</td><td>${s.balance}</td><td>${s.paid_sum} ₽</td>
      <td><button class="btn ghost" onclick="addLessonFor(${s.tg_id})">+занятие</button>
          <button class="btn ghost" onclick="credit(${s.tg_id})">+1</button>
          <button class="btn ghost" onclick="del(${s.tg_id})">🗑</button></td></tr>`).join('');
}

function addLessonFor(id){
  document.getElementById('stSelect').value = id;
  document.getElementById('dDate').value = iso(day);
  showTab('cal');
}

async function credit(id){await fetch('/admin/mock_credit',{method:'POST',headers:H,body:JSON.stringify({tg_id:id})});loadStudents();}

async function loadCal(){
  document.getElementById('dayLabel').textContent = label(day);
  const rows = await (await fetch('/admin/lessons?day='+iso(day),{headers:H})).json();
  const cal = document.getElementById('cal'); cal.innerHTML='';
  for(let h=8;h<=20;h++){cal.insertAdjacentHTML('beforeend',`<div class="hour"><span class="h">${String(h).padStart(2,'0')}:00</span></div>`);}
  rows.forEach(l=>{
    const d = new Date(l.dt*1000);
    const top = (d.getHours()-8)*60 + d.getMinutes();
    cal.insertAdjacentHTML('beforeend',
      `<div class="ev" style="top:${top}px"><span class="x" onclick="cancel(${l.id})">✕</span>
       <b>${d.toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})} ${l.name}</b>
       ${l.subject} <span class="pill ${l.status}">${l.status}</span>
       ${l.status==='scheduled'?`<button class="btn ghost" onclick="done(${l.id})">✓</button>`:''}</div>`);
  });
}
async function done(id){await post('/admin/lesson_status',{id,status:'completed'});loadCal();loadStudents();}
async function cancel(id){await post('/admin/lesson_status',{id,status:'cancelled'});loadCal();}
async function post(u,b){await fetch(u,{method:'POST',headers:H,body:JSON.stringify(b)});}

document.getElementById('addBtn').onclick = async ()=>{
  const dt = new Date(document.getElementById('dDate').value+'T'+document.getElementById('dTime').value).getTime()/1000;
  await post('/admin/create_lesson',{student_tg_id:+document.getElementById('stSelect').value,dt,subject:document.getElementById('dSub').value});
  loadCal();
};
document.getElementById('prev').onclick=()=>{day.setDate(day.getDate()-1);loadCal();};
document.getElementById('next').onclick=()=>{day.setDate(day.getDate()+1);loadCal();};
document.getElementById('dDate').value = iso(day);

loadStudents(); loadCal(); showTab('cal');

async function del(id){
  if(!confirm('Удалить ученика и его занятия? Платежи останутся.')) return;
  const r = await fetch('/admin/delete-student',{method:'POST',headers:H,body:JSON.stringify({tg_id:id})});
  if(!r.ok){alert('Ошибка '+r.status); return;}
  loadStudents(); loadCal();
}

async function addStudent(){
  const name = prompt('Имя ученика:'); if(!name) return;
  const phone = prompt('Телефон (79991234567):'); if(!phone) return;
  const r = await fetch('/admin/add_student',{method:'POST',headers:H,body:JSON.stringify({name,phone})});
  if(!r.ok){alert('Ошибка '+r.status); return;}
  const d = await r.json();
  alert(d.note);
  loadStudents();
}
