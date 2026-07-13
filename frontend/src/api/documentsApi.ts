import { httpClient } from './httpClient';
import type { Document, PaginatedDocuments } from './types';
export interface DocumentFilters {
  page: number;
  page_size: number;
  status?: string;
  search?: string;
}
export const documentsApi = {
  list: async (filters: DocumentFilters) =>
    (await httpClient.get<PaginatedDocuments>('/documents', { params: filters })).data,
  get: async (id: string) => (await httpClient.get<Document>(`/documents/${id}`)).data,
  upload: async (file: File, title?: string, onProgress?: (percent: number) => void) => {
    const body = new FormData();
    body.append('file', file);
    if (title?.trim()) body.append('title', title.trim());
    return (
      await httpClient.post<Document>('/documents/upload', body, {
        onUploadProgress: (e) => onProgress?.(e.total ? Math.round((e.loaded / e.total) * 100) : 0),
      })
    ).data;
  },
  reingest: async (id: string) =>
    (await httpClient.post<Document>(`/documents/${id}/reingest`)).data,
  delete: async (id: string) => {
    await httpClient.delete(`/documents/${id}`);
  },
};
