/**
 * Frontend Environment Configuration
 *
 * Layman summary:
 *   Reads and checks the public settings (API server address and Supabase
 *   project keys) from `frontend/.env`. If any setting is missing, the app
 *   stops immediately with a clear error message.
 *
 * Technical details:
 *   Single source of truth for Vite `import.meta.env` variables. Exports a
 *   frozen `env` object validated at module load time via `requireEnv()`.
 */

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
