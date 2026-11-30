import { expect, test } from "@playwright/test";

test("keeps an assistant conversation in the same tab and clears it on deletion", async ({ page }) => {
  const sessionId = "test-session";
  const question = "إيه الأوراق المطلوبة عشان أطلع بطاقة رقم قومي؟";
  const answer = "راجعي المستندات المطلوبة لتجديد البطاقة.";

  await page.route("**/api/v1/chat", async (route) => {
    const body = route.request().postDataJSON();
    if (body.question === question) {
      await route.fulfill({ json: {
        session_id: sessionId,
        decision_type: "clarification_needed",
        answer: "هل ده إصدار لأول مرة ولا تجديد؟",
        clarification_options: ["تجديد"],
      } });
      return;
    }

    expect(body).toMatchObject({ question: "تجديد", session_id: sessionId });
    await route.fulfill({ json: { session_id: sessionId, decision_type: "answered", answer } });
  });
  await page.route("**/api/v1/sessions/test-session", async (route) => {
    expect(route.request().method()).toBe("DELETE");
    await route.fulfill({ json: { status: "deleted" } });
  });

  await page.goto("/assistant");
  await page.getByRole("textbox", { name: "سؤالك للمساعد" }).fill(question);
  await page.getByRole("button", { name: /إرسال/ }).click();
  await expect(page.getByRole("button", { name: "تجديد", exact: true })).toBeVisible();

  await page.reload();
  await expect(page.getByText(question, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "تجديد", exact: true }).click();
  await expect(page.getByText(answer, { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "حذف المحادثة", exact: true }).click();
  await page.getByRole("button", { name: "تأكيد حذف المحادثة" }).click();
  await expect(page.getByText(question, { exact: true })).toHaveCount(0);
  await page.reload();
  await expect(page.getByText(answer, { exact: true })).toHaveCount(0);
  await expect(page.getByRole("textbox", { name: "سؤالك للمساعد" })).toBeVisible();
});

test("shows a usable not-found page and navigation on a narrow mobile viewport", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto("/unknown-service-page");
  await expect(page.getByRole("heading", { name: "الصفحة غير موجودة" })).toBeVisible();
  const menu = page.getByRole("button", { name: "القائمة" });
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("link", { name: "اسأل حقي" }).click();
  await expect(page.getByRole("heading", { name: "اسأل حقي" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});

