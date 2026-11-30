// Single source of truth for frontend environment variables.
// Fail fast on application startup if any required environment variable is missing.

function requireEnv(key: string, value: string | undefined): string {
  if (!value || value.trim() === '') {
    throw new Error(
      `[Configuration Error] Missing required environment variable: ${key}. Check frontend/.env.`
    );
  }
  return value.trim();
}

export const env = {
  API_BASE_URL: requireEnv(
    'VITE_API_BASE_URL',
    import.meta.env.VITE_API_BASE_URL
  ),
  SUPABASE_URL: requireEnv(
    'VITE_SUPABASE_URL',
    import.meta.env.VITE_SUPABASE_URL
  ),
  SUPABASE_ANON_KEY: requireEnv(
    'VITE_SUPABASE_ANON_KEY',
    import.meta.env.VITE_SUPABASE_ANON_KEY
  ),
} as const;
