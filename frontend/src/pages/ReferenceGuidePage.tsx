import {
  Alert,
  Box,
  Card,
  CardContent,
  Chip,
  Divider,
  Grid,
  Stack,
  Typography,
} from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import CompareArrowsIcon from '@mui/icons-material/CompareArrows';
import AutoFixHighIcon from '@mui/icons-material/AutoFixHigh';
import { PageHeader } from '../components/common/PageHeader';
import { evaluationMetricInfo } from '../components/evaluations/evaluationMetrics';
import {
  embeddingModelDescriptions,
  ragVersionDescriptions,
} from '../components/evaluations/modelDescriptions';

const versions = [
  {
    id: 'v1',
    icon: <SearchIcon color="primary" />,
    question: 'Can meaning alone find the right passage?',
    how: [
      'The question becomes a 1,536-dimensional embedding.',
      'Pinecone compares it with the stored chunk embeddings.',
      'The closest top-K chunks are sent to the answer model.',
    ],
    strengths:
      'V1 is simple, fast, and a useful baseline. It handles paraphrases well because the question and passage do not need to share the same words.',
    tradeoff:
      'Dense similarity can miss exact identifiers, serial numbers, acronyms, and rare terms. Those details may look unimportant in semantic space even when they are the key to the question.',
    decision:
      'We keep V1 because every later improvement needs an honest baseline. If V2 or V3 cannot beat it consistently, the extra complexity is not earning its place.',
  },
  {
    id: 'v2',
    icon: <CompareArrowsIcon color="primary" />,
    question: 'What if meaning and exact wording both matter?',
    how: [
      'Dense search finds passages with similar meaning.',
      'BM25 keyword search rewards exact terms and uncommon words.',
      'The two ranked lists are fused before the top-K chunks are selected.',
    ],
    strengths:
      'V2 is more dependable for technical documents. A question may contain a component code or measurement that BM25 catches while dense search supplies the surrounding concept.',
    tradeoff:
      'Hybrid search creates two signals that need to be balanced. It can also return more plausible candidates, which means ranking order becomes more important.',
    decision:
      'We add BM25 instead of replacing semantic search. The two methods fail in different ways, so combining them gives better coverage than asking either one to do everything.',
  },
  {
    id: 'v3',
    icon: <AutoFixHighIcon color="primary" />,
    question: 'Can we put the best evidence first?',
    how: [
      'Hybrid retrieval gathers a broader candidate set.',
      'Score fusion creates an initial combined ranking.',
      'A relevance reranker reviews the candidates and promotes the strongest evidence.',
    ],
    strengths:
      'V3 is designed for precision. The answer model sees fewer distracting passages and the most useful evidence should appear earlier in the context window.',
    tradeoff:
      'Reranking adds latency and another model call. It cannot recover evidence that dense and BM25 retrieval both failed to find.',
    decision:
      'Reranking belongs after broad retrieval. Retrieval is the recall step—find likely evidence—while reranking is the precision step—decide what deserves the limited context space.',
  },
] as const;

const metricNotes: Record<string, { good: string; watch: string }> = {
  faithfulness: {
    good: 'A high score means the answer stays supported by the retrieved text.',
    watch: 'A low score usually points to hallucination or an answer that stretches beyond its evidence.',
  },
  response_relevancy: {
    good: 'A high score means the response actually answers what was asked.',
    watch: 'A faithful answer can still score poorly here if it is vague, incomplete, or focused on the wrong detail.',
  },
  context_precision: {
    good: 'A high score means useful chunks are present and ranked near the top.',
    watch: 'A low score suggests noisy retrieval. The answer model is being asked to sort through distractions.',
  },
  context_recall: {
    good: 'A high score means retrieval found the evidence needed by the golden answer.',
    watch: 'A low score is a retrieval failure. A stronger answer model cannot quote evidence it never received.',
  },
  abstention_accuracy: {
    good: 'A perfect result means impossible questions received the exact response “NOT FOUND.”',
    watch: 'This catches a common RAG failure: producing a polished answer even though the source never contained one.',
  },
};

