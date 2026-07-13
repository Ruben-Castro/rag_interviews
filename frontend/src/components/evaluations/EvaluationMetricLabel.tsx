import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import { Box, IconButton, Tooltip } from '@mui/material';
import { evaluationMetricInfo, type EvaluationMetricName } from './evaluationMetrics';

export function EvaluationMetricLabel({ metric }: { metric: EvaluationMetricName }) {
  const info = evaluationMetricInfo[metric];
  return (
    <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.25 }}>
      {info.label}
      <Tooltip title={info.description} arrow>
        <IconButton
          size="small"
          aria-label={`About ${info.label}`}
          sx={{ p: 0.25, color: 'text.secondary' }}
        >
          <InfoOutlinedIcon sx={{ fontSize: 16 }} />
        </IconButton>
      </Tooltip>
    </Box>
  );
}
