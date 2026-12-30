import { expect, test } from "@playwright/test";

test("the queue leads to a claim in full", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("row")).toHaveCount(26);
  await page.getByRole("link", { name: "CLM-1001" }).click();
  await expect(page.getByText("My flight home from Rome")).toBeVisible();
  await expect(page.getByText("No decision yet")).toBeVisible();
});

test("a payout over the limit is paid once a handler signs off", async ({
  page,
  request,
}) => {
  const claim = "/api/claims/CLM-1003";
  await request.post(`${claim}/start`);
  await request.post(`${claim}/decision`, {
    data: {
      decision: "approve",
      payout: 3750,
      reasons: "Covered.",
      policy_section: "7. Emergency Medical",
    },
  });
  const early = await request.post(`${claim}/payment`, {
    data: { amount: 3750 },
  });
  expect(early.status()).toBe(409);

  await page.goto("/#/claims/CLM-1003");
  await expect(page.getByText("Payment is on hold")).toBeVisible();
  await page.getByRole("combobox").selectOption({ label: "Dana Whitfield" });
  await page.getByRole("button", { name: "Sign off and pay" }).click();
  await expect(
    page.getByText("Paid $3,750.00, signed off by Dana Whitfield"),
  ).toBeVisible();
});
