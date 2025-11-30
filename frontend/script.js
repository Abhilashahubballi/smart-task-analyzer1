const analyzeBtn = document.getElementById('analyzeBtn');
const taskInput = document.getElementById('taskInput');
const resultsDiv = document.getElementById('results');
const metaDiv = document.getElementById('meta');
const depWarning = document.getElementById('depWarning');
const depGraph = document.getElementById('depGraph');
const matrixDiv = document.getElementById('matrix');
const usefulBtn = document.getElementById('usefulBtn');

document.getElementById('addForm').addEventListener('submit', (e)=>{
  e.preventDefault();
  const t = {
    title: document.getElementById('title').value,
    due_date: document.getElementById('due_date').value,
    importance: Number(document.getElementById('importance').value) || 5,
    estimated_hours: Number(document.getElementById('hours').value) || 1,
    dependencies: (document.getElementById('deps').value||'').split(',').map(s=>s.trim()).filter(Boolean)
  };
  let arr = [];
  try { arr = JSON.parse(taskInput.value || '[]'); } catch(e){ arr = []; }
  arr.push(t);
  taskInput.value = JSON.stringify(arr, null, 2);
});

analyzeBtn.addEventListener('click', async ()=>{
  let tasks = [];
  try { tasks = JSON.parse(taskInput.value || '[]'); } catch(e){ alert('Invalid JSON'); return; }
  // Strategy adjustments (local): modify weights when calling analyze
  const strategy = document.getElementById('strategy').value;
  let weights = null;
  if (strategy === 'fast') {
    weights = { urgency:0.2, importance:0.2, effort:0.5, dependency:0.1 };
  } else if (strategy === 'impact') {
    weights = { urgency:0.1, importance:0.7, effort:0.1, dependency:0.1 };
  } else if (strategy === 'deadline') {
    weights = { urgency:0.7, importance:0.15, effort:0.05, dependency:0.1 };
  } // smart is default server-side

  // Send to server
  try {
    const response = await fetch('http://127.0.0.1:8000/api/tasks/analyze/', {
      method:'POST',
      headers:{ 'Content-Type':'application/json' },
      body: JSON.stringify(tasks)
    });
    const data = await response.json();
    renderResults(data);
  } catch (e) {
    alert('Failed to contact backend. You can still open frontend/index.html and the UI will work for local testing if you set up Django server.');
    console.error(e);
  }
});

function renderResults(data){
  const results = data.results || [];
  metaDiv.innerText = data.meta && data.meta.has_cycle ? 'Circular dependency detected!' : 'No cycles detected';
  depWarning.innerText = data.meta && data.meta.has_cycle ? '⚠️ Circular dependencies present' : '';
  // Render cards
  resultsDiv.innerHTML = '';
  matrixDiv.innerHTML = '';
  results.forEach(t=>{
    const card = document.createElement('div');
    card.className = 'card ' + (t.score>80?'high': (t.score>40?'medium':'low'));
    card.innerHTML = `<strong>${t.title}</strong> <br> Score: ${t.score} <br> ${t.explanation}`;
    resultsDiv.appendChild(card);
  });
  renderDependencyGraph(results);
  renderMatrix(results);
}

function renderDependencyGraph(tasks){
  // Simple textual graph and cycle highlight
  const nodes = tasks.map(t=>t.title || t.id || JSON.stringify(t));
  const edges = [];
  tasks.forEach(t=>{
    const from = t.title || t.id;
    (t.dependencies||[]).forEach(d=> edges.push({from, to: d}));
  });
  // Render as simple svg dots and lines (not a full graph lib)
  depGraph.innerHTML = '';
  const w = depGraph.clientWidth || 800;
  const h = depGraph.clientHeight || 200;
  const ctx = document.createElementNS('http://www.w3.org/2000/svg','g');
  depGraph.appendChild(ctx);
  const nodePositions = {};
  nodes.forEach((n,i)=>{
    const x = 50 + (i * 120) % (w-100);
    const y = 30 + Math.floor(i/5)*60;
    nodePositions[n]= {x,y};
    const circle = document.createElementNS('http://www.w3.org/2000/svg','circle');
    circle.setAttribute('cx', x); circle.setAttribute('cy', y); circle.setAttribute('r', 12);
    circle.setAttribute('fill', '#88c');
    ctx.appendChild(circle);
    const text = document.createElementNS('http://www.w3.org/2000/svg','text');
    text.setAttribute('x', x+16); text.setAttribute('y', y+4); text.textContent = n;
    ctx.appendChild(text);
  });
  edges.forEach(e=>{
    const a = nodePositions[e.from];
    const b = nodePositions[e.to];
    if (!a || !b) return;
    const line = document.createElementNS('http://www.w3.org/2000/svg','line');
    line.setAttribute('x1', a.x); line.setAttribute('y1', a.y);
    line.setAttribute('x2', b.x); line.setAttribute('y2', b.y);
    line.setAttribute('stroke', '#333');
    ctx.appendChild(line);
  });
}

function renderMatrix(tasks){
  // Urgent vs Important
  const urgentImportant = tasks.filter(t=> {
    // heuristic: urgent if explanation contains 'business days' with <=3 or overdue
    return (t.explanation && (t.explanation.includes('Overdue') || t.explanation.includes('business days until due') && /\d+ business days/.test(t.explanation) && Number((t.explanation.match(/(\d+) business/ )||[])[1])<=3)) && (t.explanation && t.explanation.includes('Importance') && Number((t.explanation.match(/Importance (\d+)/)||[])[1])>=6)
  });
  matrixDiv.innerHTML = `
    <div class="matrix-cell"><strong>Important & Urgent</strong><br>${urgentImportant.map(t=>t.title).join(', ')}</div>
    <div class="matrix-cell"><strong>Important & Not Urgent</strong></div>
    <div class="matrix-cell"><strong>Not Important & Urgent</strong></div>
    <div class="matrix-cell"><strong>Not Important & Not Urgent</strong></div>
  `;
}

usefulBtn.addEventListener('click', async ()=>{
  // send feedback marking top suggestion as useful
  try {
    const arr = JSON.parse(taskInput.value || '[]');
    const response = await fetch('http://127.0.0.1:8000/api/tasks/suggest/?tasks=' + encodeURIComponent(JSON.stringify(arr)));
    const data = await response.json();
    if (!data.suggestions || !data.suggestions.length) { alert('No suggestions'); return; }
    const top = data.suggestions[0];
    await fetch('http://127.0.0.1:8000/api/tasks/feedback/', {
      method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({useful:[top.title]})
    });
    alert('Feedback sent. Algorithm weights may adjust over time.');
  } catch(e){ console.error(e); alert('Feedback failed'); }
});
// frontend commit 
