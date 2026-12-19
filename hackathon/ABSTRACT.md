# Groupchat Gazette

**Your group chat, read closely, then retold as fiction.**

Try it: <https://groupchat-gazette.indiasouthcentral.cloudapp.azure.com> (choose **Explore a sample chat**)

## Problem statement

The story of a modern friendship is written in its group chat: the trip that never happens, the friend who is always "5 minutes away", the joke nobody can explain to outsiders. Yet that story is buried under thousands of messages. Chat analysers typically reduce it to message counts and emoji charts. General-purpose AI can write about it, but may invent events and rarely shows its sources. Chats that mix languages, as Hinglish does, are harder still.

## Proposed solution

Groupchat Gazette turns a WhatsApp export into a personal publication about the people in it. It profiles each person's chat style, maps the group's dynamics, archives its inside jokes, creates a "Wrapped" recap and answers questions about the chat. Its signature feature recasts the whole group as characters in an anime, sitcom, fantasy kingdom or world of their own, complete with powers, rivalries and a season of episodes.

Behind it, a six-pass Google Gemini pipeline reads the conversation, extracts behaviour, builds profiles, studies the group, writes the fiction and checks evidence.

## Innovation and uniqueness

- **AI that shows its receipts.** Observations about people link to the messages behind them.
- **AI that gets fact-checked.** Code verifies every citation, then a second AI pass reviews observations and roasts. On our sample chat, it checked 78 items and removed 9 as unsupported or repetitive, including a roast with no basis in the chat.
- **Numbers that are counted, not generated.** Code calculates every statistic.
- **Fiction rooted in fact.** Characters and plots grow from the group's real habits and running jokes.
- **Built for how people type.** It reads English, Hindi and Hinglish, and reports in English.
- **Private by design.** Stored chats are encrypted and deleted automatically.

## Expected impact

Groupchat Gazette gives friends a new way to revisit, celebrate and share their history. It also demonstrates a pattern for trustworthy generative AI: cite the source, verify the claim, and say so when the evidence is missing. The same approach could help communities, families and oral-history projects turn long, multilingual conversations into stories people can trust.

*Sample-chat figures come from a real pipeline run on an invented five-person chat. Groupchat Gazette is entertainment, not psychological assessment.*
