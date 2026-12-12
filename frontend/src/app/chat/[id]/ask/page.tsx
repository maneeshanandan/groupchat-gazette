import { ChatGate } from "@/components/chat-context";
import { AskSection } from "@/components/sections/ask";

export default function Page() {
  return (
    <ChatGate>
      <AskSection />
    </ChatGate>
  );
}
