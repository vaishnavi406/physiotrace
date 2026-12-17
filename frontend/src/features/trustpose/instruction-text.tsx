import { splitLinks } from "./links";

// The clinician's instructions, with any pasted web link (for example a demo
// video) shown as a link that opens in a new tab.
export function InstructionText({ text }: { text: string }) {
  return (
    <>
      {splitLinks(text).map((part, i) =>
        "url" in part ? (
          <a key={i} href={part.url} target="_blank" rel="noopener noreferrer">
            Watch the demo video ({part.host})
          </a>
        ) : (
          <span key={i}>{part.text}</span>
        ),
      )}
    </>
  );
}
