import { useMutation } from '@tanstack/react-query';
import { ragApi } from '../api/ragApi';
export const useRagQuery = () => useMutation({ mutationFn: ragApi.query });
