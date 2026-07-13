import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Grid,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import DownloadIcon from '@mui/icons-material/Download';
import { useParams } from 'react-router-dom';
import { PageHeader } from '../components/common/PageHeader';
import { LoadingState } from '../components/common/LoadingState';
import { AppErrorAlert } from '../components/common/AppErrorAlert';
import { EvaluationMetricLabel } from '../components/evaluations/EvaluationMetricLabel';
import { evaluationMetricNames } from '../components/evaluations/evaluationMetrics';
import { useEvaluation, useRagSystems } from '../hooks/useEvaluations';
import { formatDate, formatMetric } from '../utils/formatters';
import type { EvaluationResult, RagSystemConfig } from '../api/types';
import {
  describeAnswerModel,
  describeRagSystem,
  embeddingModelDescriptions,
} from '../components/evaluations/modelDescriptions';

function parseSystemKey(key: string) {
  const [systemId, second, third] = key.split('::');
  return {
    systemId,
    embeddingModel: third ? second : undefined,
    answerModel: third ?? second,
  };
}

function expectsRetrievedContext(result: EvaluationResult) {
  if (result.context_expected != null) return result.context_expected;
  if (result.answerable != null) return result.answerable;
  if (!result.reference_answer) return true;
  const reference = result.reference_answer.toLowerCase();
  if (reference.trim() === 'not found') return false;
  return ![
    'document does not',
    'source does not',
    'document lacks',
    'source lacks',
    'not provided in the document',
    'not found in the document',
  ].some((phrase) => reference.includes(phrase));
}

function hasZeroRelevantContext(result: EvaluationResult) {
  if (result.zero_relevant_context != null) return result.zero_relevant_context;
  return !result.retrieved_contexts.length || result.scores.context_precision === 0;
}

function averageScore(result: EvaluationResult) {
  const values = evaluationMetricNames
    .map((metric) => result.scores[metric])
    .filter((value): value is number => value != null && Number.isFinite(value));
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
}

function versionNumber(system?: RagSystemConfig) {
  return Number(system?.version.replace(/\D/g, '')) || 0;
}

function buildQuestionComparisons(
  results: EvaluationResult[],
  configuredSystems: RagSystemConfig[] = [],
) {
  const previousByModel = new Map<string, number>();
  return [...results]
    .sort((left, right) => {
      const leftKey = parseSystemKey(left.rag_system_id ?? 'v1');
      const rightKey = parseSystemKey(right.rag_system_id ?? 'v1');
      const leftSystem = configuredSystems.find((item) => item.id === leftKey.systemId);
      const rightSystem = configuredSystems.find((item) => item.id === rightKey.systemId);
      return (
        (leftKey.answerModel ?? '').localeCompare(rightKey.answerModel ?? '') ||
        versionNumber(leftSystem) - versionNumber(rightSystem)
      );
    })
    .map((result) => {
      const parsed = parseSystemKey(result.rag_system_id ?? 'v1');
      const system = configuredSystems.find((item) => item.id === parsed.systemId);
      const trackKey = `${parsed.embeddingModel ?? system?.embedding_model ?? ''}::${parsed.answerModel ?? ''}`;
      const score = averageScore(result);
      const previous = previousByModel.get(trackKey);
      if (score != null) previousByModel.set(trackKey, score);
      return {
        result,
        parsed,
        system,
        score,
        delta: score != null && previous != null ? score - previous : null,
      };
    });
}

