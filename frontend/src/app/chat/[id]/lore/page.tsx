import { ChatGate } from "@/components/chat-context";
import { LoreSection } from "@/components/sections/lore";

export default function Page() {
  return (
    <ChatGate>
      <LoreSection />
    </ChatGate>
  );
}
