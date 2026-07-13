import { useEffect, useMemo, useState } from 'react';
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  FormControl,
  IconButton,
  InputLabel,
  ListItemText,
  MenuItem,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import { Link, useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/common/PageHeader';
import { EvaluationMetricLabel } from '../components/evaluations/EvaluationMetricLabel';
import { evaluationMetricNames } from '../components/evaluations/evaluationMetrics';
import {
  useDeleteEvaluation,
  useEvaluations,
  useRagSystems,
  useRunEvaluation,
} from '../hooks/useEvaluations';
import { formatDate, formatMetric } from '../utils/formatters';
import {
  describeAnswerModel,
  embeddingModelDescriptions,
  ragVersionDescriptions,
} from '../components/evaluations/modelDescriptions';
export default function EvaluationsPage() {
  const [topK, setTopK] = useState(5);
  const [error, setError] = useState('');
  const [systemIds, setSystemIds] = useState<string[]>([]);
  const [embeddingModel, setEmbeddingModel] = useState('text-embedding-3-large');
  const [chatModels, setChatModels] = useState<string[]>([]);
  const [chunkSize, setChunkSize] = useState(900);
  const [chunkOverlap, setChunkOverlap] = useState(150);
  const list = useEvaluations();
  const systems = useRagSystems();
  const run = useRunEvaluation();
  const deleteEvaluation = useDeleteEvaluation();
  const navigate = useNavigate();
  useEffect(() => {
    if (!systemIds.length && systems.data?.systems.length) {
      setSystemIds(systems.data.systems.map((system) => system.id));
    }
    if (!chatModels.length && systems.data?.chat_models.length) {
      setChatModels(systems.data.chat_models);
    }
  }, [chatModels.length, systemIds.length, systems.data]);
  const name = useMemo(() => {
    const selectedVersions = Array.from(
      new Set(
        systemIds.map(
          (systemId) =>
            systems.data?.systems.find((system) => system.id === systemId)?.version.toUpperCase() ??
            systemId,
        ),
      ),
    );
    const versions = selectedVersions.length ? selectedVersions.join('+') : 'No RAG system';
    const models = chatModels.length ? chatModels.join('+') : 'No answer model';
    return `${versions} · ${embeddingModel} · ${models} · C${chunkSize}/O${chunkOverlap}/K${topK}`;
  }, [chatModels, chunkOverlap, chunkSize, embeddingModel, systemIds, systems.data]);
  const submit = () => {
    if (!systemIds.length || !chatModels.length || chunkOverlap >= chunkSize) {
      setError('Select systems and models, and keep chunk overlap below chunk size.');
      return;
    }
    run.mutate(
      {
        name,
        top_k: topK,
        rag_system_ids: systemIds,
        embedding_model: embeddingModel,
        chat_models: chatModels,
        chunk_size_tokens: chunkSize,
        chunk_overlap_tokens: chunkOverlap,
      },
      { onSuccess: (r) => navigate(`/evaluations/${r.id}`), onError: (e) => setError(e.message) },
    );
  };
  return (
    <>
      <PageHeader title="Evaluations" description="Run and review grounded-answer quality checks" />
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Stack spacing={2}>
            <TextField
              label="Evaluation name"
              value={name}
              helperText="Generated automatically from the selected systems, models, and retrieval settings."
              slotProps={{ input: { readOnly: true } }}
            />
            <FormControl fullWidth>
              <InputLabel id="rag-systems-label">RAG systems</InputLabel>
              <Select
                labelId="rag-systems-label"
                multiple
                label="RAG systems"
                value={systemIds}
                onChange={(event) => setSystemIds(event.target.value as string[])}
                renderValue={(selected) => `${selected.length} system(s) selected`}
              >
                {systems.data?.systems.map((system) => (
                  <MenuItem key={system.id} value={system.id}>
                    <Checkbox checked={systemIds.includes(system.id)} />
                    <ListItemText
                      primary={system.label}
                      secondary={`${system.embedding_dimension} dimensions · ${system.retrieval_strategy}${system.rerank ? ' + reranking' : ''}`}
                    />
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Typography variant="caption" color="text.secondary" sx={{ mt: '-10px !important' }}>
              {embeddingModelDescriptions[embeddingModel] ??
                'Creates vectors used to match questions with document chunks.'}
            </Typography>
            <FormControl fullWidth>
              <InputLabel id="embedding-model-label">Embedding model</InputLabel>
              <Select
                labelId="embedding-model-label"
                label="Embedding model"
                value={embeddingModel}
                onChange={(event) => setEmbeddingModel(event.target.value)}
              >
                {systems.data?.embedding_models.map((model) => (
                  <MenuItem key={model} value={model}>
                    {model}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Typography variant="caption" color="text.secondary" sx={{ mt: '-10px !important' }}>
              {chatModels.length
                ? chatModels.map(describeAnswerModel).join(' ')
                : 'Select at least one model that will answer from the retrieved passages.'}
            </Typography>
            <FormControl fullWidth>
              <InputLabel id="chat-models-label">Answer models</InputLabel>
              <Select
                labelId="chat-models-label"
                multiple
                label="Answer models"
                value={chatModels}
                onChange={(event) => setChatModels(event.target.value as string[])}
                renderValue={(selected) => selected.join(', ')}
              >
                {systems.data?.chat_models.map((model) => (
                  <MenuItem key={model} value={model}>
                    <Checkbox checked={chatModels.includes(model)} />
                    <ListItemText primary={model} />
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField
                fullWidth
                type="number"
                label="Chunk size (tokens)"
                value={chunkSize}
                inputProps={{ min: 100, max: 4000 }}
                onChange={(event) => setChunkSize(Number(event.target.value))}
              />
              <TextField
                fullWidth
                type="number"
                label="Chunk overlap (tokens)"
                value={chunkOverlap}
                inputProps={{ min: 0, max: 2000 }}
                onChange={(event) => setChunkOverlap(Number(event.target.value))}
              />
            </Stack>
            <Alert severity="info">
              Every run evaluates all 60 golden-dataset questions against every selected RAG system.
              No manual question upload is required. This run will create{' '}
              {systemIds.length * chatModels.length} system/model comparisons.
            </Alert>
            <Accordion variant="outlined" disableGutters>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box>
                  <Typography variant="subtitle2">How V1, V2, and V3 differ</Typography>
                  <Typography variant="caption" color="text.secondary">
                    The answer prompt is held constant; each version changes the retrieval path.
                  </Typography>
                </Box>
              </AccordionSummary>
              <AccordionDetails>
                <Stack spacing={1.5}>
                  {Object.values(ragVersionDescriptions).map((description) => (
                    <Box key={description.title}>
                      <Typography variant="subtitle2">{description.title}</Typography>
                      <Typography variant="body2" color="text.secondary">
                        {description.summary}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {description.flow}
                      </Typography>
                    </Box>
                  ))}
                </Stack>
              </AccordionDetails>
            </Accordion>
            <TextField
              type="number"
              label="Top K"
              value={topK}
              onChange={(e) => setTopK(Math.min(20, Math.max(1, Number(e.target.value))))}
            />
            {error && <Alert severity="error">{error}</Alert>}
            <Button variant="contained" disabled={run.isPending} onClick={submit}>
              Run evaluation
            </Button>
          </Stack>
        </CardContent>
      </Card>
      <Card>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Samples</TableCell>
              <TableCell>Created</TableCell>
              {evaluationMetricNames.map((metric) => (
                <TableCell key={metric}>
                  <EvaluationMetricLabel metric={metric} />
                </TableCell>
              ))}
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {list.data?.map((e) => (
              <TableRow
                key={e.id}
                hover
                component={Link}
                to={`/evaluations/${e.id}`}
                sx={{ textDecoration: 'none' }}
              >
                <TableCell>{e.name}</TableCell>
                <TableCell>{e.status}</TableCell>
                <TableCell>{e.sample_count}</TableCell>
                <TableCell>{formatDate(e.created_at)}</TableCell>
                {evaluationMetricNames.map((metric) => {
                  const firstSystem = Object.values(e.aggregate_metrics?.systems ?? {})[0];
                  return <TableCell key={metric}>{formatMetric(firstSystem?.[metric])}</TableCell>;
                })}
                <TableCell align="right">
                  <IconButton
                    aria-label={`${['pending', 'running'].includes(e.status) ? 'Stop and delete' : 'Delete'} ${e.name}`}
                    title={
                      ['pending', 'running'].includes(e.status)
                        ? 'Stop the running evaluation and delete it'
                        : 'Delete evaluation'
                    }
                    color="error"
                    disabled={deleteEvaluation.isPending && deleteEvaluation.variables === e.id}
                    onClick={(event) => {
                      event.preventDefault();
                      event.stopPropagation();
                      const running = ['pending', 'running'].includes(e.status);
                      if (
                        window.confirm(
                          running
                            ? `Stop evaluation “${e.name}” now and delete all of its results? In-flight provider requests may take a few seconds to return.`
                            : `Delete evaluation “${e.name}” and all of its results?`,
                        )
                      ) {
                        deleteEvaluation.mutate(e.id, {
                          onError: (deleteError) => setError(deleteError.message),
                        });
                      }
                    }}
                  >
                    <DeleteIcon />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        {!list.data?.length && <Typography sx={{ p: 3 }}>No evaluations yet.</Typography>}
      </Card>
    </>
  );
}
