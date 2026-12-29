import { BackendError } from "@/lib/backend";
import { handleChatStream } from "@/lib/chat";
import { isConversationId } from "@/lib/conversation";
import { clearSessionToken, getSessionToken } from "@/lib/session";
import type { PendingAction } from "@/lib/types";

export async function POST(request: Request) {
  const token = await getSessionToken();
  if (!token) {
    return Response.json({ detail: "Not authenticated" }, { status: 401 });
  }

  let message = "";
  let conversationId = "";
  let pending: PendingAction | null = null;
  try {
    const body = (await request.json()) as {
      message?: string;
      conversation_id?: string;
      pending?: PendingAction | null;
    };
    message = body.message ?? "";
    conversationId = body.conversation_id ?? "";
    pending = body.pending ?? null;
  } catch {
    return Response.json({ detail: "A chat message is required." }, { status: 400 });
  }

  if (!isConversationId(conversationId)) {
    return Response.json(
      { detail: "A conversation id is required." },
      { status: 400 },
    );
  }

  try {
    return await handleChatStream({
      token,
      message,
      conversationId,
      pending,
    });
  } catch (error) {
    if (error instanceof BackendError) {
      if (error.status === 401) {
        await clearSessionToken();
      }
      return Response.json({ detail: error.message }, { status: error.status });
    }
    return Response.json({ detail: "Chat request failed." }, { status: 500 });
  }
}
