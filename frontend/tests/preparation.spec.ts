import { expect, test } from "@playwright/test";

test("prepares a lost ID on mobile and produces a printable checklist", async ({ page }) => {
  const id = { service_slug: "national-id", service_name_ar: "بطاقة الرقم القومي" };
  const missing = "محضر الفقد";
  const ready = "صورة البطاقة";
  await page.route("**/api/v1/services", (route) => route.fulfill({ json: { services: [
    { ...id, chunk_id: "renewal", sub_type: "renewal", required_documents: ["البطاقة القديمة"] },
    { ...id, chunk_id: "replacement", sub_type: "replacement", required_documents: [ready, missing],
      steps: ["راجعي مكتب السجل المدني."], source_url: "https://digital.gov.eg/" },
  ] } }));
  await page.route("**/check-eligibility", (route) => {
    expect(route.request().postDataJSON()).toMatchObject({ sub_type: "replacement", available_documents: [ready] });
    return route.fulfill({ json: {
      required_documents: [ready, missing], matched_documents: [ready], missing_documents: [missing],
      readiness_percentage: 50, eligibility_notes: [], is_eligible: true,
      official_reference: { original_url: "https://digital.gov.eg/", title: "المصدر التجريبي", verification_date: "2026-11-30" },
    } });
  });

  await page.goto("/prepare");
  await page.getByText("قارني بين إجراءات البطاقة", { exact: true }).click();
  const replacement = page.getByRole("article").filter({ hasText: "بطاقتي ضاعت أو اتلفت" });
  await expect(replacement.getByText(missing)).toBeVisible();
  await replacement.getByRole("button", { name: "اختاري الإجراء" }).click();
  await expect(page.getByRole("heading", { name: "خطوات الإجراء" })).toBeVisible();
  await page.getByRole("checkbox", { name: ready }).check();
  await page.getByRole("button", { name: "راجعي الجاهزية" }).click();
  await expect(page.getByRole("button", { name: "طباعة القائمة أو حفظها PDF" })).toBeVisible();

  await page.emulateMedia({ media: "print" });
  const checklist = page.locator(".print-checklist");
  await expect(checklist.getByText(missing)).toBeVisible();
  await expect(checklist.getByText(ready)).toBeVisible();
  await expect(page.getByLabel("العمر بالسنوات (اختياري)")).toBeHidden();
});

test("links the first-job guide to the official application and announcement", async ({ page }) => {
  await page.goto("/first-job");
  await expect(page.getByRole("heading", { name: "شهادة القيد (كعب العمل)" })).toBeVisible();
  await expect(page.getByRole("link", { name: "افتحي مصر الرقمية" })).toHaveAttribute("href", "https://digital.gov.eg/");
  await expect(page.getByRole("link", { name: "إعلان وزارة الاتصالات" })).toHaveAttribute("href", /mcit\.gov\.eg/);
});

test("shows the official source when an online procedure has no verified checklist", async ({ page }) => {
  await page.route("**/api/v1/services", (route) => route.fulfill({ json: { services: [{
    service_slug: "insurance-number-lookup",
    service_name_ar: "الاستعلام عن الرقم التأميني",
    chunk_id: "CHUNK-NOSI-INSURANCE-NUMBER-LOOKUP",
    sub_type: "general",
    required_documents: [],
    source_url: "https://www.nosi.gov.eg/ar/Services/Pages/Info/GetInsuredDetails.aspx",
  }] } }));
  await page.goto("/document-check?service=insurance-number-lookup&procedure=general");
  await expect(page.getByRole("heading", { name: "راجعي متطلبات الإجراء" })).toBeVisible();
  await expect(page.getByRole("link", { name: "افتحي المصدر الرسمي" })).toHaveAttribute("href", /nosi\.gov\.eg/);
  await expect(page.getByRole("button", { name: "راجعي الجاهزية" })).toHaveCount(0);
});
