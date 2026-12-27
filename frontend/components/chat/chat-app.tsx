"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { MenuIcon, SendIcon } from "lucide-react";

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
import { initials } from "@/lib/format";
import type {
  ChatMessage,
  ChatResponse,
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

  async function sendMessage(raw: string) {
    const message = raw.trim();
    if (!message || sending) {
      return;
    }

    setInput("");
    setSending(true);
    setMessages((current) => [
      ...current,
      { id: uid(), role: "user", content: message },
    ]);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, pending }),
      });
      if (response.status === 401) {
        router.replace("/login");
        return;
      }
      const payload = (await response.json()) as ChatResponse & {
        detail?: string;
      };
      if (!response.ok) {
        setMessages((current) => [
          ...current,
          {
            id: uid(),
            role: "assistant",
            content: payload.detail || "The assistant could not complete that request.",
          },
        ]);
        return;
      }
      setPending(payload.pending ?? null);
      setMessages((current) => [
        ...current,
        {
          id: uid(),
          role: "assistant",
          content: payload.reply,
          widgets: payload.widgets,
          suggestions: payload.suggestions,
        },
      ]);
      if (
        /\b(confirm|yes)\b/i.test(message) ||
        /transfer|beneficiar/i.test(message)
      ) {
        void loadOverview();
      }
    } catch {
      setMessages((current) => [
        ...current,
        {
          id: uid(),
          role: "assistant",
          content: "I could not reach the banking assistant. Try again.",
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  async function logout() {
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
          <div className="min-w-0">
            <h1 className="truncate text-sm font-semibold">Chat with banking</h1>
            <p className="truncate text-xs text-muted-foreground">
              Answers come from the live FastAPI accounts, transfers, and
              beneficiary APIs.
            </p>
          </div>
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
                  {message.role === "assistant" ? <MarkdownMessage content={message.content} /> : <p className="whitespace-pre-wrap">{message.content}</p>}

                  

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
            {sending ? (
              <p className="pl-11 text-sm text-muted-foreground">
                Checking your accounts...
              </p>
            ) : null}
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
