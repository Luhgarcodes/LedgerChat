const CONVERSATION_KEY = "banking_conversation_id";

const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export function isConversationId(value: unknown): value is string {
  return typeof value === "string" && UUID_PATTERN.test(value);
}

export function getConversationId(): string {
  const existing = sessionStorage.getItem(CONVERSATION_KEY);
  if (existing && isConversationId(existing)) {
    return existing;
  }
  const id = crypto.randomUUID();
  sessionStorage.setItem(CONVERSATION_KEY, id);
  return id;
}

export function resetConversationId(): string {
  const id = crypto.randomUUID();
  sessionStorage.setItem(CONVERSATION_KEY, id);
  return id;
}

export function clearConversationId(): void {
  sessionStorage.removeItem(CONVERSATION_KEY);
}
