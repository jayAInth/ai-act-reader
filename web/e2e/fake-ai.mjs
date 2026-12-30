// A stand-in for the AI service in tests. It quotes real words from the passages it is sent,
// so the checks in code run on real data. Words in the question choose what happens:
// "price" finds nothing, "slow" takes its time, "broken" fails in the writing step once.
import { createServer } from "node:http";
import { fileURLToPath } from "node:url";

let failed = false;

export function reply(kind, user) {
  const question = user.match(/<question>\n([\s\S]*)\n<\/question>/)?.[1] ?? "";
  const passages = [...user.matchAll(/<passage id="([^"]+)" citation="([^"]+)">\n[^\n]*\n([\s\S]*?)\n<\/passage>/g)];
  const words = (text) => text.replace(/\n/g, " ").replace(/^\(?[0-9a-z.]{1,5}[.)] /, "").split(" ").slice(0, 14).join(" ");
  if (kind === "judge") {
    const enough = user.includes('<passage id="art-26-1"') || /price/i.test(question);
    return { sufficient: enough, missing: "", open_provisions: enough ? [] : ["art-26"], better_query: "" };
  }
  if (kind === "write") {
    if (/price/i.test(question)) {
      return { found: false, claims: [], deciding_facts: [], not_covered: "The Act names no price in euros." };
    }
    const [id, , text] = passages.find((p) => p[1] === "art-26-1").slice(1);
    const quote = words(text);
    const [other, , more] = passages.find((p) => p[1] === "art-26-7").slice(1);
    return {
      found: true,
      claims: [
        { text: "Deployers must use a high-risk system as its instructions say.", citations: [{ passage_id: id, quote }] },
        { text: "Workers must be told before the system is used.", citations: [{ passage_id: other, quote: words(more) }] },
        { text: "Every company pays a fee.", citations: [{ passage_id: id, quote: "every company shall pay a yearly fee" }] },
      ],
      deciding_facts: [{ question: "Do you use the system under your own authority?", passage_id: "art-26-1" }],
      not_covered: "The form that the notice must have.",
    };
  }
  const numbers = [...user.matchAll(/<claim number="(\d+)">\n([^\n]*)/g)];
  if (kind === "check") {
    return {
      checks: numbers.map(([, n, text]) => ({
        claim: Number(n),
        verdict: text.startsWith("Workers") ? "partly" : "supported",
        reason: text.startsWith("Workers") ? "The text speaks of employers and of high-risk systems at the workplace." : "",
      })),
    };
  }
  const quote = words(user.match(/<source passage_id="art-26-7"[^>]*>\n([\s\S]*?)\n<\/source>/)[1]);
  // It invents the fee again, so that statement has to be left out.
  return { claims: numbers.map(([, , text]) => text.startsWith("Every") ? { text, citations: [{ passage_id: "art-26-1", quote: "every company shall pay a yearly fee" }] } : ({ text: "Workers must be told before a high-risk system is used.", citations: [{ passage_id: "art-26-7", quote }] })) };
}

export function kindOf(body) {
  const fields = body.response_format.json_schema.schema.properties;
  return "sufficient" in fields ? "judge" : "found" in fields ? "write" : "checks" in fields ? "check" : "correct";
}

export const server = () =>
  createServer(async (request, response) => {
    let raw = "";
    for await (const chunk of request) raw += chunk;
    const body = JSON.parse(raw);
    const kind = kindOf(body);
    const user = body.messages[1].content;
    await new Promise((done) => setTimeout(done, /slow/i.test(user.slice(-400)) ? 4_000 : 120));
    if (kind === "write" && /broken/i.test(user.slice(-400)) && !failed) {
      failed = true;
      response.writeHead(400).end("{}");
      return;
    }
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify(reply(kind, user)) } }] }));
  });

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.FAKE_AI_PORT ?? 3102);
  server().listen(port, "127.0.0.1", () => console.log(`fake AI service on ${port}`));
}
