import { Suspense } from "react";

import { ChatGate } from "@/components/chat-context";
import { PersonPage } from "@/components/sections/people";
import { Skeleton } from "@/components/ui";

export default function Page() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-5 py-10"><Skeleton lines={4} /></div>}>
      <ChatGate>
        <PersonPage />
      </ChatGate>
    </Suspense>
  );
}
