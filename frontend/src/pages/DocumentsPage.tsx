import { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  LinearProgress,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import RefreshIcon from '@mui/icons-material/Refresh';
import { documentsApi } from '../api/documentsApi';
import type { Document } from '../api/types';
import { useDocuments } from '../hooks/useDocuments';
import { useUploadDocument } from '../hooks/useUploadDocument';
import { useDeleteDocument } from '../hooks/useDeleteDocument';
import { useQueryClient } from '@tanstack/react-query';
import { PageHeader } from '../components/common/PageHeader';
import { DocumentStatusChip } from '../components/documents/DocumentStatusChip';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import { AppErrorAlert } from '../components/common/AppErrorAlert';
import { LoadingState } from '../components/common/LoadingState';
import { formatBytes, formatDate } from '../utils/formatters';
export default function DocumentsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [progress, setProgress] = useState(0);
  const [confirm, setConfirm] = useState<{ kind: 'delete' | 'reingest'; doc: Document } | null>(
    null,
  );
  const [message, setMessage] = useState('');
  const client = useQueryClient();
  const docs = useDocuments({
    page,
    page_size: 20,
    status: status || undefined,
    search: search || undefined,
  });
  const upload = useUploadDocument();
  const remove = useDeleteDocument();
  const select = (candidate: File | null) => {
    setMessage('');
    if (!candidate) return;
    if (!candidate.size) {
      setMessage('The PDF cannot be empty.');
      return;
    }
    if (candidate.size > 25 * 1024 * 1024) {
      setMessage('The PDF must be 25 MB or smaller.');
      return;
    }
    if (candidate.type !== 'application/pdf' || !candidate.name.toLowerCase().endsWith('.pdf')) {
      setMessage('Choose a PDF file.');
      return;
    }
    setFile(candidate);
  };
  const submit = () =>
    file &&
    upload.mutate(
      { file, title, onProgress: setProgress },
      {
        onSuccess: () => {
          setFile(null);
          setTitle('');
          setMessage('PDF uploaded successfully.');
        },
      },
    );
  const act = () => {
    if (!confirm) return;
    if (confirm.kind === 'delete')
      remove.mutate(confirm.doc.id, {
        onSuccess: () => {
          setConfirm(null);
          setMessage('Document deleted.');
        },
      });
    else
      documentsApi
        .reingest(confirm.doc.id)
        .then(() => client.invalidateQueries({ queryKey: ['documents'] }))
        .then(() => {
          setConfirm(null);
          setMessage('Reingestion started.');
        })
        .catch((e) => setMessage(e instanceof Error ? e.message : 'Reingestion failed.'));
  };
  return (
    <>
      <PageHeader title="Documents" description="Upload, inspect, and manage PDF sources" />
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Stack spacing={2}>
            <Typography variant="h6">Upload PDF</Typography>
            <Box
              sx={{ border: '1px dashed', borderColor: 'divider', p: 3, textAlign: 'center' }}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                select(e.dataTransfer.files[0] ?? null);
              }}
            >
              <Button component="label" variant="outlined">
                Choose PDF
                <input
                  hidden
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(e) => select(e.target.files?.[0] ?? null)}
                />
              </Button>
              <Typography variant="body2" sx={{ mt: 1 }}>
                {file?.name ?? 'or drag and drop one PDF here'}
              </Typography>
            </Box>
            <TextField
              label="Optional title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <Alert severity="info">The server performs authoritative PDF validation.</Alert>
            {upload.isPending && (
              <LinearProgress
                variant={progress ? 'determinate' : 'indeterminate'}
                value={progress}
              />
            )}
            <Button variant="contained" disabled={!file || upload.isPending} onClick={submit}>
              Upload
            </Button>
            {(message || upload.error) && (
              <Alert severity={upload.error ? 'error' : 'success'}>
                {upload.error?.message || message}
              </Alert>
            )}
          </Stack>
        </CardContent>
      </Card>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 2 }}>
        <TextField
          label="Search"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
        <TextField
          select
          label="Status"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          sx={{ minWidth: 160 }}
        >
          <MenuItem value="">All</MenuItem>
          {['pending', 'processing', 'ready', 'failed', 'deleting'].map((x) => (
            <MenuItem value={x} key={x}>
              {x}
            </MenuItem>
          ))}
        </TextField>
      </Stack>
      {docs.isLoading ? (
        <LoadingState />
      ) : docs.error ? (
        <AppErrorAlert error={docs.error} onRetry={() => docs.refetch()} />
      ) : (
        <Card>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Title or filename</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Pages</TableCell>
                <TableCell>Chunks</TableCell>
                <TableCell>Size</TableCell>
                <TableCell>Uploaded</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {docs.data?.items.map((d) => (
                <TableRow key={d.id}>
                  <TableCell>
                    <Typography fontWeight={600}>{d.title || d.original_filename}</Typography>
                    {d.title && <Typography variant="caption">{d.original_filename}</Typography>}
                  </TableCell>
                  <TableCell>
                    <DocumentStatusChip status={d.status} />
                  </TableCell>
                  <TableCell>{d.page_count ?? '—'}</TableCell>
                  <TableCell>{d.chunk_count}</TableCell>
                  <TableCell>{formatBytes(d.file_size_bytes)}</TableCell>
                  <TableCell>{formatDate(d.created_at)}</TableCell>
                  <TableCell>
                    <Button
                      aria-label={`Reingest ${d.original_filename}`}
                      onClick={() => setConfirm({ kind: 'reingest', doc: d })}
                    >
                      <RefreshIcon />
                    </Button>
                    <Button
                      color="error"
                      aria-label={`Delete ${d.original_filename}`}
                      onClick={() => setConfirm({ kind: 'delete', doc: d })}
                    >
                      <DeleteIcon />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {!docs.data?.items.length && <Typography sx={{ p: 3 }}>No documents found.</Typography>}
          <Stack direction="row" justifyContent="flex-end" spacing={1} sx={{ p: 2 }}>
            <Button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </Button>
            <Button
              disabled={(docs.data?.items.length ?? 0) < 20}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </Stack>
        </Card>
      )}
      <ConfirmDialog
        open={!!confirm}
        title={confirm?.kind === 'delete' ? 'Delete document?' : 'Reingest document?'}
        description={
          confirm?.kind === 'delete'
            ? 'This removes the PDF, chunks, and vectors.'
            : 'Existing chunks and vectors will be replaced.'
        }
        confirmLabel={confirm?.kind === 'delete' ? 'Delete' : 'Reingest'}
        busy={remove.isPending}
        onCancel={() => setConfirm(null)}
        onConfirm={act}
      />
    </>
  );
}
