import { env } from './env';
import { supabase } from './supabase';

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
 * Fetch wrapper that attaches the Supabase session JWT bearer token
 * to every request directed to the backend API.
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

  // If 204 No Content
  if (response.status === 204) {
    return undefined as unknown as T;
  }

  return response.json() as Promise<T>;
}
