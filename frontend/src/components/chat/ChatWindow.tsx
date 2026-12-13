/**
 * Streaming Chat Window
 *
 * Layman summary:
 *   Displays the conversation messages, lets the user type a new question,
 *   and streams the AI assistant's answer word-by-word as it arrives.
 *
 * Technical details:
 *   Loads initial history via `api.getThreadMessages(threadId)`, posts new
 *   messages to `POST /chat/stream` with the Supabase Bearer JWT, and parses
 *   Vercel AI SDK Data Stream Protocol (`0:"<token>"\n`) chunks via
 *   `ReadableStream`.
 */

import React, { useEffect, useRef, useState } from 'react';
import { Send, Loader2, ArrowUp, ChevronDown, Columns2 } from 'lucide-react';
import { api, type ChatMessageRecord, type CitationRecord } from '@/lib/api';
import { CitationBadge } from '@/components/CitationBadge';
import { SourceDrawer } from '@/components/SourceDrawer';
import { FormattedMessage } from '@/components/chat/FormattedMessage';
import { ComparisonModal } from '@/components/chat/ComparisonModal';
import { env } from '@/lib/env';
import { supabase } from '@/lib/supabase';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';

interface ChatWindowProps {
  threadId?: string | null;
  onMessageSent?: () => void;
  onEnsureThread?: () => Promise<string>;
}

interface MessageItem {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  citations?: CitationRecord[];
  createdAt?: string;
}

function formatMessageTime(iso?: string): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
}

