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
  // Implement chat handling here: parse `message`, call the banking API with
  // `token`, and honor `pending` for confirm/cancel flows.
  void token;
  void pending;

  return {
    reply: `Received: ${message}`,
  };
}
