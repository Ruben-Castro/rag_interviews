import { lazy, Suspense } from 'react';
import { createBrowserRouter } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { LoadingState } from '../components/common/LoadingState';
const Dashboard = lazy(() => import('../pages/DashboardPage'));
const Documents = lazy(() => import('../pages/DocumentsPage'));
const Chat = lazy(() => import('../pages/ChatPage'));
const ReferenceGuide = lazy(() => import('../pages/ReferenceGuidePage'));
const InterviewReference = lazy(() => import('../pages/InterviewReferencePage'));
const Evaluations = lazy(() => import('../pages/EvaluationsPage'));
const EvaluationDetails = lazy(() => import('../pages/EvaluationDetailsPage'));
const NotFound = lazy(() => import('../pages/NotFoundPage'));
const wrap = (node: React.ReactNode) => <Suspense fallback={<LoadingState />}>{node}</Suspense>;
export const router = createBrowserRouter([
  {
    element: <AppShell />,
    children: [
      { path: '/', element: wrap(<Dashboard />) },
      { path: '/documents', element: wrap(<Documents />) },
      { path: '/chat', element: wrap(<Chat />) },
      { path: '/guide', element: wrap(<ReferenceGuide />) },
      { path: '/reference/interview-prep', element: wrap(<InterviewReference />) },
      { path: '/evaluations', element: wrap(<Evaluations />) },
      { path: '/evaluations/:id', element: wrap(<EvaluationDetails />) },
      { path: '*', element: wrap(<NotFound />) },
    ],
  },
]);
