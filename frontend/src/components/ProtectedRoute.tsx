/**
 * Protected Route Guard
 *
 * Layman summary:
 *   Blocks unauthenticated visitors from seeing private chat pages and
 *   sends them to the `/login` screen instead.
 *
 * Technical details:
 *   Reads `{ user, loading }` from `useAuth()`. Renders a loading spinner
 *   while the session is resolving, redirects to `/login` if `user` is null,
 *   or renders `children` when authenticated.
 */

import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-50 dark:bg-neutral-900">
        <div className="text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-neutral-300 border-t-neutral-900 dark:border-neutral-700 dark:border-t-neutral-100 mx-auto mb-4" />
          <p className="text-sm text-neutral-500 dark:text-neutral-400">Loading session...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
}
