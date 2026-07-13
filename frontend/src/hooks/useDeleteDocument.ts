import { useMutation, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '../api/documentsApi';
export const useDeleteDocument = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: documentsApi.delete,
    onSuccess: (_, id) => {
      client.removeQueries({ queryKey: ['document', id] });
      client.invalidateQueries({ queryKey: ['documents'] });
    },
  });
};
