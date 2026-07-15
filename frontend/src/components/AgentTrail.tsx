import { AgentName, AgentState, AgentTrailState } from "../types";

interface Waypoint {
  key: AgentName;
  label: string;
  blurb: string;
}

const WAYPOINTS: Waypoint[] = [
  { key: "profile_analyst", label: "Profile Analyst", blurb: "reads your answers" },
  { key: "career_matcher", label: "Career Matcher", blurb: "proposes directions" },
  { key: "critic", label: "Critic", blurb: "checks the fit" },
];

function stateLabel(state: AgentState): string {
  switch (state) {
    case "running":
      return "working";
    case "done":
      return "handed off";
    case "error":
      return "stalled";
    default:
      return "waiting";
  }
}

export function AgentTrail({
  trail,
  summaries,
}: {
  trail: AgentTrailState;
  /** short mono-font summary of each agent's structured output, once available */
  summaries: Partial<Record<AgentName, string>>;
}) {
  return (
    <div className="trail" role="status" aria-live="polite">
      {WAYPOINTS.map((wp, i) => {
        const state = trail[wp.key];
        return (
          <div className="trail-step" key={wp.key}>
            <div className="trail-node-col">
              <div className={`trail-node trail-node-${state}`}>
                {state === "done" ? "✓" : state === "error" ? "!" : i + 1}
              </div>
              {i < WAYPOINTS.length - 1 && (
                <div
                  className={`trail-line ${
                    trail[WAYPOINTS[i + 1].key] !== "idle" || state === "done"
                      ? "trail-line-active"
                      : ""
                  }`}
                />
              )}
            </div>
            <div className="trail-text">
              <div className="trail-label">{wp.label}</div>
              <div className="trail-blurb">{wp.blurb}</div>
              <div className={`trail-state trail-state-${state}`}>{stateLabel(state)}</div>
              {summaries[wp.key] && (
                <div className="trail-payload">{summaries[wp.key]}</div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
