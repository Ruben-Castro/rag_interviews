import { Alert, Button } from '@mui/material';
export function AppErrorAlert({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  return (
    <Alert
      severity="error"
      action={
        onRetry ? (
          <Button color="inherit" onClick={onRetry}>
            Retry
          </Button>
        ) : undefined
      }
    >
      {error instanceof Error ? error.message : 'Something went wrong.'}
    </Alert>
  );
}
