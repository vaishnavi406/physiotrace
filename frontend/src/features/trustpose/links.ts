// Web links in a clinician's instruction text, so a pasted demo video link can be
// shown as a button. Only http and https links; everything else stays plain text.
export type Part = { text: string } | { url: string; host: string };

const LINK = /https?:\/\/[^\s<>"]+/g;

export function splitLinks(text: string): Part[] {
  const parts: Part[] = [];
  let last = 0;
  for (const match of text.matchAll(LINK)) {
    const url = match[0].replace(/[.,;:!?)]+$/, ""); // a full stop after a link is not part of it
    let host: string;
    try {
      host = new URL(url).hostname.replace(/^www\./, "");
    } catch {
      continue;
    }
    if (match.index > last) parts.push({ text: text.slice(last, match.index) });
    parts.push({ url, host });
    last = match.index + url.length;
  }
  if (last < text.length) parts.push({ text: text.slice(last) });
  return parts;
}
