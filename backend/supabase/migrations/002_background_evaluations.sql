alter table evaluation_runs
  add column if not exists processed_count integer not null default 0,
  add column if not exists total_work_items integer not null default 0;

alter table evaluation_results
  add column if not exists rag_system_id text,
  add column if not exists latency_ms integer;

create index if not exists evaluation_runs_pending_idx
  on evaluation_runs(status, created_at)
  where status = 'pending';

create index if not exists evaluation_results_system_idx
  on evaluation_results(evaluation_run_id, rag_system_id);
