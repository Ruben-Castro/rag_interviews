import { useQuery } from '@tanstack/react-query';
import { documentsApi, type DocumentFilters } from '../api/documentsApi';
export const useDocuments = (filters: DocumentFilters) =>
  useQuery({ queryKey: ['documents', filters], queryFn: () => documentsApi.list(filters) });
