// Typed HTTP client (fetch wrapper) for the autorIA frontend
// Base URL from VITE_API_BASE_URL. All endpoints under /api/*.
// Centralized error handling -> AppError (pt-BR friendly messages).
// Never leaks raw fetch types to pages; returns typed DTOs.

/// <reference types="vite/client" />

import { AppError } from '@/domain/error';

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

// Friendly PT-BR messages per HTTP status (spec 04, Seção 3.3)
const STATUS_MESSAGES: Record<number, string> = {
  400: 'Requisição inválida. Verifique os dados informados e tente novamente.',
  404: 'Não foi possível encontrar o item solicitado.',
  409: 'Este item já existe. Use um identificador diferente.',
  422: 'Os dados informados estão incompletos ou inválidos.',
  502: 'Serviço de IA temporariamente indisponível. Tente novamente em instantes.',
  503: 'Serviço temporariamente indisponível. Tente novamente em instantes.',
};

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  headers?: Record<string, string>;
}

async function parseJson<T>(response: Response): Promise<T | null> {
  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json') && !contentType.includes('text/json')) {
    return null;
  }
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as T;
  } catch {
    return null;
  }
}

export async function httpRequest<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { body, headers: customHeaders = {}, ...rest } = options;
  const url = `${BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;

  const isFormData = body instanceof FormData;
  const headers: Record<string, string> = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...customHeaders,
  };

  let bodyInit: BodyInit | undefined;
  if (isFormData) {
    bodyInit = body as FormData;
  } else if (body !== undefined) {
    bodyInit = JSON.stringify(body);
  }

  let response: Response;
  try {
    response = await fetch(url, {
      ...rest,
      headers,
      body: bodyInit,
    });
  } catch (error) {
    throw new AppError(
      0,
      'Não foi possível conectar ao servidor. Verifique se o backend está em execução.',
      String(error ?? error)
    );
  }

  if (!response.ok) {
    type ErrorBody = { codigo?: number; mensagem?: string; detalhe?: string; pendencias?: string[] };
    const errorBody = (await parseJson<ErrorBody>(response)) ?? {};
    const friendly = STATUS_MESSAGES[response.status] || errorBody.mensagem || 'Erro inesperado.';
    throw new AppError(response.status, friendly, errorBody.detalhe, errorBody.pendencias);
  }

  // For 204 / empty responses, return null cast to T
  if (response.status === 204 || response.status === 205) {
    return null as T;
  }

  const data = (await parseJson<T>(response)) ?? (null as T);
  return data;
}

export async function httpGet<T>(path: string, headers?: Record<string, string>): Promise<T> {
  return httpRequest<T>(path, { method: 'GET', headers });
}

export async function httpPost<T>(
  path: string,
  body: unknown,
  headers?: Record<string, string>
): Promise<T> {
  return httpRequest<T>(path, { method: 'POST', headers, body });
}

export async function httpPut<T>(
  path: string,
  body: unknown,
  headers?: Record<string, string>
): Promise<T> {
  return httpRequest<T>(path, { method: 'PUT', headers, body });
}
