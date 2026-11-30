import { useEffect, useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { api, type UserProfile } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function HomePage() {
  const { user, signOut } = useAuth();
  const [backendUser, setBackendUser] = useState<UserProfile | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [loadingBackend, setLoadingBackend] = useState(true);

  useEffect(() => {
    // Verify that our browser token successfully authenticates with the FastAPI backend
    api
      .getMe()
      .then((data) => {
        setBackendUser(data);
        setBackendError(null);
      })
      .catch((err: unknown) => {
        setBackendError(
          err instanceof Error
            ? err.message
            : 'Failed to verify user against backend'
        );
      })
      .finally(() => {
        setLoadingBackend(false);
      });
  }, []);

  return (
    <div className="min-h-screen bg-neutral-50 p-6 dark:bg-neutral-900">
      <header className="mx-auto max-w-4xl flex items-center justify-between pb-6 border-b border-neutral-200 dark:border-neutral-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            Driftwood Document Copilot
          </h1>
          <p className="text-sm text-neutral-500">
            SEC 10-K Grounded Research Assistant
          </p>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-xs text-neutral-500 font-mono">
            {user?.email}
          </span>
          <Button variant="outline" size="sm" onClick={() => signOut()}>
            Sign Out
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-4xl pt-8 space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Authentication Status</CardTitle>
            <CardDescription>
              End-to-end token verification: Supabase Browser Client → FastAPI Backend (`GET /auth/me`)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-lg bg-neutral-100 p-4 dark:bg-neutral-800 font-mono text-xs space-y-2">
              <div>
                <span className="text-neutral-500">Frontend Supabase User ID: </span>
                <span className="text-emerald-600 dark:text-emerald-400 font-semibold">{user?.id}</span>
              </div>
              <div>
                <span className="text-neutral-500">Frontend Supabase Email: </span>
                <span>{user?.email}</span>
              </div>
            </div>

            <div className="pt-2">
              <h4 className="text-sm font-semibold mb-2">FastAPI Backend Verification:</h4>
              {loadingBackend && (
                <p className="text-sm text-neutral-500">Calling `GET /auth/me` with bearer token...</p>
              )}
              {backendError && (
                <div className="rounded-md bg-amber-50 p-3 text-xs text-amber-700 dark:bg-amber-950/50 dark:text-amber-400 border border-amber-200 dark:border-amber-900">
                  {backendError} (Ensure backend server is running on localhost:8000)
                </div>
              )}
              {backendUser && (
                <div className="rounded-md bg-emerald-50 p-3 text-xs text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-900">
                  Backend successfully validated JWT! User ID: {backendUser.id}
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
