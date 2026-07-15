export interface QuestionnaireAnswers {
  interests: string;
  skills: string;
  work_style: string;
  dislikes?: string;
}

export interface ProfileOutput {
  interest_tags: string[];
  skill_tags: string[];
  work_style_summary: string;
  avoid_tags: string[];
  profile_summary: string;
}

export interface CareerMatch {
  title: string;
  reasoning: string;
  fit_score: number;
}

export interface MatcherOutput {
  matches: CareerMatch[];
}

export type CriticVerdictType = "confirmed" | "revised" | "rejected";

export interface CriticVerdict {
  title: string;
  verdict: CriticVerdictType;
  note: string;
  revised_fit_score: number | null;
}

export interface CriticOutput {
  verdicts: CriticVerdict[];
  overall_note: string;
}

export type ReconciledVerdict = CriticVerdictType | "unverified";

export interface ReconciledResult {
  title: string;
  reasoning: string;
  original_fit_score: number;
  final_fit_score: number | null;
  verdict: ReconciledVerdict;
  critic_note: string;
  disagreement: boolean;
}

export interface FinalOutput {
  results: ReconciledResult[];
  had_disagreement: boolean;
  overall_note: string;
}

export type AgentName = "profile_analyst" | "career_matcher" | "critic";
export type AgentState = "idle" | "running" | "done" | "error";

export interface AgentTrailState {
  profile_analyst: AgentState;
  career_matcher: AgentState;
  critic: AgentState;
}

export interface Submission {
  id: string;
  parent_submission_id: string | null;
  feedback_text: string | null;
  raw_answers: QuestionnaireAnswers;
  profile_output: ProfileOutput | null;
  matcher_output: MatcherOutput | null;
  critic_output: CriticOutput | null;
  final_output: FinalOutput | null;
  had_disagreement: boolean;
  error_message: string | null;
  created_at: string;
}

// Discriminated union of the events the SSE pipeline can send.
export type PipelineEvent =
  | {
      type: "status";
      agent: AgentName;
      state: "running";
    }
  | {
      type: "status";
      agent: AgentName;
      state: "done";
      output: ProfileOutput | MatcherOutput | CriticOutput;
      reused?: boolean;
    }
  | {
      type: "error";
      agent: AgentName;
      message: string;
    }
  | {
      type: "final";
      output: FinalOutput;
      profile_output: ProfileOutput;
      matcher_output: MatcherOutput;
      critic_output: CriticOutput;
    }
  | {
      type: "saved";
      submission_id: string;
    };
