import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Stack,
  Typography,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import type { RagSource } from '../../api/types';
import { formatMetric } from '../../utils/formatters';
export function SourceList({ sources }: { sources: RagSource[] }) {
  if (!sources.length) return <Alert severity="info">No sources were returned.</Alert>;
  return (
    <Stack spacing={1}>
      {sources.map((s) => (
        <Accordion
          key={s.chunk_id}
          sx={
            s.used_for_answer
              ? { border: 1, borderColor: 'success.main', bgcolor: 'success.light' }
              : undefined
          }
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography>
              Source [{s.rank}] · {s.filename} · Page {s.page_number ?? 'N/A'} · Score{' '}
              {formatMetric(s.similarity_score)}
              {s.used_for_answer ? ' · Cited in answer' : ''}
            </Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography variant="body2">{s.text_preview}</Typography>
          </AccordionDetails>
        </Accordion>
      ))}
    </Stack>
  );
}
