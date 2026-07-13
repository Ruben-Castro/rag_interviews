import type { RagSystemConfig } from '../../api/types';

export const ragVersionDescriptions: Record<
  string,
  { title: string; summary: string; flow: string }
> = {
  v1: {
    title: 'V1 · Dense retrieval',
    summary:
      'Semantic baseline. Best when the question and source express the same idea in similar language.',
    flow: 'Question → 1536-dimensional query embedding → Pinecone similarity search → top-K chunks → answer model.',
  },
  v2: {
    title: 'V2 · Hybrid retrieval',
    summary:
      'Adds exact-term matching, improving retrieval for identifiers, measurements, names, and uncommon terminology.',
    flow: 'Question → dense Pinecone search + BM25 keyword search → fused ranking → top-K chunks → answer model.',
  },
  v3: {
    title: 'V3 · Hybrid + reranking',
    summary:
      'Adds a final relevance pass so the strongest hybrid candidates are placed first before answering.',
    flow: 'Question → dense + BM25 candidates → score fusion → OpenAI relevance reranking → top-K chunks → answer model.',
  },
};

export const embeddingModelDescriptions: Record<string, string> = {
  'text-embedding-3-small':
    'Efficiency-oriented semantic retrieval. It produces the same 1536-dimensional index shape used by this evaluation, making cost and retrieval-quality comparisons direct.',
  'text-embedding-3-large':
    'Higher-capability semantic retrieval, configured to 1536 dimensions. It changes how questions and chunks are matched; it does not generate the final answer.',
};

export function describeRagSystem(system?: RagSystemConfig) {
  return (
    ragVersionDescriptions[system?.version ?? ''] ?? {
      title: system?.label ?? 'RAG system',
      summary: 'Retrieves source passages and gives them to the selected answer model.',
      flow: 'Question → retrieval → top-K chunks → answer model.',
    }
  );
}

export function describeAnswerModel(model: string) {
  return `${model} receives only the user question and retrieved passages, then produces the grounded answer. Changing it tests answer synthesis while retrieval stays fixed.`;
}