const architectureLayers = [
  {
    title: 'React frontend',
    detail:
      'The browser UI is built with React and Material UI. Axios sends API requests, while TanStack Query handles loading, caching, refreshes, and mutations. The frontend never needs provider or database service-role keys.',
  },
  {
    title: 'FastAPI backend',
    detail:
      'FastAPI validates requests and coordinates ingestion, retrieval, answering, and evaluation. Keeping this logic behind the API gives the browser one safe entry point and keeps provider credentials on the server.',
  },
  {
    title: 'Supabase',
    detail:
      'Supabase Storage keeps the original PDFs. Postgres keeps document records, raw chunk text, page metadata, query history, evaluation runs, and per-question results. It is the durable source of truth, not just a cache.',
  },
  {
    title: 'Embedding provider',
    detail:
      'At ingestion time, each chunk is converted into a numeric vector. At question time, the same selected embedding model converts the question. Using the same model and dimensions on both sides makes similarity meaningful.',
  },
  {
    title: 'Pinecone vector store',
    detail:
      'Pinecone stores vectors plus lightweight metadata used for filtering. Separate namespaces keep RAG versions, embedding models, and chunking experiments from contaminating one another.',
  },
  {
    title: 'Answer and evaluation models',
    detail:
      'The answer model sees only the user question and retrieved text. A separate evaluation pass scores the saved answer and contexts against the golden dataset, so generation and judging are not mixed together.',
  },
  {
    title: 'Evaluation worker',
    detail:
      'A Docker worker claims pending runs from Supabase. Each run executes in an isolated child process, which means Stop/Delete can terminate in-flight work instead of leaving a run stuck in the running state.',
  },
] as const;

const similarityMetrics = [
  {
    name: 'Cosine similarity · used here',
    explanation:
      'Cosine compares the direction of two vectors rather than their raw length. In plain language, it asks whether the question and chunk point toward the same meaning. It works well for text embeddings and makes the returned score easy to rank from more similar to less similar.',
  },
  {
    name: 'Dot product',
    explanation:
      'Dot product considers direction and magnitude. It can work very well when the embedding model was trained for it, but unusually large vector values can influence the score. Normalized vectors make it behave similarly to cosine.',
  },
  {
    name: 'Euclidean distance',
    explanation:
      'Euclidean distance measures the straight-line distance between vectors. Smaller is closer. It is intuitive geometrically, although text embedding systems more commonly use cosine or dot product.',
  },
] as const;

const v4Steps = [
  'Classify the question and extract useful metadata such as document, component, date, or identifier.',
  'Create a few focused query rewrites instead of trusting one phrasing.',
  'Run filtered dense and BM25 retrieval, then fuse the candidate lists.',
  'Rerank and compress the candidates so only the most relevant sentences use context space.',
  'Generate the answer, verify its claims and citations against the selected text, and return “NOT FOUND” when verification fails.',
] as const;

const productionNextSteps = [
  {
    title: 'Authentication and authorization',
    detail:
      'Add Supabase Auth, validate JWTs in FastAPI, and use roles for upload, chat, evaluation, and administration. Turn on row-level security so users only see documents and runs they are allowed to access.',
  },
  {
    title: 'Secrets and network boundaries',
    detail:
      'Keep service-role, OpenAI, and Pinecone keys out of the browser; move production secrets into a managed secret store; rotate them; use HTTPS everywhere; and restrict CORS to the real frontend origin.',
  },
  {
    title: 'Upload safety',
    detail:
      'Check file signatures instead of trusting extensions, scan uploads for malware, keep strict size and page limits, sanitize filenames, and use private storage with short-lived signed URLs.',
  },
  {
    title: 'Abuse and cost controls',
    detail:
      'Add per-user rate limits, evaluation quotas, concurrency limits, request timeouts, and budget alerts. Expensive model work should be idempotent so retries do not quietly double the bill.',
  },
  {
    title: 'Observability and recovery',
    detail:
      'Add structured traces across retrieval and generation, redact sensitive text from logs, monitor provider latency and errors, and give background jobs heartbeats plus retry limits and a dead-letter state.',
  },
  {
    title: 'Better evaluation discipline',
    detail:
      'Version the golden dataset, separate a final holdout set, track cost and latency beside quality, and review failures by question type. A V4 should ship only when it improves the cases it was designed to fix.',
  },
] as const;

function SectionTitle({ children, subtitle }: { children: React.ReactNode; subtitle?: string }) {
  return (
    <Box sx={{ mt: 5, mb: 2 }}>
      <Typography variant="h5" component="h2" gutterBottom>
        {children}
      </Typography>
      {subtitle && <Typography color="text.secondary">{subtitle}</Typography>}
    </Box>
  );
}

