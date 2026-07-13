import { httpClient } from './httpClient';
import type { HealthResponse } from './types';
export const healthApi = {
  get: async () => (await httpClient.get<HealthResponse>('/health')).data,
};
