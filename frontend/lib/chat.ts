import { BackendError, backendUrl } from "@/lib/backend";
import type { PendingAction } from "@/lib/types";

type ChatContext = {
  token: string;
  message: string;
  conversationId: string;
  pending?: PendingAction | null;
};

export async function handleChatStream({
  token,
  message,
  conversationId,
  pending,
}: ChatContext): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${backendUrl()}/chat/stream`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message,
        pending,
        conversation_id: conversationId,
      }),
      cache: "no-store",
    });
  } catch {
    throw new BackendError(
      503,
      "The banking API is unavailable. Start the FastAPI server on port 8000 and try again.",
    );
  }

  if (!response.ok) {
    const text = await response.text();
    let detail: unknown = text;
    if (text) {
      try {
        const payload = JSON.parse(text) as { detail?: unknown };
        detail = payload.detail ?? payload;
      } catch {
        detail = text;
      }
    }
    throw new BackendError(
      response.status,
      typeof detail === "string" && detail.trim()
        ? detail
        : `Request failed (${response.status})`,
    );
  }

  if (!response.body) {
    throw new BackendError(502, "The banking assistant returned an empty stream.");
  }

  return new Response(response.body, {
    status: 200,
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      "X-Accel-Buffering": "no",
    },
  });
}
