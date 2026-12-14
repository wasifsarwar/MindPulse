import { afterEach, expect, test, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import App from './App';

afterEach(cleanup);

test('submits a synthetic check-in, displays the response and resets the form', async () => {
  const request = vi.fn().mockResolvedValue(Response.json({
    message: 'Example response',
    risk_level: 'low',
    recommendations: [],
    key_concerns: [],
    provider_contacted: false,
  }));
  vi.stubGlobal('fetch', request);
  render(<App />);

  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Test entry' } });
  fireEvent.click(screen.getByRole('button', { name: 'Submit Check-In' }));

  expect(await screen.findByText('Example response')).toBeTruthy();
  expect(request).toHaveBeenCalledWith(
    'http://localhost:8000/api/analyze-survey',
    expect.objectContaining({ method: 'POST' }),
  );
  expect(JSON.parse(request.mock.calls[0][1].body).thoughts).toBe('Test entry');

  fireEvent.click(screen.getByRole('button', { name: 'Start New Check-In' }));
  expect((screen.getByRole('textbox') as HTMLTextAreaElement).value).toBe('');
});

test('offers a retry when the server returns an error', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 503 })));
  render(<App />);
  fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Test entry' } });
  fireEvent.click(screen.getByRole('button', { name: 'Submit Check-In' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Try Again' }));
  expect(screen.getByText('Daily Check-In')).toBeTruthy();
});
