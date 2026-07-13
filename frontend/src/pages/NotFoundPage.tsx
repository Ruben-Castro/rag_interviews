import { Button, Stack, Typography } from '@mui/material';
import { Link } from 'react-router-dom';
export default function NotFoundPage() {
  return (
    <Stack alignItems="center" spacing={2} sx={{ py: 10 }}>
      <Typography variant="h2">404</Typography>
      <Typography variant="h5">Page not found</Typography>
      <Button component={Link} to="/" variant="contained">
        Return to dashboard
      </Button>
    </Stack>
  );
}
