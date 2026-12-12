import { ChatGate } from "@/components/chat-context";
import { GroupSection } from "@/components/sections/group";

export default function Page() {
  return (
    <ChatGate>
      <GroupSection />
    </ChatGate>
  );
}
