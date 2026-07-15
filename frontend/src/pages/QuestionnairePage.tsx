import { useState } from "react";
import { Link } from "react-router-dom";
import { streamAnalyze, ApiError } from "../api/client";
import { AgentTrail } from "../components/AgentTrail";
import { ResultsView } from "../components/ResultsView";
import {
  AgentName,
  AgentTrailState,
  FinalOutput,
  MatcherOutput,
  ProfileOutput,
  QuestionnaireAnswers,
  CriticOutput,
} from "../types";

const IDLE_TRAIL: AgentTrailState = {
  profile_analyst: "idle",
  career_matcher: "idle",
  critic: "idle",
};

type Phase = "form" | "running" | "done" | "error";

function summarize(agent: AgentName, output: unknown): string {
  if (agent === "profile_analyst") {
    const o = output as ProfileOutput;
    return `${o.interest_tags.length} interest tags · ${o.skill_tags.length} skill tags`;
  }
  if (agent === "career_matcher") {
    const o = output as MatcherOutput;
    return `${o.matches.length} candidate directions proposed`;
  }
  const o = output as CriticOutput;
  const confirmed = o.verdicts.filter((v) => v.verdict === "confirmed").length;
  return `${o.verdicts.length} verdicts · ${confirmed} confirmed as-is`;
}

export function QuestionnairePage() {
  const [phase, setPhase] = useState<Phase>("form");
  const [answers, setAnswers] = useState<QuestionnaireAnswers>({
    interests: "",
    skills: "",
    work_style: "",
    dislikes: "",
  });

  const [trail, setTrail] = useState<AgentTrailState>(IDLE_TRAIL);
  const [summaries, setSummaries] = useState<Partial<Record<AgentName, string>>>({});
  const [errorInfo, setErrorInfo] = useState<{ agent: string; message: string } | null>(null);

  const [profileOutput, setProfileOutput] = useState<ProfileOutput | null>(null);
  const [finalOutput, setFinalOutput] = useState<FinalOutput | null>(null);
  const [submissionId, setSubmissionId] = useState<string | null>(null);
  const [pushBackLoading, setPushBackLoading] = useState(false);

  async function runPipeline(opts: {
    feedback?: string;
    parentSubmissionId?: string;
    isPushBack?: boolean;
  }) {
    setErrorInfo(null);
    if (opts.isPushBack) {
      setPushBackLoading(true);
    } else {
      setPhase("running");
      setTrail(IDLE_TRAIL);
      setSummaries({});
      setFinalOutput(null);
    }

    try {
      await streamAnalyze(
        {
          answers,
          feedback: opts.feedback,
          parent_submission_id: opts.parentSubmissionId,
        },
        (event) => {
          if (event.type === "status") {
            setTrail((prev) => ({ ...prev, [event.agent]: event.state }));
            if (event.state === "done") {
              setSummaries((prev) => ({
                ...prev,
                [event.agent]: summarize(event.agent, event.output),
              }));
              if (event.agent === "profile_analyst") {
                setProfileOutput(event.output as ProfileOutput);
              }
            }
          } else if (event.type === "error") {
            setTrail((prev) => ({ ...prev, [event.agent]: "error" }));
            setErrorInfo({ agent: event.agent, message: event.message });
            setPhase("error");
          } else if (event.type === "final") {
            setFinalOutput(event.output);
            setProfileOutput(event.profile_output);
            setPhase("done");
          } else if (event.type === "saved") {
            setSubmissionId(event.submission_id);
          }
        }
      );
    } catch (err) {
      setErrorInfo({
        agent: "connection",
        message: err instanceof ApiError ? err.message : "Could not reach the server.",
      });
      setPhase("error");
    } finally {
      setPushBackLoading(false);
    }
  }

  function handleSubmit() {
    runPipeline({});
  }

  function handlePushBack(feedback: string) {
    if (!submissionId) return;
    runPipeline({ feedback, parentSubmissionId: submissionId, isPushBack: true });
  }

  const formValid = answers.interests.trim() && answers.skills.trim() && answers.work_style.trim();

  return (
    <div className="page">
      <div className="shell">
        {phase === "form" && (
          <div className="card">
            <span className="eyebrow">career navigator</span>
            <h1>Tell us where you're starting from.</h1>
            <p>
              Three agents will read this, hand structured findings to each
              other, and check each other's work before you see anything.
              You'll be able to watch that handoff happen.
            </p>
            <div className="field">
              <label htmlFor="interests">What do you actually enjoy doing?</label>
              <textarea
                id="interests"
                value={answers.interests}
                onChange={(e) => setAnswers({ ...answers, interests: e.target.value })}
                placeholder="e.g. taking things apart to see how they work, drawing, arguing about ideas with friends, organizing events"
              />
            </div>
            <div className="field">
              <label htmlFor="skills">What are you actually good at?</label>
              <textarea
                id="skills"
                value={answers.skills}
                onChange={(e) => setAnswers({ ...answers, skills: e.target.value })}
                placeholder="e.g. writing clearly, spreadsheets, calming people down, spotting patterns in data"
              />
            </div>
            <div className="field">
              <label htmlFor="work_style">How do you like to work?</label>
              <textarea
                id="work_style"
                value={answers.work_style}
                onChange={(e) => setAnswers({ ...answers, work_style: e.target.value })}
                placeholder="e.g. alone with deep focus, in a small team, lots of variety day to day, structured and predictable"
              />
            </div>
            <div className="field">
              <label htmlFor="dislikes">Anything you want to avoid? (optional)</label>
              <textarea
                id="dislikes"
                value={answers.dislikes}
                onChange={(e) => setAnswers({ ...answers, dislikes: e.target.value })}
                placeholder="e.g. cold-calling, heavy travel, rigid 9-to-5 structure"
              />
            </div>
            <button
              className="btn btn-primary btn-block"
              disabled={!formValid}
              onClick={handleSubmit}
            >
              Get guidance
            </button>
          </div>
        )}

        {(phase === "running" || phase === "error") && (
          <div className="card">
            <span className="eyebrow">pipeline in progress</span>
            <h2 style={{ marginBottom: "1.5rem" }}>Watching the handoff</h2>
            <AgentTrail trail={trail} summaries={summaries} />
            {phase === "error" && errorInfo && (
              <div className="error-banner" style={{ marginTop: "0.5rem" }}>
                <strong>The {errorInfo.agent} step stalled.</strong> {errorInfo.message}
                <div style={{ marginTop: "0.6rem" }}>
                  <button className="btn btn-secondary" onClick={() => setPhase("form")}>
                    Back to the form
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {phase === "done" && profileOutput && finalOutput && (
          <>
            <div className="card" style={{ marginBottom: "1.25rem" }}>
              <span className="eyebrow">pipeline complete</span>
              <AgentTrail trail={trail} summaries={summaries} />
            </div>
            <ResultsView
              profile={profileOutput}
              result={finalOutput}
              onPushBack={handlePushBack}
              pushBackLoading={pushBackLoading}
            />
            <p style={{ textAlign: "center", marginTop: "1rem" }}>
              <Link to="/history">See your past submissions →</Link>
            </p>
          </>
        )}
      </div>
    </div>
  );
}
