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

import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Plus, Trash2, LogOut, Command, Search, X } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { type ChatThread } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

interface ThreadSidebarProps {
  threads: ChatThread[];
  onCreateThread: () => Promise<string | void>;
  onDeleteThread: (threadId: string) => Promise<void>;
  isCreating?: boolean;
  isOpen?: boolean;
  onClose?: () => void;
}

function groupThreadsByDate(threads: ChatThread[]) {
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const sevenDaysAgo = startOfToday - 7 * 24 * 60 * 60 * 1000;

  const today: ChatThread[] = [];
  const previous7Days: ChatThread[] = [];
  const older: ChatThread[] = [];

  for (const t of threads) {
    const ts = new Date(t.updated_at).getTime();
    if (ts >= startOfToday) today.push(t);
    else if (ts >= sevenDaysAgo) previous7Days.push(t);
    else older.push(t);
  }
  return [
    { label: 'Today', items: today },
    { label: 'Previous 7 Days', items: previous7Days },
    { label: 'Older', items: older },
  ].filter((g) => g.items.length > 0);
}

export function ThreadSidebar({
  threads,
  onCreateThread,
  onDeleteThread,
  isCreating = false,
  isOpen = false,
  onClose,
}: ThreadSidebarProps) {
  const { threadId } = useParams<{ threadId: string }>();
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [search, setSearch] = useState('');

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (!isCreating) {
          onCreateThread();
          onClose?.();
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isCreating, onCreateThread, onClose]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return q ? threads.filter((t) => t.title.toLowerCase().includes(q)) : threads;
  }, [threads, search]);

  const groups = useMemo(() => groupThreadsByDate(filtered), [filtered]);

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  const userInitials = user?.email ? user.email.substring(0, 2).toUpperCase() : 'AN';
  const userName = user?.email ? user.email.split('@')[0] : 'Analyst';

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex h-dvh w-72 flex-col bg-[#0c101d] text-slate-200 border-r border-slate-800/80 select-none transition-transform duration-200 md:static md:w-64 lg:w-72 md:translate-x-0 shrink-0',
          isOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="p-4 border-b border-slate-800/80 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3 min-w-0">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-xs font-bold text-white border border-slate-700 shadow-sm">
                D
              </div>
              <div className="min-w-0">
                <h1 className="text-sm font-semibold tracking-tight text-white truncate">
                  Driftwood Copilot
                </h1>
                <p className="text-[11px] text-slate-400 truncate">SEC 10-K Assistant</p>
              </div>
            </div>
            {onClose && (
              <button
                type="button"
                onClick={onClose}
                aria-label="Close sidebar"
                className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 md:hidden"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          <Button
            onClick={() => {
              onCreateThread();
              onClose?.();
            }}
            disabled={isCreating}
            className="w-full justify-between bg-slate-800/80 text-slate-200 hover:bg-slate-800 hover:text-white border border-slate-700/60 rounded-xl shadow-sm h-9 px-3 font-normal text-xs"
          >
            <span className="flex items-center gap-2">
              <Plus className="h-4 w-4 text-slate-400" />
              {isCreating ? 'Creating...' : 'New chat'}
            </span>
            <kbd className="hidden sm:inline-flex items-center gap-0.5 rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-mono text-slate-400 border border-slate-700">
              <Command className="h-3 w-3" />K
            </kbd>
          </Button>

          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search chats"
              className="h-8 w-full rounded-lg border border-slate-800 bg-slate-900/70 pl-8 pr-3 text-xs text-slate-200 placeholder:text-slate-500 focus:border-slate-700 focus:outline-none"
            />
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-5">
          {groups.length === 0 ? (
            <p className="px-3 py-2 text-xs text-slate-500">
              {search ? 'No matching chats' : 'No chats yet'}
            </p>
          ) : (
            groups.map((group) => (
              <div key={group.label}>
                <div className="px-3 mb-1.5 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
                  {group.label}
                </div>
                <div className="space-y-0.5">
                  {group.items.map((thread) => {
                    const isActive = thread.id === threadId;
                    return (
                      <div
                        key={thread.id}
                        className={cn(
                          'group flex items-center justify-between rounded-xl px-3 py-2 text-xs transition-colors',
                          isActive
                            ? 'bg-slate-800 text-white font-medium border border-slate-700'
                            : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200'
                        )}
                      >
                        <Link
                          to={`/chat/${thread.id}`}
                          onClick={onClose}
                          className="flex-1 truncate pr-2"
                        >
                          {thread.title}
                        </Link>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            onDeleteThread(thread.id);
                          }}
                          className="opacity-100 md:opacity-0 md:group-hover:opacity-100 p-1 text-slate-400 hover:text-red-400 transition-opacity shrink-0"
                          title="Delete thread"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </nav>

        <div className="p-3 border-t border-slate-800/80 bg-[#090c17]">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-800 text-xs font-bold text-white border border-slate-700">
                {userInitials}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-medium text-white capitalize truncate">{userName}</p>
                <p className="text-[10px] text-slate-400 truncate">
                  {user?.email ?? 'analyst@driftwood.com'}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors shrink-0"
              title="Sign Out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
