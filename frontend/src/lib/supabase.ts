import { createClient } from '@supabase/supabase-js';
import { env } from './env';

// Browser-safe Supabase client initialized with anon key
export const supabase = createClient(env.SUPABASE_URL, env.SUPABASE_ANON_KEY);
