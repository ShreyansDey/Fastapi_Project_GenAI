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
import { Send, Loader2 } from 'lucide-react';
import { api, type ChatMessageRecord } from '@/lib/api';
import { env } from '@/lib/env';
import { supabase } from '@/lib/supabase';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { cn } from '@/lib/utils';

interface ChatWindowProps {
  threadId: string;
  onMessageSent?: () => void;
}

interface MessageItem {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
}

export function ChatWindow({ threadId, onMessageSent }: ChatWindowProps) {
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState('');
  const [isLoadingHistory, setIsLoadingHistory] = useState(true);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isStreaming) return;

    setError(null);
    const userMsg: MessageItem = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: trimmed,
    };
    const assistantMsgId = `assistant-${Date.now()}`;
    const assistantMsg: MessageItem = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
    };

    const nextMessages = [...messages, userMsg];
    setMessages([...nextMessages, assistantMsg]);
    setInput('');
    setIsStreaming(true);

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
            thread_id: threadId,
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
          if (line.startsWith('0:')) {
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

  if (isLoadingHistory) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-neutral-400" />
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col h-full overflow-hidden">
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center text-center">
            <div className="max-w-md space-y-2">
              <h2 className="text-lg font-semibold text-neutral-900 dark:text-neutral-100">
                Ask about SEC 10-K Filings
              </h2>
              <p className="text-sm text-neutral-500">
                Send a message below to test the end-to-end streaming chat pipeline.
              </p>
            </div>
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
              <div
                className={cn(
                  'max-w-[75%] rounded-lg px-4 py-2.5 text-sm whitespace-pre-wrap',
                  msg.role === 'user'
                    ? 'bg-neutral-900 text-neutral-50 dark:bg-neutral-100 dark:text-neutral-900'
                    : 'bg-neutral-100 text-neutral-900 dark:bg-neutral-800 dark:text-neutral-100'
                )}
              >
                {msg.content || (isStreaming ? '...' : '')}
              </div>
            </div>
          ))
        )}
        {isStreaming && (
          <div className="flex items-center gap-2 text-xs text-neutral-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            <span>Streaming response...</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {error && (
        <div className="mx-6 mb-2 rounded-md bg-red-50 px-3 py-2 text-xs text-red-600 border border-red-200 dark:bg-red-950/50 dark:text-red-400 dark:border-red-900">
          {error}
        </div>
      )}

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
        </div>
      </form>
    </div>
  );
}
