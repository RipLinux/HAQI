import { expect, test } from "@playwright/test";

test("distinguishes a missing service from a temporary connection failure", async ({ page }) => {
  await page.route("**/api/v1/services/unknown", (route) => route.fulfill({ status: 404 }));
  await page.goto("/services/unknown");
  await expect(page.getByRole("heading", { name: "الخدمة غير موجودة" })).toBeVisible();
  await expect(page.getByRole("button", { name: "إعادة المحاولة" })).toHaveCount(0);

  let requests = 0;
  await page.route("**/api/v1/services/national-id", (route) => {
    requests += 1;
    if (requests === 1) return route.fulfill({ status: 503 });
    return route.fulfill({ json: { procedures: [{
      chunk_id: "national-id-renewal",
      service_slug: "national-id",
      service_name_ar: "بطاقة الرقم القومي",
      sub_type: "renewal",
      service_category: "الأحوال المدنية",
    }] } });
  });
  await page.goto("/services/national-id");
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("button", { name: "إعادة المحاولة" }).click();
  await expect(page.getByRole("heading", { name: "بطاقة الرقم القومي" })).toBeVisible();
  expect(requests).toBe(2);
  const report = page.getByRole("link", { name: "بلّغي عن معلومة قديمة على GitHub" });
  const reportUrl = new URL((await report.getAttribute("href"))!);
  expect(reportUrl.pathname).toBe("/RipLinux/HAQI/issues/new");
  expect(reportUrl.searchParams.get("body")).toContain("procedure=national-id-renewal");
});


test("copies a link to the selected procedure so it can be opened directly", async ({ page, context }) => {
  const baseProcedure = {
    service_slug: "national-id",
    service_name_ar: "بطاقة الرقم القومي",
    service_category: "الأحوال المدنية",
  };

  await context.route("**/api/v1/services/national-id", (route) => route.fulfill({
    json: { procedures: [
      { ...baseProcedure, chunk_id: "id-first-time", sub_type: "first_time", required_documents: ["شهادة الميلاد"] },
      { ...baseProcedure, chunk_id: "id-renewal", sub_type: "renewal", required_documents: ["البطاقة القديمة"] },
    ] },
  }));
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/services/national-id");
  await page.getByRole("checkbox", { name: "شهادة الميلاد" }).check();
  await page.getByRole("button", { name: "تجديد", exact: true }).click();
  await expect(page.getByRole("checkbox", { name: "البطاقة القديمة" })).not.toBeChecked();
  await page.getByRole("button", { name: "نسخ رابط الإجراء" }).click();
  await expect(page.getByRole("status")).toHaveText("تم نسخ رابط الإجراء.");

  const sharedUrl = await page.evaluate(() => navigator.clipboard.readText());
  expect(new URL(sharedUrl).searchParams.get("procedure")).toBe("id-renewal");
  const recipient = await context.newPage();
  await recipient.goto(sharedUrl);
  await expect(recipient.getByRole("button", { name: "تجديد", exact: true })).toHaveAttribute("aria-pressed", "true");
  await recipient.reload();
  await expect(recipient.getByRole("checkbox", { name: "البطاقة القديمة" })).toBeVisible();
});
