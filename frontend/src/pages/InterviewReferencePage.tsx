import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Typography,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import { PageHeader } from '../components/common/PageHeader';

const interviewQuestions = [
  {
    question: 'Why use RAG instead of fine-tuning the model on the PDFs?',
    answer:
      'RAG keeps the facts outside the model and retrieves them when needed. That makes sources visible, documents replaceable, and answers easier to audit. Fine-tuning is useful for behavior or style, but it is a poor substitute for a changing factual knowledge base.',
  },
  {
    question: 'Why store raw chunks in Supabase if vectors already exist in Pinecone?',
    answer:
      'A vector is useful for similarity, but it is not the original evidence. Supabase remains the source of truth for chunk text and metadata. That lets us rebuild embeddings with another model, change dimensions, inspect retrieved text, and keep Pinecone focused on search.',
  },
  {
    question: 'Why use separate Pinecone namespaces?',
    answer:
      'Each RAG setup can have its own vector population without mixing incompatible experiments. A namespace makes the retrieval version explicit and lets us compare systems while keeping the underlying documents the same.',
  },
  {
    question: 'How do chunk size and overlap affect retrieval?',
    answer:
      'Small chunks are precise but can split an explanation in half. Large chunks preserve context but may add noise. Overlap protects facts that sit near a boundary, although too much overlap creates duplicate results. We expose both settings because the best balance depends on the documents.',
  },
  {
    question: 'What does top-K control?',
    answer:
      'Top-K is the number of final chunks given to the answer model. Too few can omit evidence; too many can bury the answer in unrelated text and increase cost. V3 tries to make a modest top-K more useful by reranking first.',
  },
  {
    question: 'How does the application reduce hallucination?',
    answer:
      'The prompt limits the model to the user question and retrieved context. If the evidence is missing, the required answer is exactly “NOT FOUND.” We also evaluate faithfulness and abstention separately, because confident guessing should never look like success.',
  },
  {
    question: 'How do you know V3 is actually better than V2?',
    answer:
      'We run the same golden questions, documents, answer model, and retrieval settings across both versions. Then we compare metrics and retrieved chunks question by question. An average improvement is useful, but the per-question view shows which failure cases were genuinely fixed.',
  },
  {
    question: 'What would you improve next?',
    answer:
      'I would inspect repeated failure groups before adding another model. Useful next steps might include query rewriting, metadata filters, better fusion tuning, or document-aware chunking. The evaluation results should choose the next feature, not the other way around.',
  },
] as const;

export default function InterviewReferencePage() {
  return (
    <Box sx={{ maxWidth: 900, mx: 'auto' }}>
      <PageHeader
        title="Interview Preparation"
        description="Conversational answers to common questions about this RAG project."
      />
      <Alert severity="info" sx={{ mb: 3 }}>
        Use these as talking points, not a script. A strong answer explains the tradeoff and connects
        it to something the evaluation actually measures.
      </Alert>
      {interviewQuestions.map((item) => (
        <Accordion key={item.question} disableGutters>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Typography fontWeight={600}>{item.question}</Typography>
          </AccordionSummary>
          <AccordionDetails>
            <Typography color="text.secondary">{item.answer}</Typography>
          </AccordionDetails>
        </Accordion>
      ))}
    </Box>
  );
}
