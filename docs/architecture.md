# Architecture

```text
Pipeline execution results / quality reports
                 |
                 v
          SQLite demo store
                 |
       +---------+----------+
       |                    |
       v                    v
 FastAPI REST API      Agent tool layer
       |              - pipeline status
       |              - health summary
       |              - failed records
       |              - failure explanation
       |              - remediation proposal
       +---------+----------+
                 |
                 v
          Dashboard / Chat UI
                 |
                 v
       Human approval queue
       (proposal only; no mutation)
```

The demo uses synthetic run and failed-record data. A production version can replace the seeded data source with metadata from Airflow, Prefect, Dagster, or a warehouse query role.
