// SSE client wrapper for Estudio endpoints
// Reads a text/event-stream POST response and dispatches typed events to callbacks.
// Controlled reconnection (no infinite auto-reconnect; closes on 'concluido' or 'erro').

import {
  SseConcluidoGeracao,
  SseConcluidoRevisao,
  SseErro,
  SseFragmento,
  SseIniciado,
  SseQualityGate,
  SseSugestao,
} from '@/domain/sse';
import { AppError } from '@/domain/error';

type EventHandler = (...args: any[]) => void;

export class SseClient {
  private url: string;
  private body: unknown;
  private handlers: Record<string, EventHandler> = {};
  private closed = false;
  private reconnectAttempts = 0;
  private readonly maxReconnects = 3;

  constructor(url: string, body: unknown) {
    this.url = url;
    this.body = body;
  }

  private connect(): void {
    if (this.closed) return;
    const headers = new Headers();
    headers.set('Content-Type', 'application/json');
    headers.set('Accept', 'text/event-stream');

    fetch(this.url, { method: 'POST', headers, body: JSON.stringify(this.body) })
      .then((response) => {
        if (!response.ok) {
          return response
            .json()
            .then((json: any) => {
              throw new AppError(
                response.status,
                json?.mensagem || `HTTP ${response.status}`,
                json?.detalhe,
                json?.pendencias
              );
            });
        }
        const contentType = response.headers.get('content-type') || '';
        if (!contentType.includes('text/event-stream')) {
          throw new AppError(502, 'Resposta inesperada do servidor de streaming.');
        }
        return response.body;
      })
      .then((stream: ReadableStream<Uint8Array> | null) => {
        if (!stream || this.closed) {
          this.cleanup();
          return;
        }
        const reader = stream.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        const pump = (): void => {
          reader.read().then(({ done, value }) => {
            if (done || this.closed) {
              this.cleanup();
              return;
            }
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() ?? '';

            let currentEvent = 'message';
            let dataChunks: string[] = [];

            const flush = () => {
              const raw = dataChunks.join('\n').trim();
              if (raw) {
                try {
                  const parsed = JSON.parse(raw);
                  this.dispatch(currentEvent, parsed);
                } catch {
                  // ignore malformed SSE data
                }
              }
              dataChunks = [];
            };

            for (const line of lines) {
              const trimmed = line.trim();
              if (trimmed.startsWith('event:')) {
                currentEvent = trimmed.slice(6).trim();
              } else if (trimmed.startsWith('data:')) {
                dataChunks.push(trimmed.slice(5).trim());
              } else if (trimmed === '') {
                flush();
                currentEvent = 'message';
              }
            }
            pump();
          }).catch((err) => {
            this.handleStreamError(err);
          });
        };
        pump();
      })
      .catch((err) => {
        this.handleStreamError(err);
      });
  }

  private dispatch(type: string, data: unknown): void {
    this.handlers[type]?.(data);
    this.handlers['*']?.(type, data);
  }

  private handleStreamError(error: unknown): void {
    if (this.closed) return;
    const appError =
      error instanceof AppError
        ? error
        : new AppError(502, 'Erro na conexão de streaming.', String(error ?? error));
    this.handlers.erro?.(appError);
    this.handlers['*']?.('erro', appError);
    if (!this.closed && this.reconnectAttempts < this.maxReconnects) {
      this.reconnectAttempts += 1;
      setTimeout(() => this.connect(), 1000 * this.reconnectAttempts);
    } else {
      this.cleanup();
    }
  }

  private cleanup(): void {
    this.closed = true;
  }

  on<T>(type: string, handler: (event: T) => void): () => void {
    this.handlers[type] = ((...args: any[]) => handler(args[0])) as EventHandler;
    return () => {
      this.handlers[type] = undefined as any;
    };
  }

  start(): void {
    this.closed = false;
    this.reconnectAttempts = 0;
    this.connect();
  }

  close(): void {
    this.closed = true;
  }

  static geracao(url: string, body: { roteiro_id: string; unidade_id: string; modelo_selecionado: string }) {
    const client = new SseClient(url, body);
    return {
      client,
      onIniciado(handler: (event: SseIniciado) => void) {
        return client.on('iniciado', handler);
      },
      onFragmento(handler: (event: SseFragmento) => void) {
        return client.on('fragmento', handler);
      },
      onQualityGate(handler: (event: SseQualityGate) => void) {
        return client.on('qualitygate', handler);
      },
      onConcluido(handler: (event: SseConcluidoGeracao) => void) {
        return client.on('concluido', handler);
      },
      onErro(handler: (event: SseErro) => void) {
        return client.on('erro', handler);
      },
      start() {
        client.start();
      },
      close() {
        client.close();
      },
    };
  }

  static revisao(url: string, body: { roteiro_id: string; unidade_id: string; trecho_selecionado: string; comando: string; modelo_selecionado: string }) {
    const client = new SseClient(url, body);
    return {
      client,
      onSugestao(handler: (event: SseSugestao) => void) {
        return client.on('sugestao', handler);
      },
      onConcluido(handler: (event: SseConcluidoRevisao) => void) {
        return client.on('concluido', handler);
      },
      onErro(handler: (event: SseErro) => void) {
        return client.on('erro', handler);
      },
      start() {
        client.start();
      },
      close() {
        client.close();
      },
    };
  }
}
