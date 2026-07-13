-- Adds the complete golden-dataset snapshot and derived retrieval outcome to each result.
-- Safe to run more than once in the Supabase SQL editor.

alter table evaluation_results
  add column if not exists question_id text,
  add column if not exists golden_document_id text,
  add column if not exists document_title text,
  add column if not exists answerable boolean,
  add column if not exists context_expected boolean,
  add column if not exists question_type text,
  add column if not exists difficulty text,
  add column if not exists supporting_pages jsonb not null default '[]'::jsonb,
  add column if not exists supporting_section text,
  add column if not exists evidence_text text,
  add column if not exists expected_citation text,
  add column if not exists evaluation_notes text,
  add column if not exists retrieved_context_count integer not null default 0,
  add column if not exists zero_relevant_context boolean,
  add column if not exists context_status text;

create index if not exists evaluation_results_question_id_idx
  on evaluation_results(evaluation_run_id, question_id);

create index if not exists evaluation_results_context_status_idx
  on evaluation_results(evaluation_run_id, context_status);

comment on column evaluation_results.context_status is
  'One of missing_required, retrieved_required, expected_none, or retrieved_for_unanswerable.';
