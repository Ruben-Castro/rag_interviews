import { httpClient } from './httpClient';
import type { EvaluationRunRequest, EvaluationSummary, RagSystemsResponse } from './types';
export const evaluationsApi = {
  list: async () => (await httpClient.get<EvaluationSummary[]>('/evaluations')).data,
  get: async (id: string) => (await httpClient.get<EvaluationSummary>(`/evaluations/${id}`)).data,
  systems: async () =>
    (await httpClient.get<RagSystemsResponse>('/evaluations/systems/configuration')).data,
  run: async (body: EvaluationRunRequest) =>
    (await httpClient.post<{ id: string }>('/evaluations/run', body)).data,
  delete: async (id: string) => {
    await httpClient.delete(`/evaluations/${id}`);
  },
};
