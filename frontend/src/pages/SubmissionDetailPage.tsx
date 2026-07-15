import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getSubmission, streamAnalyze, ApiError } from "../api/client";
import { ResultsView } from "../components/ResultsView";
import { Submission } from "../types";

export function SubmissionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [submission, setSubmission] = useState<Submission | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pushBackLoading, setPushBackLoading] = useState(false);

  useEffect(() => {
    if (!id) return;
    getSubmission(id)
      .then(setSubmission)
      .catch(() => setError("Could not load this submission."));
  }, [id]);

  async function handlePushBack(feedback: string) {
    if (!submission) return;
    setPushBackLoading(true);
    let newId: string | null = null;
    try {
      await streamAnalyze(
        {
          answers: submission.raw_answers,
          feedback,
          parent_submission_id: submission.id,
        },
        (event) => {
          if (event.type === "saved") newId = event.submission_id;
        }
      );
      if (newId) navigate(`/submission/${newId}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not re-run the pipeline.");
    } finally {
      setPushBackLoading(false);
    }
  }

  if (error) {
    return (
      <div className="page">
        <div className="shell">
          <div className="error-banner">{error}</div>
          <Link to="/history">← Back to history</Link>
        </div>
      </div>
    );
  }

  if (!submission) {
    return (
      <div className="page">
        <div className="shell">
          <p>Loading…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="shell">
        <p style={{ marginBottom: "1rem" }}>
          <Link to="/history">← Back to history</Link>
        </p>

        {submission.feedback_text && (
          <div className="card" style={{ marginBottom: "1.25rem" }}>
            <span className="eyebrow">feedback that led here</span>
            <p style={{ margin: 0 }}>"{submission.feedback_text}"</p>
          </div>
        )}

        {submission.error_message ? (
          <div className="error-banner">
            This run didn't complete: {submission.error_message}
          </div>
        ) : submission.profile_output && submission.final_output ? (
          <ResultsView
            profile={submission.profile_output}
            result={submission.final_output}
            onPushBack={handlePushBack}
            pushBackLoading={pushBackLoading}
          />
        ) : (
          <p>This submission has no result to show.</p>
        )}
      </div>
    </div>
  );
}
