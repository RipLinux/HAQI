import type { SourceVerificationStatus } from "./api";

export interface GovernmentService {
  id: string;
  name: string;
  cat: string;
  desc: string;
  status: "متاح" | "قريبًا";
  verificationStatus?: SourceVerificationStatus;
  intro?: string;
  steps?: [string, string][];
  docs?: string[];
  duration?: string;
  notes?: string[];
}

export interface ChatMessage {
  role: "user" | "bot";
  text: string;
}
