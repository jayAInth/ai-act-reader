# UX: ask the AI Act

**Who comes.** Someone at work who has heard that "the AI Act" affects them: a founder, HR lead, works council member, product manager, or a consultant who needs the exact paragraph. They are not a lawyer and do not know the article numbers.

**Their task.** "Tell me what the Act says about my question, and show me where, so that I can rely on it or forward it."

**The pattern.** People already know search assistants and online law readers, so the app works like them instead of inventing its own way.

## Frame

- Sidebar 256 px: new question, browse the Act, examples, recent questions, and at the foot how it works, privacy, source code, other apps, author, theme. It folds to a 56 px rail, by choice or below 1200 px. Below 900 px a 52 px top bar opens it as a drawer.
- Rows 34 px (44 px on phones), text 13-14 px, reading text 16-17 px, column 736 px, bars 56 px, radii 8-20 px, hairline borders, shadows only on what floats.
- Neutral greys and one blue. Amber only for "not exact" and errors, always with a word. Light and dark, following the system or the switch.

## Ask

1. The first screen is one large field. While typing, matching articles appear below it. They come from the search in the browser: free, and nothing is sent.
2. After sending, the question stands at the top at once, with the first articles as cards and one live line ("Reading 29 passages") that opens to all steps. The send button becomes Stop.
3. The answer is running text: the direct answer first, further points as a list. Small numbers mark the sources. Pointing at a number shows the quote; clicking opens the full passage in a panel (400 px beside the thread, over it below 1200 px, from below on phones).
4. "Not exact" stands on the sentence it concerns, with the reason. What the Act does not say stands before the answer. What decides the visitor's own case stands after it.
5. Copy, download, ask again. Three follow-ups that follow a fixed pattern and only name articles the answer cites. They fill the field and do not send, because each question counts.

## Read

Chapter tree with search on the left, one article in the middle: breadcrumb, language, title, start date from written rules (Article 113), bars on parts changed in 2026, previous and next, and a field to ask about this article.

## States

| State | What the visitor sees |
|---|---|
| No recent questions | "Your questions appear here. They stay in this browser." |
| No matching article | "No article contains these words. You can still ask." |
| No answer | "The Act does not answer this.", why, and the closest articles |
| Stopped, reloaded, failed | The question stays in the thread with Continue or Try again, and Edit question. Continue does not count again |
| Limit reached, live off | One line under the field. Search, the Act and the examples work as before |
| Reading while it works | The answer goes on being written and waits under "Recent" |

Keys: Enter sends, Shift+Enter starts a line, Ctrl/Cmd+K goes to the search or the field, Escape closes panels.

**Left out on purpose.** A "Does this apply to me?" questionnaire. Written rules for roles, exemptions and transition dates would be a second legal text to maintain, and a wrong branch would look like a verdict. Questions about one's own case go through the same field and end with the facts that decide the case.
