import { httpClient } from './http';

export interface UserProfile {
  id: string;
  email: string | null;
}

export interface HealthResponse {
  status: string;
}

/**
 * Backend API service methods
 */
export const api = {
  /**
   * Health check
   */
  async getHealth(): Promise<HealthResponse> {
    return httpClient<HealthResponse>('/health');
  },

  /**
   * Get current authenticated user profile verified by the FastAPI backend
   */
  async getMe(): Promise<UserProfile> {
    return httpClient<UserProfile>('/auth/me');
  },
};
