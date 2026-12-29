"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { MenuIcon, PlusIcon, SendIcon } from "lucide-react";

import { ChatActivityList } from "@/components/chat/activity";
import { ChatSidebar } from "@/components/chat/sidebar";
import { ChatWidgets } from "@/components/chat/widgets";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { Textarea } from "@/components/ui/textarea";
import { parseSseEvents } from "@/lib/chat-stream";
import {
  clearConversationId,
  getConversationId,
  resetConversationId,
} from "@/lib/conversation";
import { initials } from "@/lib/format";
import type {
  ChatActivity,
  ChatMessage,
  ChatStreamEvent,
  Overview,
  PendingAction,
} from "@/lib/types";
import { MarkdownMessage } from "./markdown-message";

const STARTER: ChatMessage = {
  id: "welcome",
  role: "assistant",
  content:
    "Hi, I am your banking assistant. Ask about balances, transactions, beneficiaries, or transfers.",
  suggestions: [
    "Show my balances",
    "Recent transactions",
    "List beneficiaries",
    "Who am I?",
  ],
};

function uid() {
  return crypto.randomUUID();
}

type LiveWork = {
  status: ChatActivity | null;
  tools: ChatActivity[];
};

function visibleActivity(live: LiveWork): ChatActivity[] {
  if (live.tools.length) {
    return live.tools;
  }
  return live.status ? [live.status] : [];
}

function applyLiveEvent(live: LiveWork, event: ChatStreamEvent): LiveWork {
  if (event.type === "status") {
    return {
      ...live,
      status: {
        id: uid(),
        kind: "status",
        label: event.label || "Working",
      },
    };
  }
  if (event.type === "route") {
    const routes = event.routes?.filter(Boolean) ?? [];
    return {
      ...live,
      status: {
        id: uid(),
        kind: "route",
        label: routes.length ? `Selected: ${routes.join(", ")}` : "Selected a specialist",
      },
    };
  }
  if (event.type === "tool_start") {
    const tool = event.tool || "unknown";
    return {
      ...live,
      tools: [
        ...live.tools,
        {
          id: uid(),
          kind: "tool",
          label: `Calling tool: ${tool}`,
        },
      ],
    };
  }
  if (event.type === "tool_end") {
    const tool = event.tool || "unknown";
    const index = live.tools.findIndex(
      (item) => item.label === `Calling tool: ${tool}`,
    );
    if (index === -1) {
      return live;
    }
    return {
      ...live,
      tools: live.tools.filter((_, itemIndex) => itemIndex !== index),
    };
  }
  return live;
}

