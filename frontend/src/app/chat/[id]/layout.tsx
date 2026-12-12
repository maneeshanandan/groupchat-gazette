import { Suspense } from "react";

import { ChatShell, ShellSkeleton } from "@/components/chat-shell";

export default function ChatLayout({ children }: LayoutProps<"/chat/[id]">) {
  return (
    <Suspense fallback={<ShellSkeleton />}>
      <ChatShell>{children}</ChatShell>
    </Suspense>
  );
}
