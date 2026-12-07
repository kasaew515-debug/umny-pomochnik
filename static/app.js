const form = document.getElementById('askForm');
const input = document.getElementById('question');
const chat = document.getElementById('chat');
const welcome = document.getElementById('welcome');
const send = document.getElementById('send');
const mode = document.getElementById('mode');
let history = [];

function addMessage(role, text, extraClass='') {
  welcome.style.display = 'none';
  const row = document.createElement('div');
  row.className = `message ${role} ${extraClass}`;
  if (role === 'assistant') {
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = '✦';
    row.appendChild(avatar);
  }
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  row.appendChild(bubble);
  chat.appendChild(row);
  row.scrollIntoView({behavior:'smooth', block:'end'});
  return row;
}

async function ask(question) {
  const clean = question.trim();
  if (!clean || send.disabled) return;
  addMessage('user', clean);
  input.value = '';
  input.style.height = 'auto';
  const typing = addMessage('assistant', 'Думаю над ответом…', 'typing');
  send.disabled = true;
  try {
    const response = await fetch('/api/ask', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({question:clean, mode:mode.value, history})
    });
    const data = await response.json();
    typing.remove();
    if (!response.ok) {
      addMessage('assistant', data.error || 'Не удалось получить ответ.');
    } else {
      addMessage('assistant', data.answer);
      history.push({role:'user', text:clean}, {role:'assistant', text:data.answer});
      history = history.slice(-8);
    }
  } catch (e) {
    typing.remove();
    addMessage('assistant', 'Не удалось подключиться к серверу. Проверь, запущен ли проект и есть ли интернет.');
  } finally {
    send.disabled = false;
    input.focus();
  }
}

form.addEventListener('submit', e => { e.preventDefault(); ask(input.value); });
input.addEventListener('input', () => { input.style.height='auto'; input.style.height=Math.min(input.scrollHeight,140)+'px'; });
document.querySelectorAll('.suggestion').forEach(btn => btn.addEventListener('click', () => ask(btn.dataset.q)));
document.getElementById('newChat').addEventListener('click', () => {
  chat.innerHTML = '';
  history = [];
  welcome.style.display = '';
  input.focus();
});
