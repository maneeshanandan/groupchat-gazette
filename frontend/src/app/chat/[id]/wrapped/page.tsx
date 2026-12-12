import { Suspense } from "react";

import { ChatGate } from "@/components/chat-context";
import { WrappedSection } from "@/components/sections/wrapped";
import { Skeleton } from "@/components/ui";

export default function Page() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-5 py-10"><Skeleton lines={4} /></div>}>
      <ChatGate>
        <WrappedSection />
      </ChatGate>
    </Suspense>
  );
}
