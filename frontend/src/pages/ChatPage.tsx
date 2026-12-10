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

import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { api, type ChatThread } from '@/lib/api';
import { ThreadSidebar } from '@/components/chat/ThreadSidebar';
import { ChatWindow } from '@/components/chat/ChatWindow';

export function ChatPage() {
  const { threadId } = useParams<{ threadId: string }>();
  const navigate = useNavigate();
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [isCreating, setIsCreating] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .listThreads()
      .then((data) => {
        if (active) setThreads(data);
      })
      .catch(() => {
        // Handled silently
      });
    return () => {
      active = false;
    };
  }, []);

  const loadThreads = async () => {
    try {
      const data = await api.listThreads();
      setThreads(data);
    } catch {
      // Handled silently
    }
  };

  const handleCreateThread = async (): Promise<string> => {
    setIsCreating(true);
    try {
      const created = await api.createThread('New conversation');
      setThreads((prev) => [created, ...prev]);
      navigate(`/chat/${created.id}`);
      return created.id;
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

  const activeThread = threads.find((t) => t.id === threadId);
  const threadTitle = activeThread ? activeThread.title : 'New conversation';

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-[#FAF9F6]">
      <ThreadSidebar
        threads={threads}
        onCreateThread={handleCreateThread}
        onDeleteThread={handleDeleteThread}
        isCreating={isCreating}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="flex min-w-0 flex-1 flex-col h-full overflow-hidden">
        <header className="flex h-13 items-center justify-between border-b border-stone-200/80 bg-[#FAF9F6] px-4 sm:px-6 select-none shrink-0">
          <div className="flex items-center gap-2 text-xs text-stone-500 font-medium min-w-0 truncate">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="mr-1 rounded-md p-1.5 text-stone-600 hover:bg-stone-200/60 md:hidden shrink-0"
              aria-label="Open sidebar"
            >
              <Menu className="h-4 w-4" />
            </button>
            <span className="text-stone-900 font-semibold shrink-0">
              Driftwood Document Copilot
            </span>
            <span className="text-stone-300 shrink-0">/</span>
            <span className="text-stone-500 truncate">{threadTitle}</span>
          </div>
        </header>

        <ChatWindow
          key={threadId ?? 'empty'}
          threadId={threadId}
          onMessageSent={loadThreads}
          onEnsureThread={async () => {
            const newId = await handleCreateThread();
            return newId;
          }}
        />
      </main>
    </div>
  );
}
