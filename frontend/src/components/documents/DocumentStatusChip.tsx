import { Chip } from '@mui/material';
import type { DocumentStatus } from '../../api/types';
const colors: Record<DocumentStatus, 'default' | 'info' | 'success' | 'error' | 'warning'> = {
  pending: 'default',
  processing: 'info',
  ready: 'success',
  failed: 'error',
  deleting: 'warning',
};
export function DocumentStatusChip({ status }: { status: DocumentStatus }) {
  return <Chip size="small" label={status} color={colors[status]} />;
}
