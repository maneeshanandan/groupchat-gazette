import { Suspense } from "react";

import { ChatGate } from "@/components/chat-context";
import { PersonPage } from "@/components/sections/people";
import { Skeleton } from "@/components/ui";

import data from "../../../../../../showcase/data.json";

// Needed by the static showcase build (see lib/showcase.ts).
export function generateStaticParams() {
  return data.chat.participants.map((p) => ({ pid: p.id }));
}

export default function Page() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-5 py-10"><Skeleton lines={4} /></div>}>
      <ChatGate>
        <PersonPage />
      </ChatGate>
    </Suspense>
  );
}
