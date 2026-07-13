import { Skeleton, Stack } from '@mui/material';
export function LoadingState() {
  return (
    <Stack spacing={1} aria-label="Loading">
      <Skeleton height={56} />
      <Skeleton height={56} />
      <Skeleton height={56} />
    </Stack>
  );
}
