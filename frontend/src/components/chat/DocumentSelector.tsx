import { Checkbox, ListItemText, MenuItem, TextField } from '@mui/material';
import type { Document } from '../../api/types';
export function DocumentSelector({
  documents,
  value,
  onChange,
}: {
  documents: Document[];
  value: string[];
  onChange: (ids: string[]) => void;
}) {
  return (
    <TextField
      select
      fullWidth
      label="Documents (optional)"
      value={value}
      onChange={(e) =>
        onChange(typeof e.target.value === 'string' ? e.target.value.split(',') : e.target.value)
      }
      slotProps={{
        select: {
          multiple: true,
          renderValue: (selected) => `${(selected as string[]).length} selected`,
        },
      }}
    >
      {documents
        .filter((d) => d.status === 'ready')
        .map((d) => (
          <MenuItem key={d.id} value={d.id}>
            <Checkbox checked={value.includes(d.id)} />
            <ListItemText primary={d.title || d.original_filename} />
          </MenuItem>
        ))}
    </TextField>
  );
}
