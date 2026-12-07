
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from app.db import init_db, rows, execute
from app.agent import (
    get_pipeline_status,
    get_pipeline_summary,
    inspect_failed_records,
    explain_failure,
    propose_remediation,
    agent_answer
)

app = FastAPI(title='Agentic Data Ops MicroApp', version='1.1.0')


@app.on_event('startup')
def startup():
    init_db()


class Chat(BaseModel):
    question: str


class Approval(BaseModel):
    action: str
    details: str


class ApprovalDecision(BaseModel):
    status: str


@app.get('/', response_class=HTMLResponse)
def home():
    return HTML


@app.get('/api/health')
def health():
    return {'status': 'online', 'app': 'Agentic Data Ops'}


@app.get('/api/runs')
def runs():
    return get_pipeline_status()


@app.get('/api/summary')
def summary():
    return get_pipeline_summary()


@app.get('/api/runs/{run_id}/failed-records')
def failed(run_id: int):
    return inspect_failed_records(run_id)


@app.get('/api/runs/{run_id}/explain')
def explain(run_id: int):
    return explain_failure(run_id)


@app.post('/api/runs/{run_id}/propose-remediation')
def remediate(run_id: int):
    return propose_remediation(run_id)


@app.post('/api/chat')
def chat(req: Chat):
    return agent_answer(req.question)


@app.post('/api/approvals')
def approval(req: Approval):
    i = execute(
        'INSERT INTO approvals(action,details,status) VALUES(?,?,?)',
        (req.action, req.details, 'PENDING')
    )
    return {
        'approval_id': i,
        'status': 'PENDING',
        'message': 'Sent for human review. No data changed.'
    }


@app.get('/api/approvals')
def approvals():
    return rows('SELECT * FROM approvals ORDER BY id DESC')


@app.post('/api/approvals/{approval_id}/decision')
def approval_decision(approval_id: int, req: ApprovalDecision):
    status = req.status.upper()

    if status not in ['APPROVED', 'REJECTED']:
        raise HTTPException(
            status_code=400,
            detail='Status must be APPROVED or REJECTED'
        )

    existing = rows(
        'SELECT id, status FROM approvals WHERE id=?',
        (approval_id,)
    )

    if not existing:
        raise HTTPException(
            status_code=404,
            detail='Approval request not found'
        )

    if existing[0]['status'] != 'PENDING':
        raise HTTPException(
            status_code=400,
            detail='This request has already been reviewed'
        )

    execute(
        'UPDATE approvals SET status=? WHERE id=?',
        (status, approval_id)
    )

    return {
        'approval_id': approval_id,
        'status': status,
        'message': 'Decision recorded. No pipeline data was modified.'
    }