export function ChatWindow({ threadId, onMessageSent, onEnsureThread }: ChatWindowProps) {
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState('');
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingStatus, setStreamingStatus] = useState('Streaming response...');
  const [error, setError] = useState<string | null>(null);
  const [selectedCitation, setSelectedCitation] = useState<CitationRecord | null>(null);
  const [compareOpen, setCompareOpen] = useState(false);
  const [selectedCompany, setSelectedCompany] = useState('NVIDIA');
  const [selectedFiling, setSelectedFiling] = useState('10-K');
  const [selectedYear, setSelectedYear] = useState('FY2025');
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void handleSendMessage();
  };

  useEffect(() => {
    if (!threadId) return;
    let active = true;

    // eslint-disable-next-line react-hooks/set-state-in-effect
    setIsLoadingHistory(true);
    setError(null);

    api
      .getThreadMessages(threadId)
      .then((records: ChatMessageRecord[]) => {
        if (!active) return;
        setMessages(
          records.map((r) => ({
            id: r.id,
            role: r.role,
            content: r.content,
            citations: r.citations,
            createdAt: r.created_at,
          }))
        );
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(
          err instanceof Error ? err.message : 'Failed to load chat history'
        );
      })
      .finally(() => {
        if (active) setIsLoadingHistory(false);
      });

    return () => {
      active = false;
    };
  }, [threadId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const refreshHistory = async (targetThreadId: string) => {
    try {
      const records = await api.getThreadMessages(targetThreadId);
      setMessages(
        records.map((r) => ({
          id: r.id,
          role: r.role,
          content: r.content,
          citations: r.citations,
          createdAt: r.created_at,
        }))
      );
    } catch {
      // ignore
    }
  };

  const handleSendMessage = async (rawPrompt?: string) => {
    const textToSend = (rawPrompt ?? input).trim();
    if (!textToSend || isStreaming) return;

    setError(null);

    let activeThreadId = threadId;
    if (!activeThreadId) {
      if (!onEnsureThread) return;
      try {
        activeThreadId = await onEnsureThread();
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Could not initialize conversation');
        return;
      }
    }

    const nowIso = new Date().toISOString();
    const userMsg: MessageItem = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: textToSend,
      createdAt: nowIso,
    };
    const assistantMsgId = `assistant-${Date.now()}`;
    const assistantMsg: MessageItem = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      createdAt: nowIso,
    };

    const nextMessages = [...messages, userMsg];
    setMessages([...nextMessages, assistantMsg]);
    setInput('');
    setIsStreaming(true);
    setStreamingStatus('Thinking...');

    try {
      const { session } = (await supabase.auth.getSession()).data;
      const token = session?.access_token;

      const response = await fetch(
        `${env.API_BASE_URL.replace(/\/$/, '')}/chat/stream`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            thread_id: activeThreadId,
            messages: nextMessages.map((m) => ({
              role: m.role,
              content: m.content,
            })),
          }),
        }
      );

      if (!response.ok) {
        let detail = response.statusText;
        try {
          const errJson = await response.json();
          if (errJson?.detail) detail = String(errJson.detail);
        } catch {
          // ignore
        }
        throw new Error(detail);
      }

      if (!response.body) {
        throw new Error('Streaming response body is empty');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (line.startsWith('2:')) {
            try {
              const items = JSON.parse(line.slice(2)) as Array<{ type?: string; step?: string }>;
              const statusItem = items.find((item) => item.type === 'status' && item.step);
              if (statusItem?.step) {
                setStreamingStatus(statusItem.step);
              }
            } catch {
              // ignore
            }
          } else if (line.startsWith('0:')) {
            try {
              const tokenText = JSON.parse(line.slice(2)) as string;
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantMsgId
                    ? { ...m, content: m.content + tokenText }
                    : m
                )
              );
            } catch {
              // ignore malformed chunk
            }
          }
        }
      }

      onMessageSent?.();
      if (activeThreadId) {
        void refreshHistory(activeThreadId);
      }
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to stream response'
      );
      setMessages((prev) =>
        prev.filter((m) => !(m.id === assistantMsgId && m.content === ''))
      );
    } finally {
      setIsStreaming(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      void handleSendMessage();
    }
  };

  if (isLoadingHistory) {
    return (
      <div className="flex flex-1 items-center justify-center bg-[#FAF9F6]">
        <Loader2 className="h-6 w-6 animate-spin text-stone-400" />
      </div>
    );
  }

  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-1 flex-col h-full min-w-0 overflow-hidden bg-[#FAF9F6]">
      <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-8 lg:px-12">
        {isEmpty ? (
          <div className="mx-auto flex h-full max-w-3xl flex-col justify-center py-6">
            <div className="space-y-2 mb-6 sm:mb-8">
              <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#9a6a2f]">
                SEC 10-K ASSISTANT
              </p>
              <h2 className="font-serif text-3xl sm:text-4xl lg:text-[42px] font-normal leading-tight tracking-tight text-stone-900">
                What would you like to know about a filing?
              </h2>
              <p className="text-xs sm:text-sm text-stone-600 max-w-xl">
                Ask about risk factors, segments, competition or financial disclosures. Every answer points back to the section and page it came from.
              </p>
            </div>

            {/* Empty-state Composer Card */}
            <div className="rounded-2xl border border-stone-200/90 bg-white p-3.5 sm:p-4 shadow-sm shadow-stone-200/40">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question about a 10-K, e.g. 'What are the key risk factors for NVIDIA?'"
                rows={3}
                disabled={isStreaming}
                className="w-full resize-none border-0 bg-transparent p-1 text-sm text-stone-900 placeholder:text-stone-400 focus:outline-none focus:ring-0 leading-relaxed"
              />

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-stone-100">
                <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 text-xs">
                  <label className="inline-flex items-center gap-1 rounded-full border border-stone-200 bg-stone-50/70 px-2.5 py-1 text-stone-700 cursor-pointer hover:bg-stone-100">
                    <span className="text-stone-400">Company</span>
                    <span className="font-medium">{selectedCompany}</span>
                    <select
                      value={selectedCompany}
                      onChange={(e) => setSelectedCompany(e.target.value)}
                      className="sr-only"
                    >
                      <option className="bg-white text-stone-900" value="NVIDIA">NVIDIA</option>
                      <option className="bg-white text-stone-900" value="Apple">Apple</option>
                      <option className="bg-white text-stone-900" value="Microsoft">Microsoft</option>
                      <option className="bg-white text-stone-900" value="Amazon">Amazon</option>
                      <option className="bg-white text-stone-900" value="Alphabet">Alphabet</option>
                    </select>
                    <ChevronDown className="h-3 w-3 text-stone-400" />
                  </label>

                  <label className="inline-flex items-center gap-1 rounded-full border border-stone-200 bg-stone-50/70 px-2.5 py-1 text-stone-700 cursor-pointer hover:bg-stone-100">
                    <span className="text-stone-400">Filing</span>
                    <span className="font-medium">{selectedFiling}</span>
                    <select
                      value={selectedFiling}
                      onChange={(e) => setSelectedFiling(e.target.value)}
                      className="sr-only"
                    >
                      <option className="bg-white text-stone-900" value="10-K">10-K</option>
                      <option className="bg-white text-stone-900" value="10-Q">10-Q</option>
                    </select>
                    <ChevronDown className="h-3 w-3 text-stone-400" />
                  </label>

                  <label className="inline-flex items-center gap-1 rounded-full border border-stone-200 bg-stone-50/70 px-2.5 py-1 text-stone-700 cursor-pointer hover:bg-stone-100">
                    <span className="text-stone-400">Year</span>
                    <span className="font-medium">{selectedYear}</span>
                    <select
                      value={selectedYear}
                      onChange={(e) => setSelectedYear(e.target.value)}
                      className="sr-only"
                    >
                      <option className="bg-white text-stone-900" value="FY2025">FY2025</option>
                      <option className="bg-white text-stone-900" value="FY2024">FY2024</option>
                      <option className="bg-white text-stone-900" value="FY2023">FY2023</option>
                      <option className="bg-white text-stone-900" value="FY2022">FY2022</option>
                      <option className="bg-white text-stone-900" value="FY2021">FY2021</option>
                    </select>
                    <ChevronDown className="h-3 w-3 text-stone-400" />
                  </label>
                </div>

                <button
                  type="button"
                  onClick={() => void handleSendMessage()}
                  disabled={isStreaming || !input.trim()}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-stone-900 text-white transition hover:bg-stone-800 disabled:opacity-30 disabled:cursor-not-allowed ml-auto"
                  aria-label="Send prompt"
                >
                  <ArrowUp className="h-4 w-4" />
                </button>
              </div>
            </div>

            {/* 4 Interactive Starter Prompt Cards */}
            <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {[
                {
                  title: 'Summarise risk factors',
                  desc: 'The main risks the company reports, grouped by theme.',
                  prompt: `What are ${selectedCompany}'s key risk factors and Data Center demand drivers?`,
                },
                {
                  title: 'Compare two years',
                  desc: 'What changed in the business description or risks.',
                  prompt: `Across ${selectedCompany}'s 10-Ks, what major changes were reported in business strategy and risks?`,
                },
                {
                  title: 'Segment performance',
                  desc: 'Revenue and operating results by reportable segment.',
                  prompt: `How did ${selectedCompany}'s revenue and operating margins perform across its primary business segments?`,
                },
                {
                  title: 'Find a disclosure',
                  desc: 'Locate where a topic is discussed, with page references.',
                  prompt: `Locate disclosures regarding AI investments, capital expenditure, and future commitments in ${selectedCompany}'s ${selectedFiling}.`,
                },
              ].map((item) => (
                <button
                  key={item.title}
                  type="button"
                  onClick={() => {
                    setInput(item.prompt);
                    textareaRef.current?.focus();
                  }}
                  className="group rounded-xl border border-stone-200/80 bg-white p-3.5 text-left transition hover:border-stone-400 hover:shadow-xs"
                >
                  <p className="text-xs font-semibold text-stone-900 group-hover:text-stone-950">
                    {item.title}
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-stone-500">
                    {item.desc}
                  </p>
                </button>
              ))}
            </div>

            <p className="mt-8 text-center text-[11px] text-stone-400">
              Answers cite the filing section and page. Verify against the source before relying on them. (Sample content)
            </p>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={cn(
                'flex w-full',
                msg.role === 'user' ? 'justify-end' : 'justify-start'
              )}
            >
              <div className="max-w-2xl space-y-3">
                <div
                  className={cn(
                    'rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap',
                    msg.role === 'user'
                      ? 'bg-[#EFECE6] text-stone-900'
                      : 'text-stone-800 leading-relaxed'
                  )}
                >
                  {msg.role === 'assistant' && msg.content ? (
                    <FormattedMessage content={msg.content} />
                  ) : (
                    msg.content || (isStreaming ? '...' : '')
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="flex items-center justify-end gap-3">
                    {msg.createdAt && (
                      <span className="text-[11px] text-stone-400">
                        {formatMessageTime(msg.createdAt)}
                      </span>
                    )}
                    {!isStreaming && (
                      <button
                        type="button"
                        onClick={() => setInput(msg.content)}
                        className="text-[11px] text-stone-400 hover:text-stone-700"
                      >
                        Re-ask
                      </button>
                    )}
                  </div>
                )}
                {msg.role === 'assistant' && msg.content && msg.createdAt && (
                  <div className="flex items-center justify-start px-1">
                    <span className="text-[11px] text-stone-400">
                      {formatMessageTime(msg.createdAt)}
                    </span>
                  </div>
                )}
                {msg.role === 'assistant' && msg.citations && msg.citations.length > 0 && (
                  <div className="space-y-1.5 pt-1">
                    <p className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">
                      Sources
                    </p>
                    <div className="space-y-1.5">
                      {msg.citations.map((cit, idx) => (
                        <CitationBadge
                          key={cit.id}
                          citation={cit}
                          index={idx}
                          onSelect={setSelectedCitation}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {isStreaming && (
          <div className="flex items-center gap-2 text-xs text-neutral-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            <span>{streamingStatus}</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {error && (
        <div className="mx-6 mb-2 rounded-md bg-red-50 px-3 py-2 text-xs text-red-600 border border-red-200 dark:bg-red-950/50 dark:text-red-400 dark:border-red-900">
          {error}
        </div>
      )}

      {messages.length > 0 && (
        <form
          onSubmit={handleSubmit}
          className="border-t border-neutral-200 p-4 dark:border-neutral-800"
        >
          <div className="mx-auto flex max-w-3xl gap-2">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about AAPL, MSFT, NVDA, AMZN, or GOOGL..."
              disabled={isStreaming}
              className="flex-1"
            />
            <Button type="submit" disabled={isStreaming || !input.trim()} size="icon">
              <Send className="h-4 w-4" />
            </Button>
            <Button
              type="button"
              variant="outline"
              size="icon"
              title="Compare companies side-by-side"
              onClick={() => setCompareOpen(true)}
            >
              <Columns2 className="h-4 w-4" />
            </Button>
          </div>
        </form>
      )}
      <SourceDrawer
        citation={selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
      <ComparisonModal
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        threadId={threadId}
        onEnsureThread={onEnsureThread}
      />
    </div>
  );
}
