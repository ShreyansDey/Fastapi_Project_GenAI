/**
 * Main Chat Workspace Page
 *
 * Layman summary:
 *   Combines the left conversation sidebar with the main chat window (or a
 *   welcome screen when no conversation is selected yet).
 *
 * Technical details:
 *   Fetches `api.listThreads()`, manages thread creation/deletion state,
 *   and synchronizes the active `threadId` URL parameter with `ChatWindow`.
 */

import { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { MessageSquarePlus } from 'lucide-react';
import { api, type ChatThread } from '@/lib/api';
import { ThreadSidebar } from '@/components/chat/ThreadSidebar';
import { ChatWindow } from '@/components/chat/ChatWindow';
import { Button } from '@/components/ui/button';

export function ChatPage() {
  const { threadId } = useParams<{ threadId: string }>();
  const navigate = useNavigate();
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [isCreating, setIsCreating] = useState(false);

  const loadThreads = useCallback(async () => {
    try {
      const data = await api.listThreads();
      setThreads(data);
    } catch {
      // Handled silently or by individual views
    }
  }, []);

  useEffect(() => {
    loadThreads();
  }, [loadThreads]);

  const handleCreateThread = async () => {
    setIsCreating(true);
    try {
      const created = await api.createThread('New Chat');
      setThreads((prev) => [created, ...prev]);
      navigate(`/chat/${created.id}`);
    } finally {
      setIsCreating(false);
    }
  };

  const handleDeleteThread = async (idToDelete: string) => {
    await api.deleteThread(idToDelete);
    setThreads((prev) => prev.filter((t) => t.id !== idToDelete));
    if (threadId === idToDelete) {
      navigate('/');
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-white dark:bg-neutral-900">
      <ThreadSidebar
        threads={threads}
        onCreateThread={handleCreateThread}
        onDeleteThread={handleDeleteThread}
        isCreating={isCreating}
      />

      <main className="flex flex-1 flex-col h-full overflow-hidden">
        {threadId ? (
          <ChatWindow threadId={threadId} onMessageSent={loadThreads} />
        ) : (
          <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
            <div className="max-w-md space-y-4">
              <h2 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
                Driftwood Document Copilot
              </h2>
              <p className="text-sm text-neutral-500">
                Select a conversation from the sidebar or start a new chat to begin.
              </p>
              <Button onClick={handleCreateThread} disabled={isCreating} className="gap-2">
                <MessageSquarePlus className="h-4 w-4" />
                {isCreating ? 'Creating...' : 'Start New Chat'}
              </Button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
