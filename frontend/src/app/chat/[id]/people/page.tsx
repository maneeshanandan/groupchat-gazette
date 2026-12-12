import { ChatGate } from "@/components/chat-context";
import { PeopleIndex } from "@/components/sections/people";

export default function Page() {
  return (
    <ChatGate>
      <PeopleIndex />
    </ChatGate>
  );
}
