// "L 9° · R 35°": both sides of a rep, each with its own trust flag (icon plus
// a screen-reader label, never colour alone).
import type { Exercise } from "@/features/physio/engine";
import { sidesOf } from "@/features/physio/rep-rules";
import { Icon } from "@/features/ui/icons";
import type { Rep } from "./types";

export function SidesLine({ exercise, joints }: { exercise: Exercise; joints: Rep["joint_trust"] }) {
  const sides = sidesOf(exercise, joints);
  if (!sides) return null;
  return (
    <span className="sides">
      {sides.map((side, i) => (
        <span key={side.label} className={side.trusted ? "side side-trusted" : "side side-unclear"}>
          {i > 0 && <span aria-hidden="true"> · </span>}
          <abbr title={side.name}>{side.label}</abbr> {side.rom}°{" "}
          <Icon name={side.trusted ? "check" : "alert"} size={14} />
          <span className="visually-hidden">{side.trusted ? "Trusted" : "Unclear"}</span>
        </span>
      ))}
    </span>
  );
}
