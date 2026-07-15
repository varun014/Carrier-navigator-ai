import { useState } from "react";
import { FinalOutput, ProfileOutput } from "../types";

function ScoreBar({ score }: { score: number | null }) {
  if (score === null) {
    return <div className="score-bar score-bar-empty">not recommended</div>;
  }
  return (
    <div className="score-bar">
      <div className="score-bar-fill" style={{ width: `${score}%` }} />
      <span className="score-bar-value">{score}</span>
    </div>
  );
}

export function ResultsView({
  profile,
  result,
  onPushBack,
  pushBackLoading,
}: {
  profile: ProfileOutput;
  result: FinalOutput;
  onPushBack: (feedback: string) => void;
  pushBackLoading: boolean;
}) {
  const [feedback, setFeedback] = useState("");

  return (
    <div className="results">
      <section className="card" style={{ marginBottom: "1.25rem" }}>
        <span className="eyebrow">profile_analyst → structured profile</span>
        <p style={{ marginBottom: "0.9rem" }}>{profile.profile_summary}</p>
        <div>
          {profile.interest_tags.map((t) => (
            <span className="tag" key={`int-${t}`}>
              {t}
            </span>
          ))}
          {profile.skill_tags.map((t) => (
            <span className="tag" key={`skl-${t}`}>
              {t}
            </span>
          ))}
          {profile.avoid_tags.map((t) => (
            <span className="tag tag-avoid" key={`avd-${t}`}>
              avoid: {t}
            </span>
          ))}
        </div>
      </section>

      {result.had_disagreement && (
        <div className="disagreement-banner">
          <strong>The Critic flagged something.</strong> Not every match below
          was fully confirmed — see which ones and why.
        </div>
      )}

      <p className="overall-note">{result.overall_note}</p>

      <div className="results-list">
        {result.results.map((r) => (
          <div
            className={`result-card ${r.disagreement ? "result-card-flagged" : ""}`}
            key={r.title}
          >
            <div className="result-card-head">
              <h3>{r.title}</h3>
              <span className={`verdict-badge verdict-${r.verdict}`}>{r.verdict}</span>
            </div>
            <p>{r.reasoning}</p>
            <ScoreBar score={r.final_fit_score} />
            {r.disagreement && (
              <div className="critic-note">
                <span className="eyebrow">critic's note</span>
                {r.original_fit_score !== r.final_fit_score && r.final_fit_score !== null && (
                  <p className="critic-note-score">
                    Matcher scored this {r.original_fit_score} — Critic revised it to{" "}
                    {r.final_fit_score}.
                  </p>
                )}
                <p>{r.critic_note}</p>
              </div>
            )}
          </div>
        ))}
      </div>

      <section className="card push-back-card">
        <span className="eyebrow">push back</span>
        <h3>Not feeling any of these?</h3>
        <p>
          Tell the agents what's off and they'll re-run the matching and
          verification steps with your feedback — the profile stays the same,
          only the recommendations change.
        </p>
        <textarea
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="e.g. I don't want anything involving public speaking, and none of these feel hands-on enough."
          rows={3}
        />
        <button
          className="btn btn-primary"
          style={{ marginTop: "0.75rem" }}
          disabled={!feedback.trim() || pushBackLoading}
          onClick={() => onPushBack(feedback.trim())}
        >
          {pushBackLoading ? "Re-running…" : "Re-run with this feedback"}
        </button>
      </section>
    </div>
  );
}
