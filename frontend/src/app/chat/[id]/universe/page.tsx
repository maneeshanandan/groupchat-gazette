import { ChatGate } from "@/components/chat-context";
import { UniverseSection } from "@/components/sections/universe";

export default function Page() {
  return (
    <ChatGate>
      <UniverseSection />
    </ChatGate>
  );
}
