import { Box, Typography } from '@mui/material';
export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Box sx={{ py: 5, textAlign: 'center' }}>
      <Typography variant="h6">{title}</Typography>
      <Typography color="text.secondary">{description}</Typography>
    </Box>
  );
}
