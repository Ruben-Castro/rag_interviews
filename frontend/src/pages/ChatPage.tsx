import { useState } from 'react';
import {
  Alert,
  Button,
  Card,
  CardContent,
  Slider,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { PageHeader } from '../components/common/PageHeader';
import { DocumentSelector } from '../components/chat/DocumentSelector';
import { SourceList } from '../components/chat/SourceList';
import { useDocuments } from '../hooks/useDocuments';
import { useRagQuery } from '../hooks/useRagQuery';
import type { RagQueryResponse } from '../api/types';
export default function ChatPage() {
  const [question, setQuestion] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [topK, setTopK] = useState(5);
  const [error, setError] = useState('');
  const [history, setHistory] = useState<{ question: string; response: RagQueryResponse }[]>([]);
  const docs = useDocuments({ page: 1, page_size: 100, status: 'ready' });
  const query = useRagQuery();
  const submit = () => {
    if (!question.trim()) {
      setError('Enter a question.');
      return;
    }
    setError('');
    query.mutate(
      {
        question: question.trim(),
        document_ids: selected.length ? selected : undefined,
        top_k: topK,
      },
      {
        onSuccess: (response) => {
          setHistory((h) => [...h, { question, response }]);
          setQuestion('');
        },
        onError: (e) => setError(e.message),
      },
    );
  };
  return (
    <>
      <PageHeader
        title="Ask Documents"
        description="Grounded answers from indexed PDF content"
        action={<Button onClick={() => setHistory([])}>Clear conversation</Button>}
      />
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Stack spacing={2}>
            <TextField
              multiline
              minRows={3}
              label="Question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              error={!!error}
            />
            <DocumentSelector
              documents={docs.data?.items ?? []}
              value={selected}
              onChange={setSelected}
            />
            <Typography>Top results: {topK}</Typography>
            <Slider
              aria-label="Top results"
              min={1}
              max={20}
              value={topK}
              onChange={(_, v) => setTopK(v as number)}
            />
            {error && <Alert severity="error">{error}</Alert>}
            <Button variant="contained" disabled={query.isPending} onClick={submit}>
              Ask documents
            </Button>
          </Stack>
        </CardContent>
      </Card>
      {!history.length && (
        <Alert severity="info">
          Ask about requirements, intervals, or procedures in your ready documents.
        </Alert>
      )}
      <Stack spacing={2}>
        {history.map((item, index) => (
          <Card key={`${item.question}-${index}`}>
            <CardContent>
              <Typography color="text.secondary">You</Typography>
              <Typography sx={{ mb: 2 }}>{item.question}</Typography>
              <Typography color="text.secondary">Assistant</Typography>
              <Typography sx={{ whiteSpace: 'pre-wrap', mb: 2 }}>{item.response.answer}</Typography>
              <SourceList sources={item.response.sources} />
            </CardContent>
          </Card>
        ))}
      </Stack>
    </>
  );
}
