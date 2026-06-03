import { describe, expect, it } from "vitest";

import { extractLessonIdFromHistoryName, parseHistoryObjectNames, renderLesson } from "../popup.js";

describe("renderLesson", () => {
  it("renders title, abstract, distilled points, links, and steps", () => {
    const title = document.createElement("h2");
    const abstract = document.createElement("p");
    const distilled = document.createElement("ul");
    const links = document.createElement("ul");
    const steps = document.createElement("ul");
    const trust = document.createElement("div");

    renderLesson(title, abstract, distilled, links, steps, trust, {
      title: "Lesson title",
      id: "2026-06-03-abc123",
      learning_abstract: "You will learn how to extract and apply key blog insights.",
      distilled_points: ["Point one", "Point two"],
      deep_dive_links: ["https://example.com/blog"],
      steps: ["Step one", "Step two"],
      lesson_schema_version: "1",
      source_provenance: [{ title: "x", url: "https://example.com", freshness: "2026-06-03" }],
    });

    expect(title.textContent).toBe("Lesson title");
    expect(abstract.textContent).toContain("extract and apply");
    expect(distilled.children.length).toBe(2);
    expect(links.children.length).toBe(1);
    expect(steps.children.length).toBe(2);
    expect(trust.textContent).toContain("Schema: 1");
    expect(trust.textContent).toContain("Lesson ID: 2026-06-03-abc123");
  });

  it("parses history object names from xml payload with mixed tag case", () => {
    const xmlPayload = `
      <ListBucketResult>
        <objects>
          <Name>published/history/20260603T123000.000000Z-2026-06-03-aaa111.json</Name>
          <Key>published/history/20260603T124500.000000Z-2026-06-03-bbb222.json</Key>
        </objects>
      </ListBucketResult>
    `;
    const names = parseHistoryObjectNames(xmlPayload);
    expect(names).toContain("published/history/20260603T123000.000000Z-2026-06-03-aaa111.json");
    expect(names).toContain("published/history/20260603T124500.000000Z-2026-06-03-bbb222.json");
  });

  it("extracts lesson id from history object name", () => {
    const historyName = "published/history/20260603T123000.000000Z-2026-06-03-abc123.json";
    expect(extractLessonIdFromHistoryName(historyName)).toBe("2026-06-03-abc123");
  });
});