export default function EvaluationDetailsPage() {
  const { id = '' } = useParams();
  const query = useEvaluation(id);
  const systems = useRagSystems();
  if (query.isLoading) return <LoadingState />;
  if (query.error) return <AppErrorAlert error={query.error} onRetry={() => query.refetch()} />;
  const run = query.data!;
  const results = run.results ?? run.evaluation_results ?? [];
  const systemMetrics = run.aggregate_metrics?.systems ?? {};
  const resultsByQuestion = results.reduce((groups, result) => {
    const group = groups.get(result.question) ?? [];
    group.push(result);
    groups.set(result.question, group);
    return groups;
  }, new Map<string, typeof results>());
  const progress = run.total_work_items
    ? Math.round(((run.processed_count ?? 0) / run.total_work_items) * 100)
    : 0;
  const downloadReport = () => {
    const blob = new Blob([JSON.stringify(run, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `${run.name.replace(/[^a-z0-9]+/gi, '-').toLowerCase()}-report.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  };
  return (
    <>
      <PageHeader
        title={run.name}
        description={`Status: ${run.status} · Created ${formatDate(run.created_at)} · Completed ${formatDate(run.completed_at)}`}
        action={
          <Button startIcon={<DownloadIcon />} onClick={downloadReport}>
            Download report
          </Button>
        }
      />
      {run.status === 'failed' && (
        <Alert severity="error">{run.error_message || 'Evaluation failed.'}</Alert>
      )}
      {['pending', 'running'].includes(run.status) && (
        <Card sx={{ my: 2 }}>
          <CardContent>
            <Typography>Background evaluation progress: {progress}%</Typography>
            <LinearProgress variant="determinate" value={progress} sx={{ mt: 1 }} />
          </CardContent>
        </Card>
      )}
      <Grid container spacing={2} sx={{ my: 2 }}>
        {evaluationMetricNames.map((metric) => {
          const values = Object.values(systemMetrics)
            .map((metrics) => metrics[metric])
            .filter((value): value is number => value != null);
          const best = values.length ? Math.max(...values) : null;
          return (
            <Grid size={{ xs: 12, sm: 6, lg: 3 }} key={metric}>
              <Card>
                <CardContent>
                  <Typography color="text.secondary" component="div">
                    <EvaluationMetricLabel metric={metric} />
                  </Typography>
                  <Typography variant="h4">{formatMetric(best)}</Typography>
                </CardContent>
              </Card>
            </Grid>
          );
        })}
      </Grid>
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            System comparison
          </Typography>
          <Stack spacing={2}>
            {Object.entries(systemMetrics).map(([systemId, metrics]) => {
              const {
                systemId: baseSystemId,
                embeddingModel,
                answerModel,
              } = parseSystemKey(systemId);
              const system = systems.data?.systems.find((item) => item.id === baseSystemId);
              const description = describeRagSystem(system);
              return (
                <Box key={systemId}>
                  <Typography fontWeight={600}>
                    {system?.label ?? baseSystemId} · {embeddingModel ?? 'legacy embedding'} ·{' '}
                    {answerModel ?? 'default model'}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {description.summary}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {description.flow}
                  </Typography>
                  {evaluationMetricNames.map((metric) => {
                    const value = metrics[metric];
                    return (
                      <Box
                        key={metric}
                        sx={{
                          display: 'grid',
                          gridTemplateColumns: '150px 1fr 48px',
                          gap: 1,
                          alignItems: 'center',
                          mt: 0.5,
                        }}
                      >
                        <EvaluationMetricLabel metric={metric} />
                        <LinearProgress variant="determinate" value={(value ?? 0) * 100} />
                        <Typography variant="caption">{formatMetric(value)}</Typography>
                      </Box>
                    );
                  })}
                </Box>
              );
            })}
            {!Object.keys(systemMetrics).length && (
              <Typography color="text.secondary">
                Comparison metrics will appear when the worker finishes.
              </Typography>
            )}
          </Stack>
        </CardContent>
      </Card>
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Golden question results by system
          </Typography>
          <Alert severity="info" sx={{ mb: 2 }}>
            Red marks an answerable question where a system retrieved zero relevant context.
            Intentional impossible questions are labeled “No context expected.” Green comparison
            rows improved on the preceding RAG version for the same embedding and answer model.
          </Alert>
          <Stack spacing={1}>
            {Array.from(resultsByQuestion.entries()).map(([question, questionResults], index) => {
              const comparisons = buildQuestionComparisons(questionResults, systems.data?.systems);
              const contextExpected = expectsRetrievedContext(questionResults[0]);
              const zeroContextCount = questionResults.filter(hasZeroRelevantContext).length;
              const unexpectedContextCount = contextExpected
                ? 0
                : questionResults.length - zeroContextCount;
              const missingRequiredContext = contextExpected && zeroContextCount > 0;
              const improvedCount = comparisons.filter(
                (comparison) => comparison.delta != null && comparison.delta > 0.005,
              ).length;
              return (
                <Accordion
                  key={question}
                  disableGutters
                  sx={{
                    borderLeft: 4,
                    borderLeftColor: missingRequiredContext
                      ? 'error.main'
                      : contextExpected
                        ? 'divider'
                        : 'info.main',
                    bgcolor: missingRequiredContext
                      ? 'rgba(211, 47, 47, 0.06)'
                      : 'background.paper',
                  }}
                >
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Box sx={{ width: '100%' }}>
                      <Typography fontWeight={600}>
                        Question {index + 1} of {run.sample_count}
                      </Typography>
                      <Typography variant="body2">{question}</Typography>
                      <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mt: 1 }}>
                        {questionResults[0]?.question_id && (
                          <Chip
                            size="small"
                            variant="outlined"
                            label={questionResults[0].question_id}
                          />
                        )}
                        {questionResults[0]?.question_type && (
                          <Chip
                            size="small"
                            variant="outlined"
                            label={questionResults[0].question_type.replaceAll('_', ' ')}
                          />
                        )}
                        {questionResults[0]?.difficulty && (
                          <Chip
                            size="small"
                            variant="outlined"
                            label={`${questionResults[0].difficulty} difficulty`}
                          />
                        )}
                        <Chip
                          size="small"
                          variant="outlined"
                          color={contextExpected ? 'default' : 'info'}
                          label={contextExpected ? 'Context required' : 'No context expected'}
                        />
                        {missingRequiredContext && (
                          <Chip
                            size="small"
                            color="error"
                            label={`Zero relevant context: ${zeroContextCount}/${questionResults.length}`}
                          />
                        )}
                        {!contextExpected && zeroContextCount > 0 && (
                          <Chip size="small" color="success" label="Correct retrieval abstention" />
                        )}
                        {unexpectedContextCount > 0 && (
                          <Chip
                            size="small"
                            color="warning"
                            label={`Unexpected context: ${unexpectedContextCount}/${questionResults.length}`}
                          />
                        )}
                        {improvedCount > 0 && (
                          <Chip
                            size="small"
                            color="success"
                            variant="outlined"
                            label={`${improvedCount} version improvement${improvedCount === 1 ? '' : 's'}`}
                          />
                        )}
                      </Stack>
                    </Box>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Stack spacing={2}>
                      <TableContainer sx={{ border: 1, borderColor: 'divider', borderRadius: 1 }}>
                        <Table size="small" aria-label={`Version comparison for ${question}`}>
                          <TableHead>
                            <TableRow>
                              <TableCell>Version</TableCell>
                              <TableCell>Context</TableCell>
                              {evaluationMetricNames.map((metric) => (
                                <TableCell key={metric} align="right">
                                  <EvaluationMetricLabel metric={metric} />
                                </TableCell>
                              ))}
                              <TableCell align="right">Overall</TableCell>
                              <TableCell align="right">vs prior version</TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {comparisons.map((comparison, comparisonIndex) => {
                              const zeroContext = hasZeroRelevantContext(comparison.result);
                              const contextFailure = contextExpected && zeroContext;
                              const improved = comparison.delta != null && comparison.delta > 0.005;
                              return (
                                <TableRow
                                  key={comparison.result.id ?? comparisonIndex}
                                  sx={{
                                    bgcolor: contextFailure
                                      ? 'rgba(211, 47, 47, 0.08)'
                                      : improved
                                        ? 'rgba(46, 125, 50, 0.08)'
                                        : undefined,
                                  }}
                                >
                                  <TableCell>
                                    <Typography variant="body2" fontWeight={700}>
                                      {comparison.system?.version.toUpperCase() ??
                                        comparison.parsed.systemId}
                                    </Typography>
                                    <Typography variant="caption" color="text.secondary">
                                      {comparison.parsed.answerModel ?? 'default model'}
                                    </Typography>
                                  </TableCell>
                                  <TableCell>
                                    <Chip
                                      size="small"
                                      color={
                                        contextFailure
                                          ? 'error'
                                          : zeroContext
                                            ? 'success'
                                            : contextExpected
                                              ? 'default'
                                              : 'warning'
                                      }
                                      variant={zeroContext ? 'filled' : 'outlined'}
                                      label={
                                        zeroContext
                                          ? contextExpected
                                            ? '0 relevant'
                                            : '0 expected'
                                          : contextExpected
                                            ? 'Retrieved'
                                            : 'Unexpected'
                                      }
                                    />
                                  </TableCell>
                                  {evaluationMetricNames.map((metric) => (
                                    <TableCell key={metric} align="right">
                                      {formatMetric(comparison.result.scores[metric])}
                                    </TableCell>
                                  ))}
                                  <TableCell align="right">
                                    {formatMetric(comparison.score)}
                                  </TableCell>
                                  <TableCell align="right">
                                    {comparison.delta == null
                                      ? 'Baseline'
                                      : `${comparison.delta > 0 ? '+' : ''}${formatMetric(comparison.delta)}`}
                                    {improved ? ' improved' : ''}
                                  </TableCell>
                                </TableRow>
                              );
                            })}
                          </TableBody>
                        </Table>
                      </TableContainer>
                      {comparisons.map((comparison, resultIndex) => {
                        const { result, parsed, system, delta } = comparison;
                        const embeddingModel = parsed.embeddingModel;
                        const answerModel = parsed.answerModel;
                        const zeroContext = hasZeroRelevantContext(result);
                        const contextFailure = contextExpected && zeroContext;
                        const improved = delta != null && delta > 0.005;
                        const description = describeRagSystem(system);
                        return (
                          <Card
                            variant="outlined"
                            key={result.id ?? resultIndex}
                            sx={{
                              borderColor: contextFailure
                                ? 'error.main'
                                : improved
                                  ? 'success.main'
                                  : 'divider',
                            }}
                          >
                            <CardContent>
                              <Typography variant="subtitle1" fontWeight={700}>
                                {system?.label ?? parsed.systemId} ·{' '}
                                {embeddingModel ?? 'legacy embedding'} ·{' '}
                                {answerModel ?? 'default model'}
                              </Typography>
                              {system && (
                                <Typography variant="caption" color="text.secondary">
                                  {embeddingModel ?? system.embedding_model} ·{' '}
                                  {system.embedding_dimension} dimensions · {result.latency_ms ?? 0}{' '}
                                  ms
                                </Typography>
                              )}
                              <Box
                                sx={{ mt: 1, p: 1.25, bgcolor: 'action.hover', borderRadius: 1 }}
                              >
                                <Typography variant="body2" fontWeight={600}>
                                  {description.title}
                                </Typography>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                  display="block"
                                >
                                  {description.summary} {description.flow}
                                </Typography>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                  display="block"
                                >
                                  {embeddingModelDescriptions[
                                    embeddingModel ?? system?.embedding_model ?? ''
                                  ] ?? 'The embedding model performs semantic matching.'}
                                </Typography>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                  display="block"
                                >
                                  {describeAnswerModel(answerModel ?? 'The answer model')}
                                </Typography>
                              </Box>
                              {contextFailure && (
                                <Alert severity="error" sx={{ mt: 1.5 }}>
                                  This question is answerable from the source, but this version
                                  found zero relevant context.
                                </Alert>
                              )}
                              {!contextExpected && zeroContext && (
                                <Alert severity="success" sx={{ mt: 1.5 }}>
                                  No supporting context should exist for this intentional impossible
                                  question. Retrieving none is the expected behavior.
                                </Alert>
                              )}
                              {!contextExpected && !zeroContext && (
                                <Alert severity="warning" sx={{ mt: 1.5 }}>
                                  This is an intentional impossible question, but this version
                                  retrieved context. Review whether those passages could encourage
                                  an unsupported answer.
                                </Alert>
                              )}
                              {improved && (
                                <Alert severity="success" sx={{ mt: 1.5 }}>
                                  Improved by {formatMetric(delta)} over the preceding RAG version
                                  for this same model configuration.
                                </Alert>
                              )}
                              <Typography variant="subtitle2" sx={{ mt: 2 }}>
                                Generated answer
                              </Typography>
                              <Typography variant="body2">{result.generated_answer}</Typography>
                              <Typography variant="subtitle2" sx={{ mt: 2 }}>
                                Golden reference answer
                              </Typography>
                              <Typography variant="body2">
                                {result.reference_answer || 'Not provided'}
                              </Typography>
                              {(result.document_title ||
                                result.supporting_pages?.length ||
                                result.supporting_section ||
                                result.evidence_text ||
                                result.expected_citation ||
                                result.evaluation_notes) && (
                                <Box
                                  sx={{ mt: 2, p: 1.5, bgcolor: 'action.hover', borderRadius: 1 }}
                                >
                                  <Typography variant="subtitle2">
                                    Golden dataset guidance
                                  </Typography>
                                  {result.document_title && (
                                    <Typography variant="body2">
                                      Source: {result.document_title}
                                      {result.golden_document_id
                                        ? ` (${result.golden_document_id})`
                                        : ''}
                                    </Typography>
                                  )}
                                  {result.supporting_pages?.length ? (
                                    <Typography variant="body2">
                                      Supporting pages: {result.supporting_pages.join(', ')}
                                    </Typography>
                                  ) : null}
                                  {result.supporting_section && (
                                    <Typography variant="body2">
                                      Section: {result.supporting_section}
                                    </Typography>
                                  )}
                                  {result.evidence_text && (
                                    <Typography variant="body2">
                                      Expected evidence: {result.evidence_text}
                                    </Typography>
                                  )}
                                  {result.expected_citation && (
                                    <Typography variant="body2">
                                      Expected citation: {result.expected_citation}
                                    </Typography>
                                  )}
                                  {result.evaluation_notes && (
                                    <Typography variant="body2">
                                      Scoring note: {result.evaluation_notes}
                                    </Typography>
                                  )}
                                </Box>
                              )}
                              <Stack
                                direction="row"
                                spacing={2}
                                useFlexGap
                                flexWrap="wrap"
                                sx={{ mt: 2 }}
                              >
                                {Object.entries(result.scores).map(([key, value]) => (
                                  <Typography variant="caption" key={key}>
                                    {key}: {formatMetric(value)}
                                  </Typography>
                                ))}
                              </Stack>
                              <Typography variant="subtitle2" sx={{ mt: 2 }}>
                                Retrieved contexts
                              </Typography>
                              <Stack spacing={1}>
                                {result.retrieved_contexts.map((rawContext, contextIndex) => {
                                  const context =
                                    typeof rawContext === 'string'
                                      ? {
                                          text: rawContext,
                                          rank: contextIndex + 1,
                                          filename: '',
                                          page_number: null,
                                          similarity_score: 0,
                                          used_for_answer: false,
                                        }
                                      : rawContext;
                                  return (
                                    <Box
                                      key={contextIndex}
                                      sx={{
                                        p: 1.5,
                                        border: 1,
                                        borderColor: context.used_for_answer
                                          ? 'success.main'
                                          : 'divider',
                                        bgcolor: context.used_for_answer
                                          ? 'success.light'
                                          : 'background.default',
                                        borderRadius: 1,
                                      }}
                                    >
                                      <Stack
                                        direction="row"
                                        spacing={1}
                                        alignItems="center"
                                        sx={{ mb: 0.5 }}
                                      >
                                        <Typography variant="caption" fontWeight={700}>
                                          Passage [{context.rank}]
                                          {context.filename ? ` · ${context.filename}` : ''}
                                          {context.page_number
                                            ? ` · page ${context.page_number}`
                                            : ''}
                                        </Typography>
                                        {context.used_for_answer && (
                                          <Chip
                                            size="small"
                                            color="success"
                                            label="Cited in answer"
                                          />
                                        )}
                                      </Stack>
                                      <Typography variant="body2">{context.text}</Typography>
                                    </Box>
                                  );
                                })}
                                {!result.retrieved_contexts.length && (
                                  <Typography variant="body2" color="text.secondary">
                                    No context was retrieved.
                                  </Typography>
                                )}
                              </Stack>
                            </CardContent>
                          </Card>
                        );
                      })}
                    </Stack>
                  </AccordionDetails>
                </Accordion>
              );
            })}
          </Stack>
          {!results.length && (
            <Typography sx={{ py: 3 }}>Question results will appear as the worker runs.</Typography>
          )}
        </CardContent>
      </Card>
    </>
  );
}
