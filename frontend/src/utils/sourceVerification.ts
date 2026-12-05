import type { ApiService, SourceVerificationStatus } from "../types/api";

export const verificationLabels: Record<SourceVerificationStatus, string> = {
  verified: "تم التحقق من المصدر بعد مراجعة بشرية",
  pending_review: "المصدر قيد المراجعة",
  rejected: "المصدر مرفوض",
  outdated: "المصدر قديم ويحتاج إلى مراجعة",
};

export function aggregateServiceVerificationStatus(
  records: ApiService[],
): SourceVerificationStatus {
  if (records.every((record) => record.verification_status === "verified")) {
    return "verified";
  }
  if (records.some((record) => record.verification_status === "rejected")) {
    return "rejected";
  }
  if (records.some((record) => record.verification_status === "outdated")) {
    return "outdated";
  }
  return "pending_review";
}