export default function ReferenceGuidePage() {
  return (
    <Box sx={{ maxWidth: 1200, mx: 'auto' }}>
      <PageHeader
        title="RAG Reference Guide"
        description="A practical walkthrough of the three retrieval versions, the evaluation metrics, and the reasoning behind the design."
      />

      <Alert severity="info">
        The short version: V1 searches by meaning, V2 adds exact-term search, and V3 reranks the
        combined candidates. The answer prompt stays the same so retrieval changes can be compared
        fairly.
      </Alert>

      <SectionTitle subtitle="Each version answers a different retrieval question. The added complexity should solve a visible failure from the version before it.">
        V1, V2, and V3 at a glance
      </SectionTitle>
      <Grid container spacing={2}>
        {versions.map((version) => {
          const summary = ragVersionDescriptions[version.id];
          return (
            <Grid key={version.id} size={{ xs: 12, md: 4 }}>
              <Card sx={{ height: '100%' }}>
                <CardContent>
                  <Stack direction="row" spacing={1.5} alignItems="center" mb={1.5}>
                    {version.icon}
                    <Typography variant="h6">{summary.title}</Typography>
                  </Stack>
                  <Typography variant="body2" color="text.secondary" mb={2}>
                    {summary.summary}
                  </Typography>
                  <Chip label={version.question} size="small" variant="outlined" />
                  <Typography variant="body2" sx={{ mt: 2 }}>
                    {summary.flow}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          );
        })}
      </Grid>

      <SectionTitle subtitle="The system has two main paths: ingestion prepares searchable evidence, and question answering retrieves that evidence without exposing infrastructure credentials to the browser.">
        Architecture from browser to answer
      </SectionTitle>
      <Card>
        <CardContent>
          <Typography variant="subtitle2" gutterBottom>
            Ingestion path
          </Typography>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} alignItems="center" mb={3}>
            {[
              'React upload',
              'FastAPI validation',
              'Supabase PDF storage',
              'Parse + chunk',
              'Save raw text',
              'Create embeddings',
              'Pinecone namespaces',
            ].map((step, index, all) => (
              <Stack key={step} direction="row" spacing={1} alignItems="center">
                <Chip label={step} variant="outlined" color={index === all.length - 1 ? 'primary' : 'default'} />
                {index < all.length - 1 && <Typography color="text.secondary">→</Typography>}
              </Stack>
            ))}
          </Stack>
          <Typography variant="subtitle2" gutterBottom>
            Question path
          </Typography>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} alignItems="center">
            {[
              'User question',
              'FastAPI',
              'Question embedding',
              'V1 / V2 / V3 retrieval',
              'Fetch raw chunks',
              'Grounded prompt',
              'Answer + sources',
            ].map((step, index, all) => (
              <Stack key={step} direction="row" spacing={1} alignItems="center">
                <Chip label={step} variant="outlined" color={index === all.length - 1 ? 'primary' : 'default'} />
                {index < all.length - 1 && <Typography color="text.secondary">→</Typography>}
              </Stack>
            ))}
          </Stack>
        </CardContent>
      </Card>
      <Grid container spacing={2} sx={{ mt: 0 }}>
        {architectureLayers.map((layer) => (
          <Grid key={layer.title} size={{ xs: 12, md: 6 }}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {layer.title}
                </Typography>
                <Typography color="text.secondary">{layer.detail}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <SectionTitle subtitle="Here is what actually changes inside each version—and what does not.">
        How each version works
      </SectionTitle>
      <Stack spacing={2}>
        {versions.map((version) => {
          const summary = ragVersionDescriptions[version.id];
          return (
            <Card key={version.id}>
              <CardContent>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="flex-start">
                  <Box sx={{ pt: 0.5 }}>{version.icon}</Box>
                  <Box sx={{ flex: 1 }}>
                    <Typography variant="h6" gutterBottom>
                      {summary.title}
                    </Typography>
                    <Typography color="text.secondary" paragraph>
                      {version.question}
                    </Typography>
                    <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} mb={2}>
                      {version.how.map((step, index) => (
                        <Chip key={step} label={`${index + 1}. ${step}`} variant="outlined" />
                      ))}
                    </Stack>
                    <Grid container spacing={2}>
                      <Grid size={{ xs: 12, md: 4 }}>
                        <Typography variant="subtitle2">Where it helps</Typography>
                        <Typography variant="body2" color="text.secondary">
                          {version.strengths}
                        </Typography>
                      </Grid>
                      <Grid size={{ xs: 12, md: 4 }}>
                        <Typography variant="subtitle2">What to watch</Typography>
                        <Typography variant="body2" color="text.secondary">
                          {version.tradeoff}
                        </Typography>
                      </Grid>
                      <Grid size={{ xs: 12, md: 4 }}>
                        <Typography variant="subtitle2">Why we made this choice</Typography>
                        <Typography variant="body2" color="text.secondary">
                          {version.decision}
                        </Typography>
                      </Grid>
                    </Grid>
                  </Box>
                </Stack>
              </CardContent>
            </Card>
          );
        })}
      </Stack>

      <SectionTitle subtitle="Retrieval and generation are separate choices. Keeping them separate makes experiments easier to explain.">
        Models and shared design choices
      </SectionTitle>
      <Grid container spacing={2}>
        {Object.entries(embeddingModelDescriptions).map(([model, description]) => (
          <Grid key={model} size={{ xs: 12, md: 6 }}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {model}
                </Typography>
                <Typography color="text.secondary">{description}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
      <Card sx={{ mt: 2 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            What stays constant during a fair comparison
          </Typography>
          <Typography color="text.secondary" paragraph>
            The golden questions, source PDFs, answer prompt, and selected answer model stay fixed.
            The raw chunk text lives in Supabase, so embeddings can be rebuilt without parsing the
            PDFs again. Pinecone stores the searchable vectors in versioned namespaces.
          </Typography>
          <Typography color="text.secondary">
            The answer model only receives the question and retrieved passages. It must answer from
            that context, and it must return “NOT FOUND” when the evidence is absent. This rule is
            deliberately strict because a useful RAG system needs to know when not to answer.
          </Typography>
        </CardContent>
      </Card>

      <SectionTitle subtitle="An embedding is a compact numerical description of meaning. Similar questions and passages should land near one another in vector space.">
        Embeddings, dimensions, and vector similarity
      </SectionTitle>
      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Why 1,536 dimensions?
          </Typography>
          <Typography color="text.secondary" paragraph>
            Each chunk and question becomes a list of 1,536 numbers. More dimensions can represent
            more relationships, but they also increase storage, transfer, and indexing cost. This
            project fixes both supported OpenAI embedding models at 1,536 dimensions so the Pinecone
            index shape stays consistent and model comparisons remain straightforward.
          </Typography>
          <Typography color="text.secondary">
            The small model is the efficiency option; the large model is the higher-capability
            option. Switching models requires rebuilding the vectors, which is why the application
            keeps the original chunk text in Supabase and separates each model in Pinecone.
          </Typography>
        </CardContent>
      </Card>
      <Grid container spacing={2} sx={{ mt: 0 }}>
        {similarityMetrics.map((metric) => (
          <Grid key={metric.name} size={{ xs: 12, md: 4 }}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {metric.name}
                </Typography>
                <Typography color="text.secondary">{metric.explanation}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
      <Alert severity="info" sx={{ mt: 2 }}>
        The similarity metric must match the Pinecone index configuration. Scores from cosine, dot
        product, and Euclidean distance are not directly interchangeable, so comparisons should use
        the same metric and embedding setup.
      </Alert>

      <SectionTitle subtitle="No single score tells the whole story. Retrieval metrics explain what the system found; answer metrics explain what it did with that evidence.">
        What the evaluation metrics mean
      </SectionTitle>
      <Grid container spacing={2}>
        {Object.entries(evaluationMetricInfo).map(([metric, info]) => (
          <Grid key={metric} size={{ xs: 12, md: 6 }}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {info.label}
                </Typography>
                <Typography paragraph>{info.description}</Typography>
                <Divider sx={{ my: 1.5 }} />
                <Typography variant="body2" color="success.main" gutterBottom>
                  {metricNotes[metric].good}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {metricNotes[metric].watch}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Alert severity="warning" sx={{ mt: 2 }}>
        A high overall average can hide specific regressions. The evaluation detail page compares the
        same question across versions so you can see whether an improvement is broad or limited to a
        few easy examples.
      </Alert>

      <SectionTitle subtitle="The best next version is not simply a larger model. It should address observed retrieval failures while making the system safer to operate.">
        Next steps
      </SectionTitle>
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} alignItems="flex-start" mb={2}>
            <Chip label="Potential V4" color="primary" />
            <Box>
              <Typography variant="h6">Adaptive retrieval + answer verification</Typography>
              <Typography color="text.secondary">
                V4 would decide how to search based on the question, then check the final answer
                against its evidence before returning it.
              </Typography>
            </Box>
          </Stack>
          <Stack spacing={1.25}>
            {v4Steps.map((step, index) => (
              <Stack key={step} direction="row" spacing={1.5} alignItems="flex-start">
                <Chip label={index + 1} size="small" />
                <Typography>{step}</Typography>
              </Stack>
            ))}
          </Stack>
          <Divider sx={{ my: 2 }} />
          <Typography variant="body2" color="text.secondary">
            The tradeoff is more latency, cost, and moving parts. A sensible rollout would test each
            addition separately so query rewriting, filtering, compression, and verification each
            have to prove their value against V3.
          </Typography>
        </CardContent>
      </Card>
      <Typography variant="h6" component="h3" gutterBottom>
        Production and security improvements
      </Typography>
      <Grid container spacing={2} sx={{ mb: 5 }}>
        {productionNextSteps.map((step) => (
          <Grid key={step.title} size={{ xs: 12, md: 6 }}>
            <Card sx={{ height: '100%' }}>
              <CardContent>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  {step.title}
                </Typography>
                <Typography color="text.secondary">{step.detail}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  );
}
