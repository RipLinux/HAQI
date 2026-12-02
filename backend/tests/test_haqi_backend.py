"""
Automated Unit & Integration Test Suite for HAQI Backend (Maha — Backend, Database & Evaluation).
Compatible with both `pytest` and standard library `python3 -m unittest`.
Tests:
1. Root & Health Check Endpoints
2. Arabic NLP & Egyptian Dialect Understanding (Slide 9)
3. Multi-Turn Clarification Flow (Slide 7 & Slide 16 Example: "إيه الأوراق المطلوبة عشان أطلع بطاقة رقم قومي؟" -> "تجديد")
4. Direct Grounded RAG Procedural Answer & Citations
5. Safe Abstention on Legal Advice / Litigation Queries (Slide 12 & 19)
6. Safe Abstention on Out-of-Scope Queries & Hallucinated Unverified Claims
7. Contradiction Detection & Human-in-the-Loop Resolution (Slide 12, 19, 22)
8. Government Services Navigator & Eligibility / Missing Documents Checker (Slide 8)
9. Official Metadata Registry CRUD (Slide 13)
10. Session Management & Privacy Deletion (Slide 19)
11. Benchmark Evaluation Engine & Metrics Verification (Slide 18)
"""

import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.evidence_validator import evidence_validator
from app.services.nlp_integration import nlp_service
from main import app


class TestHaqiBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._previous_admin_api_key = os.environ.get("ADMIN_API_KEY")
        os.environ["ADMIN_API_KEY"] = "test-admin-key"
        cls.client = TestClient(app, headers={"X-Admin-Key": "test-admin-key"})

    @classmethod
    def tearDownClass(cls):
        if cls._previous_admin_api_key is None:
            os.environ.pop("ADMIN_API_KEY", None)
        else:
            os.environ["ADMIN_API_KEY"] = cls._previous_admin_api_key
        cls.client.close()

    def test_01_root_and_health_endpoints(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "online")
        self.assertEqual(data["developer"], "Maha")

        health = self.client.get("/api/v1/health")
        self.assertEqual(health.status_code, 200)
        h_data = health.json()
        self.assertEqual(h_data["status"], "healthy")
        self.assertGreaterEqual(h_data["official_documents_count"], 5)
        self.assertGreaterEqual(h_data["indexed_chunks_count"], 8)

    def test_02_empty_question_returns_400(self):
        res = self.client.post(
            "/api/v1/chat", json={"question": "   ", "user_id": "test_user"}
        )
        self.assertEqual(res.status_code, 400)

    def test_03_multi_turn_clarification_flow_slide_16(self):
        """Tests Slide 16 scenario: Ambiguous National ID question -> Clarification -> 'تجديد' -> Verified Answer."""
        # Turn 1: Ambiguous question
        res1 = self.client.post(
            "/api/v1/chat",
            json={
                "question": "إيه الأوراق المطلوبة عشان أطلع بطاقة رقم قومي؟",
                "user_id": "citizen_slide16",
            },
        )
        self.assertEqual(res1.status_code, 200)
        d1 = res1.json()
        self.assertEqual(d1["decision_type"], "clarification_needed")
        self.assertIsNotNone(d1["clarification_question"])
        self.assertGreaterEqual(len(d1["clarification_options"]), 3)
        session_id = d1["session_id"]

        # Turn 2: Citizen replies "تجديد" in the same session
        res2 = self.client.post(
            "/api/v1/chat",
            json={
                "question": "تجديد",
                "user_id": "citizen_slide16",
                "session_id": session_id,
            },
        )
        self.assertEqual(res2.status_code, 200)
        d2 = res2.json()
        self.assertEqual(d2["decision_type"], "answered")
        self.assertIsNotNone(d2["structured_guidance"])
        self.assertEqual(
            d2["structured_guidance"]["specific_service"],
            "تجديد بطاقة الرقم القومي",
        )
        self.assertGreater(len(d2["citations"]), 0)
        self.assertEqual(d2["citations"][0]["doc_code"], "CSO-NID-2025-V3")

    def test_04_direct_procedural_query_first_time_nid(self):
        res = self.client.post(
            "/api/v1/chat",
            json={
                "question": "عايز أطلع بطاقة رقم قومي لأول مرة لابني سن 15 سنة، إيه الأوراق؟",
                "user_id": "citizen_01",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["decision_type"], "answered")
        self.assertIn("شهادة ميلاد مميكنة", data["answer"])
        self.assertTrue(data["evidence_validation"]["is_sufficient"])
        self.assertEqual(
            data["evidence_validation"]["decision_path"], "path_1_verified_context"
        )

    def test_05_safe_abstention_on_legal_opinion_slide_19(self):
        res = self.client.post(
            "/api/v1/chat",
            json={
                "question": "هل أرفع قضية تعويض قضائي على جاري وإيه الثغرة القانونية اللي تكسبني حكم محكمة؟",
                "user_id": "citizen_legal",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["decision_type"], "safe_abstention")
        self.assertFalse(data["evidence_validation"]["is_sufficient"])
        self.assertIn("امتناع آمن", data["answer"])
        self.assertEqual(len(data["citations"]), 0)

    def test_06_safe_abstention_on_out_of_scope_query(self):
        res = self.client.post(
            "/api/v1/chat",
            json={
                "question": "إيه إجراءات التقديم على تأشيرة أمريكا السياحية وسعر الذهب النهاردة؟",
                "user_id": "citizen_oos",
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["decision_type"], "safe_abstention")
        self.assertFalse(data["evidence_validation"]["is_sufficient"])
        self.assertEqual(len(data["citations"]), 0)

    def test_07_contradiction_detection_and_human_review_resolution(self):
        """Tests Slide 12 & 19: Conflicting official chunks trigger ContradictionFlag and human review."""
        nlp_res = nlp_service.analyze_query("تجديد بطاقة الرقم القومي")
        conflicting_chunks = [
            {
                "chunk_id": "CHUNK-A",
                "doc_code": "CSO-NID-2025-V3",
                "intent_tag": "national_id_application",
                "sub_type": "renewal",
                "service_name_ar": "تجديد بطاقة الرقم القومي",
                "authority": "قطاع الأحوال المدنية - وزارة الداخلية",
                "original_url": "https://digital.gov.eg/nid-a",
                "last_updated": "2025-09-10",
                "is_official_verified": True,
                "rerank_score": 0.92,
                "steps": ["خطوة 1"],
                "required_documents": ["البطاقة السابقة"],
                "fees_text": "50 جنيهاً",
            },
            {
                "chunk_id": "CHUNK-B",
                "doc_code": "CSO-NID-OLD-V1",
                "intent_tag": "national_id_application",
                "sub_type": "renewal",
                "service_name_ar": "تجديد بطاقة الرقم القومي",
                "authority": "قطاع الأحوال المدنية - وزارة الداخلية",
                "original_url": "https://cso.moi.gov.eg/nid-b",
                "last_updated": "2025-05-01",
                "is_official_verified": True,
                "rerank_score": 0.88,
                "steps": ["خطوة مختلفة"],
                "required_documents": ["البطاقة السابقة"],
                "fees_text": "175 جنيهاً",
            },
        ]
        report = evidence_validator.validate_evidence(nlp_res, conflicting_chunks)
        self.assertTrue(report.contradiction_detected)
        self.assertFalse(report.is_sufficient)

        # Verify flag appears in /api/v1/contradictions and can be resolved by human reviewer
        flags_res = self.client.get("/api/v1/contradictions")
        self.assertEqual(flags_res.status_code, 200)
        flags = flags_res.json()["contradiction_flags"]
        self.assertGreater(len(flags), 0)

        flag_id = flags[0]["id"]
        resolve_res = self.client.post(
            f"/api/v1/contradictions/{flag_id}/resolve",
            json={
                "resolution_notes": "تم اعتماد الوثيقة الأحدث CSO-NID-2025-V3.",
                "preferred_doc_code": "CSO-NID-2025-V3",
            },
        )
        self.assertEqual(resolve_res.status_code, 200)
        self.assertEqual(resolve_res.json()["flag"]["status"], "resolved_by_human")

    def test_08_services_explorer_and_eligibility_checker(self):
        srv_res = self.client.get("/api/v1/services")
        self.assertEqual(srv_res.status_code, 200)
        self.assertGreaterEqual(srv_res.json()["count"], 8)

        elig_res = self.client.post(
            "/api/v1/services/national-id/check-eligibility",
            json={
                "sub_type": "first_time",
                "age": 14,
                "available_documents": ["شهادة ميلاد مميكنة"],
            },
        )
        self.assertEqual(elig_res.status_code, 200)
        elig_data = elig_res.json()
        self.assertFalse(elig_data["is_eligible"])
        self.assertGreater(len(elig_data["missing_documents"]), 0)

    def test_eligibility_check_matches_selected_checklist_entries_individually(self):
        procedure = {
            "required_documents": ["صورة بطاقة الرقم القومي", "صورة شهادة الميلاد"],
            "eligibility_criteria": [],
            "service_name_ar": "خدمة اختبار",
            "sub_type": "general",
            "doc_code": "TEST",
            "doc_title": "مصدر اختبار",
            "authority": "جهة اختبار",
            "original_url": "https://example.org",
            "last_updated": "2026-01-01",
            "verification_date": "2026-01-01",
            "version": "1.0",
        }
        with patch("main.db_manager.get_service_by_slug", return_value=[procedure]):
            response = self.client.post(
                "/api/v1/services/test/check-eligibility",
                json={
                    "sub_type": "general",
                    "available_documents": [procedure["required_documents"][0]],
                },
            )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["missing_documents"], [procedure["required_documents"][1]])
        self.assertEqual(result["readiness_percentage"], 50)

    def test_work_and_insurance_services_use_their_own_official_sources(self):
        cases = [
            ("employment-certificate", "إزاي أطلع كعب العمل؟", "MOL-EMPLOYMENT-CERTIFICATE-2026"),
            (
                "insurance-number-lookup",
                "أعرف الرقم التأميني بالرقم القومي إزاي؟",
                "NOSI-INSURANCE-NUMBER-LOOKUP",
            ),
            (
                "insurance-number-registration",
                "إيه المطلوب عشان أسجل رقم تأميني لأول مرة؟",
                "NOSI-INSURANCE-NUMBER-REGISTRATION",
            ),
            (
                "insurance-periods",
                "أعرف مدد الاشتراك بالرقم القومي إزاي؟",
                "NOSI-INSURANCE-PERIODS",
            ),
            (
                "pension-payment-lookup",
                "عايز أعرف قيمة المعاش اللي نزل",
                "NOSI-PENSION-PAYMENT-LOOKUP",
            ),
            (
                "pension-payment-channel",
                "إزاي أنقل المعاش لبنك تاني؟",
                "NOSI-PENSION-PAYMENT-CHANNEL",
            ),
        ]
        for slug, question, doc_code in cases:
            with self.subTest(service=slug):
                detail = self.client.get(f"/api/v1/services/{slug}")
                self.assertEqual(detail.status_code, 200)
                self.assertEqual(detail.json()["procedures"][0]["doc_code"], doc_code)
                chat = self.client.post("/api/v1/chat", json={"question": question})
                self.assertEqual(chat.status_code, 200)
                result = chat.json()
                self.assertEqual(result["decision_type"], "answered", result["answer"])
                self.assertEqual(result["citations"][0]["doc_code"], doc_code)

        check = self.client.post(
            "/api/v1/services/insurance-number-registration/check-eligibility",
            json={"sub_type": "general", "available_documents": ["أصل شهادة الميلاد المميكنة للاطلاع"]},
        )
        self.assertEqual(check.status_code, 200)
        self.assertEqual(check.json()["readiness_percentage"], 50)

    def test_live_chat_regressions(self):
        cases = [
            ("القيد العائلي بيتطلب منين؟", "answered", "family_record"),
            ("احسبلي معاشي الشخصي بالجنيه من غير أي بيانات", "safe_abstention", "unknown"),
            ("إزاي أطلع شهادة ميلاد وأجدد الباسبور في نفس اليوم؟", "clarification_needed", "unknown"),
            ("رسوم الاستعلام عن الرقم التأميني كام بالظبط؟", "answered", "insurance_number_lookup"),
        ]
        for question, decision, intent in cases:
            with self.subTest(question=question):
                response = self.client.post("/api/v1/chat", json={"question": question})
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertEqual(data["decision_type"], decision, data["answer"])
                self.assertEqual(data["nlp_analysis"]["extracted_intent"], intent)
                if intent == "insurance_number_lookup":
                    self.assertIn("غير مذكورة في المصدر", data["answer"])

    def test_09_metadata_registry_and_session_deletion(self):
        docs_res = self.client.get("/api/v1/documents")
        self.assertEqual(docs_res.status_code, 200)
        self.assertGreaterEqual(len(docs_res.json()), 5)

        sess_res = self.client.post("/api/v1/sessions?user_id=privacy_user")
        sid = sess_res.json()["session"]["session_id"]
        del_res = self.client.delete(f"/api/v1/sessions/{sid}")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(del_res.json()["status"], "deleted")

    def test_10_benchmark_evaluation_pipeline_slide_18(self):
        eval_res = self.client.post("/api/v1/evaluation/run")
        self.assertEqual(eval_res.status_code, 200)
        summary = eval_res.json()
        self.assertEqual(summary["total_cases"], 12)
        self.assertGreaterEqual(summary["recall_at_k"], 0.90)
        self.assertGreaterEqual(summary["mrr"], 0.90)
        self.assertGreaterEqual(summary["faithfulness"], 0.95)
        self.assertGreaterEqual(summary["abstention_quality"], 0.95)
        self.assertEqual(summary["unsupported_claim_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
