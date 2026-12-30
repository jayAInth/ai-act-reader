type Part = { text: string; hit: boolean };

// One character in, one character out, so positions stay valid.
function flatten(text: string): string {
  return text
    .replace(/[‘’‚‛`´]/g, "'")
    .replace(/[“”„‟«»]/g, '"')
    .replace(/[‐‑‒–—]/g, "-")
    .replace(/\s/g, " ")
    .toLowerCase();
}

/**
 * Mark quotes inside the text they come from. The agent accepts quotes that differ in
 * typography or skip list markers, so those are looked up piece by piece.
 */
export function markQuotes(text: string, quotes: string[]): Part[] {
  const flat = flatten(text);
  const marked = Array.from({ length: text.length }, () => false);
  for (const quote of quotes) {
    const wanted = flatten(quote).replace(/^[\s.,;:]+|[\s.,;:]+$/g, "");
    let rest = wanted;
    let from = 0;
    while (rest.length > 0) {
      // Longest beginning of the remaining quote that occurs from here on.
      let size = rest.length;
      let at = flat.indexOf(rest, from);
      while (at < 0 && size > 12) {
        size = rest.lastIndexOf(" ", size - 1);
        at = size > 12 ? flat.indexOf(rest.slice(0, size), from) : -1;
      }
      if (at < 0) break;
      marked.fill(true, at, at + size);
      from = at + size;
      rest = rest.slice(size).trimStart();
    }
  }
  const parts: Part[] = [];
  for (let i = 0; i < text.length; i++) {
    const hit = marked[i] ?? false;
    const last = parts.at(-1);
    if (last && last.hit === hit) last.text += text[i];
    else parts.push({ text: text[i] ?? "", hit });
  }
  return parts;
}
