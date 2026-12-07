import sqlite3
from pathlib import Path
DB_PATH = Path('data/ops.db')
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS pipeline_runs(id INTEGER PRIMARY KEY, pipeline_name TEXT, status TEXT, started_at TEXT, duration_seconds INTEGER, rows_processed INTEGER, rows_failed INTEGER, quality_score REAL, error_message TEXT);
        CREATE TABLE IF NOT EXISTS failed_records(id INTEGER PRIMARY KEY, run_id INTEGER, source_table TEXT, record_key TEXT, field_name TEXT, bad_value TEXT, reason TEXT);
        CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, action TEXT, details TEXT, status TEXT DEFAULT 'PENDING', created_at TEXT DEFAULT CURRENT_TIMESTAMP);''')
        if c.execute('SELECT COUNT(*) FROM pipeline_runs').fetchone()[0]==0:
            c.executemany('INSERT INTO pipeline_runs VALUES(?,?,?,?,?,?,?,?,?)',[
            (1,'SAP → Salesforce Customer 360','SUCCESS','2026-12-07 20:10:00',42,1200,3,99.75,None),
            (2,'Daily Orders ELT','FAILED','2026-12-07 20:30:00',18,840,27,96.79,'Type mismatch: amount is VARCHAR but numeric value expected'),
            (3,'Salesforce Opportunity Sync','SUCCESS','2026-12-07 21:00:00',31,560,0,100,None)])
            c.executemany('INSERT INTO failed_records(run_id,source_table,record_key,field_name,bad_value,reason) VALUES(?,?,?,?,?,?)',[
            (2,'sap_orders','SO-1042','amount',"'1,250.00'",'Formatted currency text cannot be cast directly to DECIMAL'),
            (2,'sap_orders','SO-1049','amount',"'N/A'",'Non-numeric amount value'),
            (2,'sap_orders','SO-1051','customer_id','NULL','Required customer_id is missing')])
def rows(q,p=()):
    with connect() as c: return [dict(x) for x in c.execute(q,p).fetchall()]
def execute(q,p=()):
    with connect() as c: cur=c.execute(q,p); c.commit(); return cur.lastrowid
