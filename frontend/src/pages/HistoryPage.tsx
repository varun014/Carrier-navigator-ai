import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listSubmissions } from "../api/client";
import { Submission } from "../types";

export function HistoryPage() {
  const [submissions, setSubmissions] = useState<Submission[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listSubmissions()
      .then(setSubmissions)
      .catch(() => setError("Could not load your submission history."));
  }, []);

  return (
    <div className="page">
      <div className="shell">
        <div className="card">
          <span className="eyebrow">your trail</span>
          <h1>Past submissions</h1>
          {error && <div className="error-banner">{error}</div>}
          {!error && submissions === null && <p>Loading…</p>}
          {submissions && submissions.length === 0 && (
            <p>
              Nothing here yet. <Link to="/">Run the questionnaire</Link> to get your first
              set of recommendations.
            </p>
          )}
          {submissions && submissions.length > 0 && (
            <div className="history-list">
              {submissions.map((s) => (
                <Link to={`/submission/${s.id}`} className="history-item" key={s.id}>
                  <div>
                    <div className="history-item-title">
                      {s.parent_submission_id ? "Refined with feedback" : "Initial run"}
                      {s.had_disagreement && (
                        <span className="verdict-badge verdict-revised" style={{ marginLeft: "0.5rem" }}>
                          disagreement flagged
                        </span>
                      )}
                      {s.error_message && (
                        <span className="verdict-badge verdict-rejected" style={{ marginLeft: "0.5rem" }}>
                          failed
                        </span>
                      )}
                    </div>
                    <div className="history-item-meta">
                      {new Date(s.created_at).toLocaleString()}
                    </div>
                  </div>
                  <span aria-hidden>→</span>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
