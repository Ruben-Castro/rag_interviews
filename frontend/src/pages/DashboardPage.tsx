import { Button, Card, CardContent, Grid, Stack, Typography } from '@mui/material';
import { Link } from 'react-router-dom';
import { useDocuments } from '../hooks/useDocuments';
import { useEvaluations } from '../hooks/useEvaluations';
import { PageHeader } from '../components/common/PageHeader';
import { LoadingState } from '../components/common/LoadingState';
import { AppErrorAlert } from '../components/common/AppErrorAlert';
export default function DashboardPage() {
  const docs = useDocuments({ page: 1, page_size: 10 });
  const evaluations = useEvaluations();
  if (docs.isLoading) return <LoadingState />;
  if (docs.error) return <AppErrorAlert error={docs.error} onRetry={() => docs.refetch()} />;
  const items = docs.data?.items ?? [];
  const stats = [
    ['Documents on this page', items.length],
    ['Ready', items.filter((d) => d.status === 'ready').length],
    ['Failed', items.filter((d) => d.status === 'failed').length],
  ];
  return (
    <>
      <PageHeader title="Dashboard" description="Current backend activity and quick actions" />
      <Grid container spacing={2}>
        {stats.map(([label, value]) => (
          <Grid size={{ xs: 12, sm: 4 }} key={label}>
            <Card>
              <CardContent>
                <Typography color="text.secondary">{label}</Typography>
                <Typography variant="h3">{value}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ my: 3 }}>
        <Button component={Link} to="/documents" variant="contained">
          Upload PDF
        </Button>
        <Button component={Link} to="/chat" variant="outlined">
          Ask a question
        </Button>
        <Button component={Link} to="/evaluations" variant="outlined">
          Run evaluation
        </Button>
      </Stack>
      <Card>
        <CardContent>
          <Typography variant="h6">Recent evaluation runs</Typography>
          <Typography color="text.secondary">
            {evaluations.data?.length
              ? `${evaluations.data.length} run(s) available.`
              : 'No evaluation runs yet.'}
          </Typography>
        </CardContent>
      </Card>
    </>
  );
}
