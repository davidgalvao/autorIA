// Vitest setup: jsdom environment + custom matchers + test helpers.

import '@testing-library/jest-dom';
import { expect, vi, beforeEach, afterEach } from 'vitest';

beforeEach(() => {
  vi.restoreAllMocks();
  globalThis.fetch = vi.fn() as any;
});

afterEach(() => {
  vi.restoreAllMocks();
});

// Helper para criar uma resposta SSE simulada a partir de um array de eventos.
// Cada evento: { type: string, data: any }.
// Formato SSE: "event: <type>\ndata: <json>\n\n"
export function criarRespostaSse(eventos: Array<{ type: string; data: any }>): Response {
  const corpo = eventos
    .map(({ type, data }) => `event: ${type}\ndata: ${JSON.stringify(data)}\n\n`)
    .join('');
  const stream = new ReadableStream({
    start(controller) {
      const encoder = new TextEncoder();
      controller.enqueue(encoder.encode(corpo));
      controller.close();
    },
  });
  return new Response(stream, {
    status: 200,
    headers: { 'Content-Type': 'text/event-stream' },
  });
}

// Helper para criar uma resposta JSON simulada
export function criarRespostaJson(dados: any, status = 200): Response {
  return new Response(JSON.stringify(dados), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}
