import { Suspense } from "react";

import { SHOWCASE_CHAT_ID } from "@/lib/showcase";
import { ChatShell, ShellSkeleton } from "@/components/chat-shell";

// The static showcase build can only serve known ids. Other builds still render any chat on request.
export function generateStaticParams() {
  return [{ id: SHOWCASE_CHAT_ID }];
}

export default function ChatLayout({ children }: LayoutProps<"/chat/[id]">) {
  return (
    <Suspense fallback={<ShellSkeleton />}>
      <ChatShell>{children}</ChatShell>
    </Suspense>
  );
}
