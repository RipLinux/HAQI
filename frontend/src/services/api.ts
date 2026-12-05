import type {
  ChatRequest,
  EligibilityRequest,
  EligibilityResult,
  OfficialDocument,
  ChatResponse,
  ServicesListResponse,
  ServiceDetailsResponse,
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

export async function getDocuments(signal?: AbortSignal): Promise<OfficialDocument[]> {
  const response = await fetch(`${API_URL}/documents`, { signal });
  if (!response.ok) throw new Error("Could not load documents");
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
