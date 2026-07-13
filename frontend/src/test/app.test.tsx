import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DocumentStatusChip } from '../components/documents/DocumentStatusChip';
import NotFoundPage from '../pages/NotFoundPage';
describe('basic UI', () => {
  it('renders status text', () => {
    render(<DocumentStatusChip status="ready" />);
    expect(screen.getByText('ready')).toBeInTheDocument();
  });
  it('renders not found page', () => {
    render(
      <MemoryRouter>
        <NotFoundPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('Page not found')).toBeInTheDocument();
  });
});
