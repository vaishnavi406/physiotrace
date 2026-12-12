import { Icon } from "@/features/ui/icons";
import { UNCLEAR_REASON } from "./summary";

// Trusted: green with a check. Unclear: amber with the reason. Never red.
export function TrustBadge({ trusted, reason = false }: { trusted: boolean; reason?: boolean }) {
  return trusted ? (
    <span className="badge badge-trusted">
      <Icon name="check" size={16} /> Trusted
    </span>
  ) : (
    <span className="badge badge-unclear">
      <Icon name="alert" size={16} /> Unclear{reason && <span className="badge-reason">: {UNCLEAR_REASON}</span>}
    </span>
  );
}
