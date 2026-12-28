import { expect, test } from "@playwright/test";

test("visible links have accessible names and visible images declare alternative text", async ({ page }) => {
  await page.goto("/");
  const audit = await page.evaluate(() => {
    const hasReferencedName = (element: Element) => {
      const ids = element.getAttribute("aria-labelledby")?.split(/\s+/) ?? [];
      return ids.some((id) => Boolean(document.getElementById(id)?.textContent?.trim()));
    };
    const links = Array.from(document.querySelectorAll("a")).filter((element) => {
      if (!element.getClientRects().length) return false;
      const name = element.getAttribute("aria-label")?.trim()
        || element.getAttribute("title")?.trim()
        || element.textContent?.trim();
      return !(name || hasReferencedName(element));
    }).map((element) => ({ href: element.getAttribute("href"), id: element.id }));
    const imagesWithoutAlt = Array.from(document.querySelectorAll("img"))
      .filter((element) => element.getClientRects().length && !element.hasAttribute("alt"))
      .map((element) => ({ src: element.getAttribute("src"), id: element.id }));
    return { links, imagesWithoutAlt };
  });
  expect(audit.links, JSON.stringify(audit.links)).toEqual([]);
  expect(audit.imagesWithoutAlt, JSON.stringify(audit.imagesWithoutAlt)).toEqual([]);
});
