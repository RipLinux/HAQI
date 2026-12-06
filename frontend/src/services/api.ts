import type {
  AdminLLMConnectionTest,
  AdminLLMStatus,
  ChatRequest,
  EligibilityRequest,
  EligibilityResult,
  OfficialDocument,
  ChatResponse,
  ReviewPackageResponse,
  ServicesListResponse,
  ServiceDetailsResponse,
  SubmitReviewRequest,
} from "../types/api";

const API_URL = import.meta.env.VITE_API_URL ?.replace(/\/$/, "") || "/api/v1";

export async function sendChat(request: ChatRequest): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`Chat request failed with status ${response.status}`);
  }

  return response.json() as Promise<ChatResponse>;
}

export async function getServices(signal?: AbortSignal): Promise<ServicesListResponse> {
  const response = await fetch(`${API_URL}/services`, { signal });

  if (!response.ok) {
    throw new Error(`Services request failed with status ${response.status}`);
  }

  return response.json() as Promise<ServicesListResponse>;
}

export async function getServiceDetails(
  slug: string,
  signal?: AbortSignal
): Promise<ServiceDetailsResponse | null> {
  const response = await fetch(`${API_URL}/services/${encodeURIComponent(slug)}`, { signal });
  if (response.status === 404) return null;

  if (!response.ok) {
    throw new Error(`Service details request failed with status ${response.status}`);
  }

  return response.json() as Promise<ServiceDetailsResponse>;
}

export async function getDocuments(
  signal?: AbortSignal,
  options?: { verifiedOnly?: boolean }
): Promise<OfficialDocument[]> {
  const query = options?.verifiedOnly ? "?verified_only=true" : "";
  const response = await fetch(`${API_URL}/documents${query}`, { signal });
  if (!response.ok) throw new Error("Could not load documents");
  return response.json();
}

export function buildAdminAuthHeaders(credential: string): Record<string, string> {
  const trimmed = credential.trim();
  if (/^bearer\s+/i.test(trimmed)) {
    return { Authorization: trimmed };
  }
  // 3-segment JWT (Microsoft Entra ID OIDC Bearer token)
  if (/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(trimmed)) {
    return { Authorization: `Bearer ${trimmed}` };
  }
  return { "X-Admin-Key": trimmed };
}

export async function getAdminDocuments(
  adminCredential: string,
  signal?: AbortSignal
): Promise<OfficialDocument[]> {
  const response = await fetch(`${API_URL}/admin/documents`, {
    headers: buildAdminAuthHeaders(adminCredential),
    signal,
  });
  if (!response.ok) {
    throw new ReviewApiError(
      response.status,
      `تعذّر تحميل سجل المصادر الإداري (رمز الحالة ${response.status})`
    );
  }
  return response.json();
}

export async function checkEligibility(slug: string, request: EligibilityRequest): Promise<EligibilityResult> {
  const response = await fetch(`${API_URL}/services/${encodeURIComponent(slug)}/check-eligibility`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error("Could not check eligibility");
  return response.json();
}

export async function submitFeedback(sessionId: string, helpful: boolean): Promise<void> {
  const response = await fetch(`${API_URL}/feedback`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, rating: helpful ? 5 : 1, is_helpful: helpful }),
  });
  if (!response.ok) throw new Error("Could not save feedback");
}

export async function deleteSession(sessionId: string): Promise<void> {
  const response = await fetch(`${API_URL}/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!response.ok && response.status !== 404) throw new Error("Could not delete session");
}

export class ReviewApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function getDocumentReviewPackage(
  docCode: string,
  adminKey: string,
  signal?: AbortSignal
): Promise<ReviewPackageResponse> {
  const response = await fetch(
    `${API_URL}/documents/${encodeURIComponent(docCode)}/review-package`,
    {
      headers: buildAdminAuthHeaders(adminKey),
      signal,
    }
  );
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new ReviewApiError(
      response.status,
      typeof body?.detail === "string"
        ? body.detail
        : `فشل تحميل حزمة المراجعة (رمز الحالة ${response.status})`
    );
  }
  return response.json() as Promise<ReviewPackageResponse>;
}

export async function submitSourceReview(
  docCode: string,
  adminKey: string,
  payload: SubmitReviewRequest
): Promise<OfficialDocument> {
  const response = await fetch(
    `${API_URL}/documents/${encodeURIComponent(docCode)}/reviews`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...buildAdminAuthHeaders(adminKey),
      },
      body: JSON.stringify(payload),
    }
  );
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new ReviewApiError(
      response.status,
      typeof body?.detail === "string"
        ? body.detail
        : `تعذّر حفظ قرار المراجعة (رمز الحالة ${response.status})`
    );
  }
  return response.json() as Promise<OfficialDocument>;
}

export async function getAdminLLMStatus(
  adminKey: string,
  signal?: AbortSignal
): Promise<AdminLLMStatus> {
  const response = await fetch(`${API_URL}/admin/llm/status`, {
    headers: buildAdminAuthHeaders(adminKey),
    signal,
  });
  if (!response.ok) {
    throw new ReviewApiError(
      response.status,
      `تعذّر تحميل حالة النموذج اللغوي (رمز الحالة ${response.status})`
    );
  }
  return response.json() as Promise<AdminLLMStatus>;
}

export async function testAdminLLMConnection(
  adminKey: string
): Promise<AdminLLMConnectionTest> {
  const response = await fetch(`${API_URL}/admin/llm/test-connection`, {
    method: "POST",
    headers: buildAdminAuthHeaders(adminKey),
  });
  if (!response.ok) {
    throw new ReviewApiError(
      response.status,
      `تعذّر اختبار الاتصال بالنموذج اللغوي (رمز الحالة ${response.status})`
    );
  }
  return response.json() as Promise<AdminLLMConnectionTest>;
}
