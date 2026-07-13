import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { evaluationsApi } from '../api/evaluationsApi';
import type { EvaluationSummary } from '../api/types';
export const useEvaluations = () =>
  useQuery({ queryKey: ['evaluations'], queryFn: evaluationsApi.list });
export const useEvaluation = (id: string) =>
  useQuery({
    queryKey: ['evaluation', id],
    queryFn: () => evaluationsApi.get(id),
    refetchInterval: (query) =>
      ['pending', 'running'].includes(query.state.data?.status ?? '') ? 3000 : false,
  });
export const useRagSystems = () =>
  useQuery({ queryKey: ['rag-systems'], queryFn: evaluationsApi.systems, staleTime: 300000 });
export const useRunEvaluation = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: evaluationsApi.run,
    onSuccess: () => client.invalidateQueries({ queryKey: ['evaluations'] }),
  });
};
export const useDeleteEvaluation = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: evaluationsApi.delete,
    onMutate: async (id) => {
      await client.cancelQueries({ queryKey: ['evaluations'] });
      const previous = client.getQueryData<EvaluationSummary[]>(['evaluations']);
      client.setQueryData<EvaluationSummary[]>(['evaluations'], (runs) =>
        runs?.filter((run) => run.id !== id),
      );
      return { previous };
    },
    onError: (_error, _id, context) => {
      if (context?.previous) client.setQueryData(['evaluations'], context.previous);
    },
    onSettled: () => client.invalidateQueries({ queryKey: ['evaluations'] }),
  });
};
