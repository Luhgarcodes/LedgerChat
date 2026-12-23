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
  void pending;

  const data = await backendFetch<{ reply: string }>("/chat", {
    token,
    method: "POST",
    body: { message },
  });

  return {
    reply: data.reply,
  };
}
