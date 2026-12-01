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

export interface ChatMessageRecord {
  id: string;
  thread_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
}

/**
 * Backend API service methods
 */
export const api = {
  async getHealth(): Promise<HealthResponse> {
    return httpClient<HealthResponse>('/health');
  },

  async getMe(): Promise<UserProfile> {
    return httpClient<UserProfile>('/auth/me');
  },

  async listThreads(): Promise<ChatThread[]> {
    return httpClient<ChatThread[]>('/threads');
  },

  async createThread(title = 'New Chat'): Promise<ChatThread> {
    return httpClient<ChatThread>('/threads', {
      method: 'POST',
      body: { title },
    });
  },

  async getThreadMessages(threadId: string): Promise<ChatMessageRecord[]> {
    return httpClient<ChatMessageRecord[]>(`/threads/${threadId}/messages`);
  },

  async deleteThread(threadId: string): Promise<void> {
    return httpClient<void>(`/threads/${threadId}`, {
      method: 'DELETE',
    });
  },
};
