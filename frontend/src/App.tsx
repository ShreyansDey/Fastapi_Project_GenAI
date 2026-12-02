/**
 * Root Application Router
 *
 * Layman summary:
 *   Maps browser URLs (`/login`, `/signup`, `/`, `/chat/:threadId`) to the
 *   right page and wraps the app in the authentication provider.
 *
 * Technical details:
 *   Configures `BrowserRouter`, `AuthProvider`, and `ProtectedRoute` guards
 *   for `/` and `/chat/:threadId`, redirecting unknown paths to `/`.
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from '@/context/AuthContext';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { SignInPage } from '@/pages/SignInPage';
import { SignUpPage } from '@/pages/SignUpPage';
import { ChatPage } from '@/pages/ChatPage';

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<SignInPage />} />
          <Route path="/signup" element={<SignUpPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/chat/:threadId"
            element={
              <ProtectedRoute>
                <ChatPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