export function ChatApp() {
  const router = useRouter();
  const [overview, setOverview] = useState<Overview | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(true);
  const [messages, setMessages] = useState<ChatMessage[]>([STARTER]);
  const [pending, setPending] = useState<PendingAction | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const viewportRef = useRef<HTMLDivElement>(null);
  const conversationIdRef = useRef<string | null>(null);

  function conversationId() {
    if (!conversationIdRef.current) {
      conversationIdRef.current = getConversationId();
    }
    return conversationIdRef.current;
  }

  async function loadOverview() {
    const response = await fetch("/api/overview");
    if (response.status === 401) {
      router.replace("/login");
      return;
    }
    if (!response.ok) {
      return;
    }
    setOverview((await response.json()) as Overview);
    setOverviewLoading(false);
  }

  useEffect(() => {
    void loadOverview();
    // Initial overview load for the signed-in customer.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) {
      return;
    }
    viewport.scrollTo({ top: viewport.scrollHeight, behavior: "smooth" });
  }, [messages, sending]);

  function updateMessage(id: string, patch: Partial<ChatMessage>) {
    setMessages((current) =>
      current.map((message) =>
        message.id === id ? { ...message, ...patch } : message,
      ),
    );
  }

  async function sendMessage(raw: string) {
    const message = raw.trim();
    if (!message || sending) {
      return;
    }

    const assistantId = uid();
    setInput("");
    setSending(true);
    setMessages((current) => [
      ...current,
      { id: uid(), role: "user", content: message },
      {
        id: assistantId,
        role: "assistant",
        content: "",
        activity: [],
        streaming: true,
      },
    ]);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message,
          pending,
          conversation_id: conversationId(),
        }),
      });
      if (response.status === 401) {
        router.replace("/login");
        return;
      }
      if (!response.ok) {
        let detail = "The assistant could not complete that request.";
        try {
          const payload = (await response.json()) as { detail?: string };
          if (payload.detail) {
            detail = payload.detail;
          }
        } catch {
          // Keep the fallback error message.
        }
        updateMessage(assistantId, {
          content: detail,
          streaming: false,
        });
        return;
      }
      if (!response.body) {
        updateMessage(assistantId, {
          content: "The assistant returned an empty stream.",
          streaming: false,
        });
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let reply = "";
      let nextPending: PendingAction | null = pending;
      let live: LiveWork = { status: null, tools: [] };
      let streamError: string | null = null;

      while (true) {
        const { value, done } = await reader.read();
        if (done) {
          break;
        }
        buffer += decoder.decode(value, { stream: true });
        const parsed = parseSseEvents(buffer);
        buffer = parsed.rest;

        for (const event of parsed.events) {
          live = applyLiveEvent(live, event);
          if (event.type === "token" && event.text) {
            reply += event.text;
          }
          if (event.type === "final") {
            reply = event.reply || reply;
            nextPending = event.pending ?? null;
          }
          if (event.type === "error") {
            streamError =
              event.detail || "The assistant could not complete that request.";
          }
          const replyReady = Boolean(streamError || reply);
          updateMessage(assistantId, {
            content: streamError || reply,
            activity: replyReady ? [] : visibleActivity(live),
            streaming: true,
          });
        }

        if (parsed.done) {
          break;
        }
      }

      setPending(nextPending);
      updateMessage(assistantId, {
        content:
          streamError ||
          reply ||
          "The assistant could not complete that request.",
        activity: [],
        streaming: false,
        widgets: nextPending
          ? [{ type: "confirm", pending: nextPending }]
          : undefined,
      });

      if (
        /\b(confirm|yes)\b/i.test(message) ||
        /transfer|beneficiar/i.test(message)
      ) {
        void loadOverview();
      }
    } catch {
      updateMessage(assistantId, {
        content: "I could not reach the banking assistant. Try again.",
        streaming: false,
      });
    } finally {
      setSending(false);
    }
  }

  function startNewChat() {
    if (sending) {
      return;
    }
    conversationIdRef.current = resetConversationId();
    setMessages([STARTER]);
    setPending(null);
    setInput("");
  }

  async function logout() {
    clearConversationId();
    conversationIdRef.current = null;
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void sendMessage(input);
  }

  const sidebarProps = {
    overview,
    loading: overviewLoading,
    onPrompt: (message: string) => {
      setMenuOpen(false);
      void sendMessage(message);
    },
    onLogout: () => void logout(),
  };

  return (
    <div className="flex h-dvh overflow-hidden bg-background">
      <aside className="hidden h-full min-h-0 w-80 shrink-0 overflow-hidden border-r md:block">
        <ChatSidebar {...sidebarProps} />
      </aside>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <header className="flex shrink-0 items-center gap-3 border-b px-4 py-3">
          <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
            <SheetTrigger
              render={
                <Button variant="ghost" size="icon" className="md:hidden" />
              }
            >
              <MenuIcon />
              <span className="sr-only">Open accounts</span>
            </SheetTrigger>
            <SheetContent side="left" className="w-80 p-0" showCloseButton={false}>
              <SheetHeader className="sr-only">
                <SheetTitle>Accounts</SheetTitle>
              </SheetHeader>
              <ChatSidebar {...sidebarProps} />
            </SheetContent>
          </Sheet>
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-sm font-semibold">Chat with banking</h1>
            <p className="truncate text-xs text-muted-foreground">
              Live agent status, tool calls, and streamed replies from the
              banking assistant.
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={startNewChat}
            disabled={sending}
          >
            <PlusIcon />
            New chat
          </Button>
        </header>

        <ScrollArea viewportRef={viewportRef} className="min-h-0 flex-1">
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-6">
            {messages.map((message, index) => (
              <div
                key={message.id}
                className={`flex gap-3 ${message.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {message.role === "assistant" ? (
                  <Avatar size="sm">
                    <AvatarFallback>AI</AvatarFallback>
                  </Avatar>
                ) : null}
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                    message.role === "user"
                      ? "bg-primary text-primary-foreground"
                      : "bg-muted"
                  }`}
                >
                  {message.streaming && !message.content && message.activity?.length ? (
                    <ChatActivityList
                      activity={message.activity}
                      streaming={message.streaming}
                    />
                  ) : null}
                  {message.role === "assistant" ? (
                    message.content ? (
                      <MarkdownMessage content={message.content} />
                    ) : message.streaming ? (
                      <p className="text-muted-foreground">Working...</p>
                    ) : null
                  ) : (
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  )}

                  {message.widgets ? (
                    <ChatWidgets
                      widgets={message.widgets}
                      confirmEnabled={
                        Boolean(pending) && index === messages.length - 1
                      }
                      onAction={(value) => void sendMessage(value)}
                    />
                  ) : null}
                  {message.suggestions?.length ? (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {message.suggestions.map((suggestion) => (
                        <Button
                          key={suggestion}
                          type="button"
                          size="sm"
                          variant={
                            message.role === "user" ? "secondary" : "outline"
                          }
                          onClick={() => void sendMessage(suggestion)}
                        >
                          {suggestion}
                        </Button>
                      ))}
                    </div>
                  ) : null}
                </div>
                {message.role === "user" ? (
                  <Avatar size="sm">
                    <AvatarFallback>
                      {overview ? initials(overview.customer.full_name) : "ME"}
                    </AvatarFallback>
                  </Avatar>
                ) : null}
              </div>
            ))}
          </div>
        </ScrollArea>

        <form
          onSubmit={onSubmit}
          className="shrink-0 border-t bg-background px-4 py-3"
        >
          <div className="mx-auto flex w-full max-w-3xl items-end gap-2">
            <Textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ask about balances, transfers, or beneficiaries"
              className="min-h-12 resize-none"
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void sendMessage(input);
                }
              }}
            />
            <Button
              type="submit"
              size="icon-lg"
              disabled={sending || !input.trim()}
              aria-label="Send message"
            >
              <SendIcon />
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
