/**
 * Typed Backend API Client
 *
 * Layman summary:
 *   Lists all the actions the frontend can ask the backend to do (check
 *   health, verify login, list/create/delete chats, and load messages).
 *
 * Technical details:
 *   Provides strongly-typed async methods wrapping `httpClient<T>()` for
 *   `/health`, `/auth/me`, and `/threads` REST endpoints.
 */

import { httpClient } from './http';

export interface UserProfile {
  id: string;
  email: string | null;
}

export interface HealthResponse {
  status: string;
}

export interface ChatThread {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface CitationRecord {
  id: string;
  chunk_id: string;
  quote: string | null;
  chunk_text: string | null;
  ticker: string | null;
  fiscal_year: number | null;
  filing_type: string | null;
  section: string | null;
  page_number: number | null;
}

export interface ChatMessageRecord {
  id: string;
  thread_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
  citations?: CitationRecord[];
}

export const api = {
  /** Check whether the FastAPI backend is reachable. */
  async getHealth(): Promise<HealthResponse> {
    return httpClient<HealthResponse>('/health');
  },

  /** Verify the current Supabase JWT against the FastAPI backend. */
  async getMe(): Promise<UserProfile> {
    return httpClient<UserProfile>('/auth/me');
  },

  /** Fetch all conversation threads owned by the logged-in user. */
  async listThreads(): Promise<ChatThread[]> {
    return httpClient<ChatThread[]>('/threads');
  },

  /** Create a new conversation thread. */
  async createThread(title = 'New Chat'): Promise<ChatThread> {
    return httpClient<ChatThread>('/threads', {
      method: 'POST',
      body: { title },
    });
  },

  /** Load ordered message history for a specific conversation thread. */
  async getThreadMessages(threadId: string): Promise<ChatMessageRecord[]> {
    return httpClient<ChatMessageRecord[]>(`/threads/${threadId}/messages`);
  },

  /** Rename a conversation thread. */
  async renameThread(threadId: string, title: string): Promise<ChatThread> {
    return httpClient<ChatThread>(`/threads/${threadId}`, {
      method: 'PATCH',
      body: { title },
    });
  },

  /** Permanently delete a conversation thread and its messages. */
  async deleteThread(threadId: string): Promise<void> {
    return httpClient<void>(`/threads/${threadId}`, {
      method: 'DELETE',
    });
  },
};
