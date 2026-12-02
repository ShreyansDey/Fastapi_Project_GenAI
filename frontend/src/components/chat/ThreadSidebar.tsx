/**
 * Conversation Thread Sidebar
 *
 * Layman summary:
 *   The left-hand panel showing all past conversations, a "New Chat" button,
 *   delete icons on hover, and the logged-in user's email with a Sign Out button.
 *
 * Technical details:
 *   Renders `ChatThread[]` links to `/chat/:threadId`, highlights the active
 *   route via `useParams()`, and triggers `onCreateThread` / `onDeleteThread`.
 */

import { Link, useNavigate, useParams } from 'react-router-dom';
import { MessageSquare, Plus, Trash2, LogOut } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { type ChatThread } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface ThreadSidebarProps {
  threads: ChatThread[];
  onCreateThread: () => Promise<void>;
  onDeleteThread: (threadId: string) => Promise<void>;
  isCreating?: boolean;
}

export function ThreadSidebar({
  threads,
  onCreateThread,
  onDeleteThread,
  isCreating = false,
}: ThreadSidebarProps) {
  const { threadId } = useParams<{ threadId: string }>();
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  return (
    <aside className="flex h-full w-64 flex-col border-r border-neutral-200 bg-neutral-50 dark:border-neutral-800 dark:bg-neutral-950">
      <div className="p-4 border-b border-neutral-200 dark:border-neutral-800">
        <div className="mb-3">
          <h1 className="text-sm font-bold tracking-tight text-neutral-900 dark:text-neutral-100">
            Driftwood Copilot
          </h1>
          <p className="text-xs text-neutral-500">SEC 10-K Assistant</p>
        </div>
        <Button
          onClick={onCreateThread}
          disabled={isCreating}
          className="w-full justify-start gap-2"
          size="sm"
        >
          <Plus className="h-4 w-4" />
          {isCreating ? 'Creating...' : 'New Chat'}
        </Button>
      </div>

      <nav className="flex-1 overflow-y-auto p-2 space-y-1">
        {threads.length === 0 ? (
          <p className="px-3 py-4 text-xs text-neutral-500 text-center">
            No conversations yet. Start a new chat!
          </p>
        ) : (
          threads.map((thread) => {
            const isActive = thread.id === threadId;
            return (
              <div
                key={thread.id}
                className={cn(
                  'group flex items-center justify-between rounded-md px-2.5 py-2 text-sm transition-colors',
                  isActive
                    ? 'bg-neutral-200 text-neutral-900 font-medium dark:bg-neutral-800 dark:text-neutral-100'
                    : 'text-neutral-600 hover:bg-neutral-100 dark:text-neutral-400 dark:hover:bg-neutral-900'
                )}
              >
                <Link
                  to={`/chat/${thread.id}`}
                  className="flex flex-1 items-center gap-2 truncate"
                >
                  <MessageSquare className="h-4 w-4 shrink-0 text-neutral-400" />
                  <span className="truncate">{thread.title}</span>
                </Link>
                <button
                  type="button"
                  onClick={(e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    onDeleteThread(thread.id);
                  }}
                  className="opacity-0 group-hover:opacity-100 p-1 text-neutral-400 hover:text-red-500 transition-opacity"
                  title="Delete thread"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })
        )}
      </nav>

      <div className="border-t border-neutral-200 p-3 dark:border-neutral-800">
        <div className="flex items-center justify-between gap-2">
          <span className="truncate text-xs text-neutral-500 font-mono">
            {user?.email}
          </span>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleSignOut}
            title="Sign Out"
            className="h-8 w-8 p-0 shrink-0"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </aside>
  );
}
