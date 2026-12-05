export type ChatRequest = {
  question: string;
  session_id?: string | null;
  service_category?: string | null;
};

export type SourceVerificationStatus =
  | "verified"
  | "pending_review"
  | "rejected"
  | "outdated";

export type Citation = {
  doc_code: string;
  title: string;
  authority: string;
  original_url: string;
  last_updated?: string;
  verification_date?: string | null;
  reviewed_at?: string | null;
  reviewer_id?: string | null;
  review_evidence_url?: string | null;
  version?: string;
  verification_status: SourceVerificationStatus;
  relevance_score?: number;
};

export type StructuredGuidance = {
  specific_service?: string;
  procedural_steps?: string[];
  required_documents?: string[];
  responsible_authority?: string;
  fees_and_duration?: string;
  reference_and_verification?: string;
  methodological_note?: string;
};

export type OfficialSearchInfo = {
  search_performed: boolean;
  authorities_searched: string[];
  domains_searched: string[];
  candidate_urls_count: number;
  ingested_doc_codes: string[];
  searched_at?: string | null;
};

export type EvidenceCoverageInfo = {
  requested_slots: string[];
  slot_states: Record<string, string>;
  missing_requested_facts: string[];
  missing_notice_ar?: string | null;
};

export type ChatResponse = {
  status: string;
  session_id: string;
  user_id: string;
  received_question: string;
  decision_type: "answered" | "clarification_needed" | "safe_abstention";
  answer: string;
  structured_guidance?: StructuredGuidance | null;
  clarification_question?: string | null;
  clarification_options?: string[];
  sources?: string[];
  citations?: Citation[];
  evidence_validation?: {
    is_sufficient?: boolean;
    abstention_reason?: string | null;
  };
  generation?: {
    status?: string;
    model_id?: string | null;
  };
  official_search?: OfficialSearchInfo | null;
  evidence_coverage?: EvidenceCoverageInfo | null;
};

export type ApiService = {
  chunk_id: string;
  service_slug: string;
  service_name_ar: string;
  sub_type: string;
  service_category: string;
  authority: string;
  steps: string[];
  required_documents: string[];
  eligibility_criteria: string[];
  fees_text: string;
  processing_time: string;
  source_url: string;
  last_updated: string;
  verification_date: string | null;
  reviewed_at: string | null;
  verification_status: SourceVerificationStatus;
  is_official_verified: boolean;
};

export type ServicesListResponse = {
  status: string;
  count: number;
  services: ApiService[];
};

export type ApiProcedure = {
  id: number;
  chunk_id: string;
  document_id: number;
  service_slug: string;
  service_name_ar: string;
  sub_type: string;
  intent_tag: string;
  chunk_text: string;
  steps_json: string;
  required_documents_json: string;
  eligibility_criteria_json: string;
  fees_text: string;
  processing_time: string;
  keywords_ar: string;
  created_at: string;
  doc_code: string;
  doc_title: string;
  authority: string;
  original_url: string;
  publication_date: string;
  last_updated: string;
  service_category: string;
  verification_date: string | null;
  reviewed_at: string | null;
  verification_status: SourceVerificationStatus;
  reviewer_id: string | null;
  review_evidence_url: string | null;
  review_notes: string | null;
  version: string;
  is_official_verified: boolean;
  doc_status: string;
  steps: string[];
  required_documents: string[];
  eligibility_criteria: string[];
};

export type ServiceDetailsResponse = {
  status: string;
  service_slug: string;
  procedures: ApiProcedure[];
};

export type ExtractionQuality = {
  extraction_success?: boolean;
  content_type?: string;
  page_count?: number;
  pages_with_text?: number;
  empty_pages?: number;
  character_count?: number;
  arabic_character_count?: number;
  replacement_character_count?: number;
  suspected_ocr_pages?: number[];
  reading_order_review_required?: boolean;
  manual_review_required?: boolean;
  quality_flags?: string[];
  fetch_final_url?: string;
  fetch_content_type?: string;
  fetch_size_bytes?: number;
};

export type OfficialDocument = {
  doc_code: string;
  title: string;
  authority: string;
  original_url: string;
  publication_date?: string;
  last_updated: string;
  verification_date: string | null;
  reviewed_at: string | null;
  verification_status: SourceVerificationStatus;
  version: string;
  service_category: string;
  is_official_verified: boolean;
  reviewer_id: string | null;
  review_evidence_url: string | null;
  review_notes: string | null;
  content_sha256?: string | null;
  raw_response_sha256?: string | null;
  extracted_content_sha256?: string | null;
  reviewed_content_sha256?: string | null;
  extraction_quality?: ExtractionQuality;
};

export type ReviewChunk = {
  chunk_id: string;
  page_number: number | null;
  chunk_text: string;
  source_content_sha256: string | null;
};

export type ReviewHistoryItem = {
  id: number;
  verification_status: SourceVerificationStatus;
  reviewer_id: string | null;
  review_evidence_url: string | null;
  review_notes: string | null;
  reviewed_content_sha256: string | null;
  reviewed_at: string | null;
};

export type ReviewPackageResponse = {
  document: OfficialDocument;
  chunks: ReviewChunk[];
  review_history: ReviewHistoryItem[];
};

export type SubmitReviewRequest = {
  verification_status: "verified" | "rejected" | "outdated";
  reviewer_id: string;
  review_evidence_url?: string | null;
  review_notes: string;
  expected_content_sha256?: string | null;
};

export type AdminLLMStatus = {
  mode: "disabled" | "local" | "api";
  provider_id: string;
  model_id: string | null;
  base_url: string | null;
  timeout_seconds: number;
  max_output_tokens: number;
  context_length: number;
  api_key_configured: boolean;
  embedding_model_id: string | null;
  privacy_note: string;
};

export type AdminLLMConnectionTest = {
  mode: "disabled" | "local" | "api";
  reachable: boolean;
  model_available: boolean | null;
  available_models_count: number;
  latency_ms: number | null;
  error_code: string | null;
  message: string;
};

export type EligibilityRequest = {
  sub_type: string;
  age: number | null;
  available_documents: string[];
};

export type EligibilityResult = {
  is_eligible: boolean;
  eligibility_notes: string[];
  required_documents: string[];
  matched_documents: string[];
  missing_documents: string[];
  readiness_percentage: number;
  official_reference: Citation;
};
