-- Normalize intentionally unanswerable golden references and invalidate aggregate
-- metrics from historical runs that mixed those rows into answer-quality scores.

update public.evaluation_results
set
  reference_answer = 'NOT FOUND',
  scores = jsonb_build_object(
    'faithfulness', null,
    'response_relevancy', null,
    'context_precision', null,
    'context_recall', null,
    'abstention_accuracy', case
      when upper(regexp_replace(trim(generated_answer), '[[:space:]]+', ' ', 'g')) = 'NOT FOUND'
        then 1.0
      else 0.0
    end
  )
where answerable is false;

update public.evaluation_runs as run
set configuration = jsonb_set(
  run.configuration,
  '{samples}',
  coalesce(
    (
      select jsonb_agg(
        case
          when (sample.value ->> 'answerable')::boolean is false
            then jsonb_set(
              sample.value,
              '{reference_answer}',
              to_jsonb('NOT FOUND'::text),
              true
            )
          else sample.value
        end
        order by sample.ordinality
      )
      from jsonb_array_elements(run.configuration -> 'samples')
        with ordinality as sample(value, ordinality)
    ),
    '[]'::jsonb
  ),
  true
)
where jsonb_typeof(run.configuration -> 'samples') = 'array';

-- Stored averages cannot be reconstructed faithfully from historical output.
-- Rerun affected evaluations to calculate corrected aggregate metrics.
update public.evaluation_runs as run
set aggregate_metrics = null
where exists (
  select 1
  from public.evaluation_results as result
  where result.evaluation_run_id = run.id
    and result.answerable is false
);
