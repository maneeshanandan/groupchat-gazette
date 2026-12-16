import { SHOWCASE } from "@/lib/showcase";

export const metadata = { title: "Privacy · Groupchat Gazette" };

export default function PrivacyPage() {
  return (
    <article className="mx-auto max-w-2xl px-5 py-14 leading-relaxed text-ink-2">
      <h1 className="font-display text-5xl text-ink">Privacy</h1>
      <p className="mt-4 text-lg">
        Group chats involve many people who didn&apos;t sign up for this. Here is exactly what happens to yours.
      </p>
      {SHOWCASE && (
        <p className="mt-4">
          This demo edition has no upload and stores no chats. Its sample conversation is invented. The rest of this page
          describes the full app.
        </p>
      )}
      <h2 className="mt-10 font-display text-2xl text-ink">What we store</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5">
        <li>The parsed messages and every analysis, encrypted at rest. The original file is never saved.</li>
        <li>Your chats are tied to an anonymous browser session. Nobody else can open them.</li>
        <li>
          Each chat has a recovery link you can show from its header. Opening it moves the chat to that browser, so treat it like a
          key: anyone you give it to can take the chat over.
        </li>
        <li>Everything is deleted automatically after the retention period shown on each chat, or immediately when you press Delete.</li>
        <li>Server logs contain identifiers and timings only — never message text or names.</li>
      </ul>
      <h2 className="mt-10 font-display text-2xl text-ink">What the AI sees</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5">
        <li>
          Analysis uses the Google Gemini API. Relevant parts of your chat are sent to Google to generate results, and are covered by
          Google&apos;s Gemini API terms for the account running this service.
        </li>
        <li>Messages are treated strictly as data. Instructions written inside a chat are ignored.</li>
        <li>Statistics are calculated by our own code, never by the AI.</li>
      </ul>
      <h2 className="mt-10 font-display text-2xl text-ink">What we never do</h2>
      <ul className="mt-3 list-disc space-y-2 pl-5">
        <li>No psychological or medical diagnoses, and no guesses about health, religion, sexuality, ethnicity, politics or money.</li>
        <li>No romance or popularity inferences, and no ranking of who matters most.</li>
        <li>No jokes about appearance, health, trauma, family circumstances or serious private disclosures.</li>
      </ul>
      <p className="mt-10 text-sm">
        Results describe how people come across in one exported chat. They are entertainment, not a verdict on anyone&apos;s real
        personality.
      </p>
    </article>
  );
}
