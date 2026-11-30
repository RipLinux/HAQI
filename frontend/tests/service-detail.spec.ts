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
});

