import axios from 'axios';
export interface ApiError extends Error {
  requestId?: string;
  status?: number;
}
const baseURL =
  import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '');
if (!baseURL) throw new Error('VITE_API_BASE_URL is required');
export const httpClient = axios.create({ baseURL, timeout: 30000 });
httpClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;
      const message = Array.isArray(detail)
        ? detail
            .map((item: { msg?: string }) => item.msg)
            .filter(Boolean)
            .join(', ')
        : typeof detail === 'string'
          ? detail
          : error.code === 'ECONNABORTED'
            ? 'The request timed out.'
            : error.response
              ? 'The server could not complete the request.'
              : 'The backend is unavailable.';
      const normalized = new Error(message) as ApiError;
      normalized.status = error.response?.status;
      normalized.requestId = error.response?.headers['x-request-id'];
      return Promise.reject(normalized);
    }
    return Promise.reject(new Error('An unexpected error occurred.'));
  },
);
