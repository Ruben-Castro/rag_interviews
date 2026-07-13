import { useMutation, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '../api/documentsApi';
export const useUploadDocument = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      file,
      title,
      onProgress,
    }: {
      file: File;
      title?: string;
      onProgress?: (value: number) => void;
    }) => documentsApi.upload(file, title, onProgress),
    onSuccess: () => client.invalidateQueries({ queryKey: ['documents'] }),
  });
};
