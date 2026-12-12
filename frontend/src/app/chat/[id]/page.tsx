import { ChatGate } from "@/components/chat-context";
import { Overview } from "@/components/sections/overview";

export default function Page() {
  return (
    <ChatGate>
      <Overview />
    </ChatGate>
  );
}