HTML = r'''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DataOps Control Center</title>

<style>
*{box-sizing:border-box}

body{
    margin:0;
    background:#0b1120;
    color:#e5eaf5;
    font-family:Inter,Segoe UI,Arial,sans-serif;
}

header{
    background:#101a2d;
    border-bottom:1px solid #263650;
    padding:22px 5%;
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:15px;
}

h1{margin:0;font-size:23px}
h2{font-size:17px;margin:0 0 18px}
h3{font-size:14px;margin:0 0 10px}

.muted{color:#8e9db8;font-size:13px}
.wrap{max-width:1400px;margin:auto;padding:28px 5%}

.online{
    color:#6ee7b7;
    font-size:13px;
}

.cards{
    display:grid;
    grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
    gap:15px;
    margin-bottom:22px;
}

.card,.panel{
    background:#121e32;
    border:1px solid #263852;
    border-radius:12px;
    padding:20px;
}

.metric{
    font-size:29px;
    font-weight:700;
    margin-top:12px;
}

.metric-label{
    color:#93a4bf;
    font-size:13px;
}

.grid{
    display:grid;
    grid-template-columns:1.35fr 1fr;
    gap:18px;
}

.panel{margin-bottom:18px}

table{
    width:100%;
    border-collapse:collapse;
    font-size:13px;
    min-width:570px;
}

th{
    color:#8fa1bd;
    font-weight:500;
    text-transform:uppercase;
    font-size:11px;
    letter-spacing:.5px;
}

td,th{
    text-align:left;
    padding:13px 9px;
    border-bottom:1px solid #263650;
}

.pill{
    display:inline-block;
    padding:5px 9px;
    border-radius:20px;
    background:#153d32;
    color:#70e3b4;
    font-size:11px;
    font-weight:700;
}

.bad{
    background:#48232e;
    color:#ff9baa;
}

.pending{
    background:#40351c;
    color:#f6d477;
}

.rejected{
    background:#48232e;
    color:#ff9baa;
}

button{
    background:#7897ff;
    color:#091329;
    border:0;
    border-radius:7px;
    padding:9px 13px;
    cursor:pointer;
    font-weight:650;
    font-size:12px;
    margin:3px;
}

button:hover{filter:brightness(1.12)}

.secondary{
    background:#263852;
    color:#dce6f7;
}

.approve{
    background:#176b4c;
    color:#c3ffe3;
}

.reject{
    background:#652b39;
    color:#ffd3db;
}

input,textarea{
    width:100%;
    padding:12px;
    background:#0b1426;
    border:1px solid #30445f;
    color:#fff;
    border-radius:7px;
    margin:10px 0;
    font:inherit;
}

textarea{resize:vertical}

pre{
    white-space:pre-wrap;
    word-break:break-word;
    background:#0b1426;
    color:#c7d5eb;
    padding:14px;
    border-radius:8px;
    font-size:12px;
    max-height:350px;
    overflow:auto;
    line-height:1.6;
}

.result{
    border:1px solid #293d59;
    border-radius:9px;
    padding:13px;
    margin-top:13px;
}

.actions{display:flex;flex-wrap:wrap;gap:5px}

.empty{
    color:#8e9db8;
    text-align:center;
    padding:20px;
}

footer{
    color:#72829d;
    font-size:12px;
    text-align:center;
    padding:25px;
}

@media(max-width:850px){
    .grid{grid-template-columns:1fr}
    header{align-items:flex-start;flex-direction:column}
}
</style>
</head>

<body>

<header>
    <div>
        <h1>DataOps Control Center</h1>
        <div class="muted">Agentic pipeline monitoring and data quality operations</div>
    </div>
    <div class="online">● SYSTEM ONLINE</div>
</header>

<main class="wrap">

    <div class="cards" id="metrics"></div>

    <section class="panel">
        <h2>Pipeline execution monitor</h2>
        <div class="muted">Recent pipeline executions and data quality status</div>
        <div style="overflow-x:auto;margin-top:15px">
            <table>
                <thead>
                    <tr>
                        <th>Pipeline</th>
                        <th>Status</th>
                        <th>Processed</th>
                        <th>Failed</th>
                        <th>Quality</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody id="runs"></tbody>
            </table>
        </div>
    </section>

    <div class="grid">

        <div>

            <section class="panel">
                <h2>AI Operations Assistant</h2>
                <div class="muted">
                    Ask questions about pipeline health, failures and data quality.
                </div>

                <input id="q"
                value="Investigate the Daily Orders ELT failure and recommend corrective actions">

                <button onclick="ask()">Run AI analysis</button>

                <div class="result">
                    <div class="muted">AGENT RESPONSE</div>
                    <pre id="answer">Waiting for your query...</pre>
                </div>
            </section>

            <section class="panel">
                <h2>Failure investigation</h2>
                <div class="muted">
                    Inspect individual failed records and generate remediation proposals.
                </div>

                <div class="actions" style="margin-top:12px">
                    <button onclick="inspect()">Inspect failed records</button>
                    <button class="secondary" onclick="propose()">Propose remediation</button>
                </div>

                <pre id="details">Select an investigation action.</pre>
            </section>

        </div>

        <div>

            <section class="panel">
                <h2>Human approval workflow</h2>
                <div class="muted">
                    Submit remediation proposals for human review.
                    No automatic source-data changes are performed.
                </div>

                <textarea id="d" rows="4">Review currency normalization and null-handling rules for failed order records.</textarea>

                <button onclick="submitApproval()">Submit approval request</button>
                <pre id="approvalMessage">No request submitted yet.</pre>
            </section>

            <section class="panel">
                <h2>Approval queue</h2>
                <div class="muted">Review and decide pending requests.</div>
                <div id="approvals" style="margin-top:14px"></div>
            </section>

        </div>

    </div>

</main>

<footer>
    DataOps Control Center · Agentic AI · FastAPI · SQLite · Groq
    <br>Human-in-the-loop operations · Read-only pipeline monitoring
</footer>

<script>

function esc(value){
    return String(value ?? '').replace(/[&<>"']/g,function(c){
        return {
            '&':'&amp;',
            '<':'&lt;',
            '>':'&gt;',
            '"':'&quot;',
            "'":'&#39;'
        }[c];
    });
}

async function get(url){
    const response = await fetch(url);
    if(!response.ok) throw new Error(await response.text());
    return response.json();
}

async function load(){

    try{
        const s = await get('/api/summary');
        const r = await get('/api/runs');

        const metrics = [
            ['Pipeline runs',s.total_runs],
            ['Successful runs',s.successful_runs],
            ['Failed runs',s.failed_runs],
            ['Rows processed',s.rows_processed],
            ['Rows failed',s.rows_failed]
        ];

        document.getElementById('metrics').innerHTML =
            metrics.map(x=>`
                <div class="card">
                    <div class="metric-label">${esc(x[0])}</div>
                    <div class="metric">${esc(x[1])}</div>
                </div>
            `).join('');

        document.getElementById('runs').innerHTML =
            r.map(x=>`
                <tr>
                    <td>${esc(x.pipeline_name)}</td>
                    <td>
                        <span class="pill ${x.status==='FAILED'?'bad':''}">
                            ${esc(x.status)}
                        </span>
                    </td>
                    <td>${esc(x.rows_processed)}</td>
                    <td>${esc(x.rows_failed)}</td>
                    <td>${esc(x.quality_score)}%</td>
                    <td>
                        <button onclick="showRun(${Number(x.id)})">
                            Inspect
                        </button>
                    </td>
                </tr>
            `).join('');

        await loadApprovals();

    }catch(e){
        document.getElementById('runs').innerHTML =
            '<tr><td colspan="6">Unable to load pipeline data.</td></tr>';
    }
}

async function showRun(id){
    try{
        const data = await get('/api/runs/'+id+'/explain');
        document.getElementById('details').textContent =
            JSON.stringify(data,null,2);
    }catch(e){
        document.getElementById('details').textContent = e.message;
    }
}

async function inspect(){
    try{
        const data = await get('/api/runs/2/failed-records');
        document.getElementById('details').textContent =
            JSON.stringify(data,null,2);
    }catch(e){
        document.getElementById('details').textContent = e.message;
    }
}

async function propose(){
    try{
        const response = await fetch('/api/runs/2/propose-remediation',{
            method:'POST'
        });
        const data = await response.json();
        document.getElementById('details').textContent =
            JSON.stringify(data,null,2);
    }catch(e){
        document.getElementById('details').textContent = e.message;
    }
}

async function ask(){

    const answer = document.getElementById('answer');
    const question = document.getElementById('q').value;

    answer.textContent = 'Agent is investigating...';

    try{
        const response = await fetch('/api/chat',{
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({question})
        });

        const data = await response.json();

        if(!response.ok) throw new Error(JSON.stringify(data));

        answer.textContent =
            data.answer + '\n\nTOOL EXECUTION RESULTS\n\n' +
            JSON.stringify(data.tool_results || [],null,2);

    }catch(e){
        answer.textContent = 'Agent request failed: '+e.message;
    }
}

async function submitApproval(){

    const message = document.getElementById('approvalMessage');

    try{
        const response = await fetch('/api/approvals',{
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({
                action:'Review proposed data-quality remediation',
                details:document.getElementById('d').value
            })
        });

        const data = await response.json();

        if(!response.ok) throw new Error(JSON.stringify(data));

        message.textContent = JSON.stringify(data,null,2);
        await loadApprovals();

    }catch(e){
        message.textContent = e.message;
    }
}

async function decide(id,status){

    if(!confirm('Confirm '+status.toLowerCase()+' for approval #'+id+'?')){
        return;
    }

    try{
        const response = await fetch('/api/approvals/'+id+'/decision',{
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body:JSON.stringify({status})
        });

        const data = await response.json();

        if(!response.ok) throw new Error(data.detail || 'Decision failed');

        await loadApprovals();

    }catch(e){
        alert(e.message);
    }
}

async function loadApprovals(){

    const container = document.getElementById('approvals');

    try{
        const data = await get('/api/approvals');

        if(!data.length){
            container.innerHTML='<div class="empty">No approval requests yet.</div>';
            return;
        }

        container.innerHTML = data.map(x=>{

            const status = String(x.status || '').toUpperCase();

            let badge = status==='APPROVED'?'pill':
                        status==='REJECTED'?'pill rejected':
                        'pill pending';

            return `
                <div class="result">
                    <div style="display:flex;justify-content:space-between;gap:8px">
                        <strong>Request #${esc(x.id)}</strong>
                        <span class="${badge}">${esc(status)}</span>
                    </div>

                    <p style="font-size:13px">${esc(x.action)}</p>
                    <div class="muted">${esc(x.details)}</div>

                    ${status==='PENDING'?`
                        <div class="actions" style="margin-top:10px">
                            <button class="approve"
                                onclick="decide(${Number(x.id)},'APPROVED')">
                                Approve
                            </button>
                            <button class="reject"
                                onclick="decide(${Number(x.id)},'REJECTED')">
                                Reject
                            </button>
                        </div>
                    `:''}
                </div>
            `;
        }).join('');

    }catch(e){
        container.textContent='Unable to load approval queue.';
    }
}

load();

</script>
</body>
</html>
'''
