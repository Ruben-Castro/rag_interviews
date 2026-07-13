-- One-time cleanup for evaluation rows left active by an older worker deployment.
-- Do not drop evaluation_runs: it is both the queue and the evaluation-history table.

update public.evaluation_runs
set
  status = 'cancelled',
  completed_at = coalesce(completed_at, now()),
  error_message = null
where status in ('pending', 'running');

comment on table public.evaluation_runs is
  'Evaluation queue and history. Active states are pending/running; cancelled is terminal.';
