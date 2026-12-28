import type { ChatActivity } from "@/lib/types";

export function ChatActivityList({
  activity,
  streaming = false,
}: {
  activity: ChatActivity[];
  streaming?: boolean;
}) {
  if (!streaming || !activity.length) {
    return null;
  }

  return (
    <ul className="mb-3 space-y-1 text-xs text-muted-foreground">
      {activity.map((item) => (
        <li key={item.id} className="flex items-start gap-2">
          <span className="mt-1 size-1.5 shrink-0 rounded-full bg-primary" />
          <span className="text-foreground">{item.label}</span>
        </li>
      ))}
    </ul>
  );
}
