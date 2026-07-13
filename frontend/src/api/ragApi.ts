import { httpClient } from './httpClient';
import type { RagQueryRequest, RagQueryResponse } from './types';
export const ragApi = {
  query: async (body: RagQueryRequest) =>
    (await httpClient.post<RagQueryResponse>('/rag/query', body)).data,
};
