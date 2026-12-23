import { backendFetch } from "@/lib/backend";
import type { ChatResponse, PendingAction } from "@/lib/types";

type ChatContext = {
  token: string;
  message: string;
  pending?: PendingAction | null;
};

export async function handleChat({
  token,
  message,
  pending,
}: ChatContext): Promise<ChatResponse> {
  const data = await backendFetch<{
    reply: string;
    pending?: PendingAction | null;
  }>("/chat", {
    token,
    method: "POST",
    body: { message, pending },
  });

  return {
    reply: data.reply,
    pending: data.pending ?? null,
    widgets: data.pending
      ? [{ type: "confirm", pending: data.pending }]
      : undefined,
  };
}
