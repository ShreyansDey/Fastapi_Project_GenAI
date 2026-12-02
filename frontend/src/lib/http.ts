/**
 * Authenticated HTTP Fetch Wrapper
 *
 * Layman summary:
 *   A helper function for talking to our FastAPI backend. It automatically
 *   attaches the logged-in user's security token to every request and turns
 *   server errors into readable messages.
 *
 * Technical details:
 *   Wraps `fetch()`, retrieves the current `access_token` from
 *   `supabase.auth.getSession()`, injects `Authorization: Bearer <token>`,
 *   serializes JSON bodies, and throws `HttpError` on non-2xx responses.
 */

import { env } from './env';
import { supabase } from './supabase';

/** Structured error thrown when the backend returns a non-2xx HTTP status. */
export class HttpError extends Error {
  status: number;
  data: unknown;

  constructor(status: number, message: string, data?: unknown) {
    super(message);
    this.name = 'HttpError';
    this.status = status;
    this.data = data;
  }
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
}

/**
 * Send an HTTP request to the FastAPI backend with automatic Bearer token auth.
 */
export async function httpClient<T = unknown>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { session } = (await supabase.auth.getSession()).data;
  const token = session?.access_token;

  const url = path.startsWith('http')
    ? path
    : `${env.API_BASE_URL.replace(/\/$/, '')}/${path.replace(/^\//, '')}`;

  const headers = new Headers(options.headers);

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  let body: BodyInit | undefined;
  if (options.body !== undefined) {
    if (
      typeof options.body === 'string' ||
      options.body instanceof FormData ||
      options.body instanceof Blob
    ) {
      body = options.body as BodyInit;
    } else {
      headers.set('Content-Type', 'application/json');
      body = JSON.stringify(options.body);
    }
  }

  const response = await fetch(url, {
    ...options,
    headers,
    body,
  });

  if (!response.ok) {
    let errorDetail = response.statusText;
    let data: unknown;
    try {
      data = await response.json();
      if (data && typeof data === 'object' && 'detail' in data) {
        errorDetail = String((data as { detail: unknown }).detail);
      }
    } catch {
      // Body is not JSON
    }
    throw new HttpError(response.status, errorDetail, data);
  }

  // Return undefined for 204 No Content responses (e.g. DELETE)
  if (response.status === 204) {
    return undefined as unknown as T;
  }

  return response.json() as Promise<T>;
}
