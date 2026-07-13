import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { healthApi } from '../../api/healthApi';
import {
  AppBar,
  Box,
  Chip,
  Divider,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import DashboardIcon from '@mui/icons-material/Dashboard';
import DescriptionIcon from '@mui/icons-material/Description';
import QuestionAnswerIcon from '@mui/icons-material/QuestionAnswer';
import AssessmentIcon from '@mui/icons-material/Assessment';
import MenuBookIcon from '@mui/icons-material/MenuBook';
const width = 240;
const links = [
  ['/', 'Dashboard', <DashboardIcon />],
  ['/documents', 'Documents', <DescriptionIcon />],
  ['/chat', 'Ask Documents', <QuestionAnswerIcon />],
  ['/evaluations', 'Evaluations', <AssessmentIcon />],
  ['/guide', 'RAG Guide', <MenuBookIcon />],
] as const;
function Nav() {
  return (
    <>
      <Toolbar>
        <Typography variant="h6">Document AI</Typography>
      </Toolbar>
      <Divider />
      <List>
        {links.map(([to, label, icon]) => (
          <ListItemButton
            key={to}
            component={NavLink}
            to={to}
            end={to === '/'}
            sx={{ '&.active': { bgcolor: 'action.selected', color: 'primary.main' } }}
          >
            <ListItemIcon>{icon}</ListItemIcon>
            <ListItemText primary={label} />
          </ListItemButton>
        ))}
      </List>
    </>
  );
}
export function AppShell() {
  const [mobile, setMobile] = useState(false);
  const health = useQuery({
    queryKey: ['health'],
    queryFn: healthApi.get,
    refetchInterval: 60000,
    retry: 1,
  });
  const label = health.isError
    ? 'Unavailable'
    : health.data?.status === 'ok'
      ? 'Connected'
      : 'Degraded';
  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <AppBar
        position="fixed"
        color="inherit"
        elevation={0}
        sx={{ borderBottom: 1, borderColor: 'divider', zIndex: (t) => t.zIndex.drawer + 1 }}
      >
        <Toolbar>
          <IconButton
            aria-label="Open navigation"
            onClick={() => setMobile(true)}
            sx={{ display: { md: 'none' }, mr: 1 }}
          >
            <MenuIcon />
          </IconButton>
          <Typography sx={{ flexGrow: 1, fontWeight: 600 }}>RAG Document Assistant</Typography>
          <Chip
            size="small"
            label={label}
            color={label === 'Connected' ? 'success' : label === 'Degraded' ? 'warning' : 'error'}
            variant="outlined"
          />
        </Toolbar>
      </AppBar>
      <Drawer
        variant="permanent"
        sx={{ display: { xs: 'none', md: 'block' }, width, [`& .MuiDrawer-paper`]: { width } }}
      >
        <Nav />
      </Drawer>
      <Drawer
        open={mobile}
        onClose={() => setMobile(false)}
        sx={{ display: { md: 'none' }, [`& .MuiDrawer-paper`]: { width } }}
      >
        <Nav />
      </Drawer>
      <Box
        component="main"
        sx={{ flexGrow: 1, p: { xs: 2, md: 4 }, mt: 8, width: { md: `calc(100% - ${width}px)` } }}
      >
        <Outlet />
      </Box>
    </Box>
  );
}
