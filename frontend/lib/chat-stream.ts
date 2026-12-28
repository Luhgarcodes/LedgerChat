import type { ChatStreamEvent } from "@/lib/types";

export function parseSseEvents(buffer: string): {
  events: ChatStreamEvent[];
  rest: string;
  done: boolean;
} {
  const parts = buffer.split("\n\n");
  const rest = parts.pop() ?? "";
  const events: ChatStreamEvent[] = [];
  let done = false;

  for (const part of parts) {
    const line = part
      .split("\n")
      .map((item) => item.trim())
      .find((item) => item.startsWith("data:"));
    if (!line) {
      continue;
    }
    const payload = line.slice(5).trim();
    if (!payload) {
      continue;
    }
    if (payload === "[DONE]") {
      done = true;
      continue;
    }
    try {
      events.push(JSON.parse(payload) as ChatStreamEvent);
    } catch {
      // Skip a malformed event and keep reading the stream.
    }
  }

  return { events, rest, done };
}
