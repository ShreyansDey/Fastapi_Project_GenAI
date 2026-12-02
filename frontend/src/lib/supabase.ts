/**
 * Browser Supabase Client
 *
 * Layman summary:
 *   Creates the browser-side connection to Supabase so users can sign in,
 *   sign out, and keep their login session active.
 *
 * Technical details:
 *   Initializes `@supabase/supabase-js` `createClient` with the public
 *   `SUPABASE_URL` and `SUPABASE_ANON_KEY` from `env.ts`.
 */

import { createClient } from '@supabase/supabase-js';
import { env } from './env';

export const supabase = createClient(env.SUPABASE_URL, env.SUPABASE_ANON_KEY);
