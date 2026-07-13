export const evaluationMetricInfo = {
  faithfulness: {
    label: 'Faithfulness',
    description: 'How well the generated answer is supported by the retrieved document context.',
  },
  response_relevancy: {
    label: 'Response relevancy',
    description: 'How directly and completely the generated answer addresses the question.',
  },
  context_precision: {
    label: 'Context precision',
    description:
      'How much of the retrieved context is relevant, with useful passages ranked earlier.',
  },
  context_recall: {
    label: 'Context recall',
    description: 'How much of the information needed by the reference answer was retrieved.',
  },
  abstention_accuracy: {
    label: 'Abstention accuracy',
    description:
      'For intentionally unanswerable questions, checks that the assistant returned exactly "NOT FOUND" instead of inventing an answer.',
  },
} as const;

export type EvaluationMetricName = keyof typeof evaluationMetricInfo;
export const evaluationMetricNames = Object.keys(evaluationMetricInfo) as EvaluationMetricName[];
