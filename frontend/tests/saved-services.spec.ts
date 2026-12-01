import { expect, test } from "@playwright/test";

test("keeps saved services across reload and removes them from the saved list", async ({ page }) => {
  const nationalId = {
    service_slug: "national-id",
    service_name_ar: "بطاقة الرقم القومي",
    service_category: "الأحوال المدنية",
    chunk_id: "id-renewal",
    sub_type: "renewal",
  };
  await page.route("**/api/v1/services/national-id", (route) => route.fulfill({
    json: { procedures: [nationalId] },
  }));
  await page.route("**/api/v1/services", (route) => route.fulfill({
    json: { services: [
      nationalId,
      { service_slug: "birth-certificate", service_name_ar: "شهادة الميلاد", service_category: "الأحوال المدنية" },
    ] },
  }));

  await page.goto("/services/national-id");
  const save = page.getByRole("button", { name: "حفظ الخدمة" });
  await save.click();
  await expect(save).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await expect(save).toHaveAttribute("aria-pressed", "true");

  await page.getByRole("link", { name: "خدماتي المحفوظة" }).click();
  await expect(page.getByRole("heading", { name: "خدماتي المحفوظة" })).toBeVisible();
  const card = page.locator('.service-card[href="/services/national-id"]');
  await expect(card).toBeVisible();
  await expect(page.locator(".service-card")).toHaveCount(1);
  await card.click();
  await save.click();
  await expect(save).toHaveAttribute("aria-pressed", "false");
  await page.getByRole("link", { name: "خدماتي المحفوظة" }).click();
  await expect(page.getByText(/لسه ما حفظتيش أي خدمة/)).toBeVisible();
  await page.getByRole("link", { name: "كل الخدمات" }).click();
  await expect(page.locator(".service-card")).toHaveCount(2);
});
