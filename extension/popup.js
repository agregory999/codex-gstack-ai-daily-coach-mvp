const PAR_BASE_URL =
  "https://objectstorage.us-ashburn-1.oraclecloud.com/p/4rJkpq2r2cbVBdks_LX6gL-qp3CWaYSSmSzdmtGPRQ15L63WHvLpf2PSwGn3sW-c/n/idxhxzdpc23m/b/hackathon-ai-daily-lesson/o/";
const DEFAULT_MANIFEST_URL = `${PAR_BASE_URL}published/manifest.json`;
const STORAGE_KEY = "last_good_lesson";

export function renderLesson(titleNode, abstractNode, distilledNode, linksNode, stepsNode, trustNode, lesson) {
  titleNode.textContent = lesson.title;
  abstractNode.textContent = lesson.learning_abstract || "No abstract available.";
  distilledNode.innerHTML = "";
  for (const point of lesson.distilled_points || []) {
    const li = document.createElement("li");
    li.textContent = point;
    distilledNode.appendChild(li);
  }
  linksNode.innerHTML = "";
  for (const link of lesson.deep_dive_links || []) {
    const li = document.createElement("li");
    const anchor = document.createElement("a");
    anchor.href = link;
    anchor.target = "_blank";
    anchor.rel = "noopener noreferrer";
    anchor.textContent = link;
    li.appendChild(anchor);
    linksNode.appendChild(li);
  }
  stepsNode.innerHTML = "";
  for (const step of lesson.steps || []) {
    const li = document.createElement("li");
    li.textContent = step;
    stepsNode.appendChild(li);
  }
  trustNode.innerHTML = `<strong>Trust Card</strong><br/>Schema: ${lesson.lesson_schema_version}<br/>Sources: ${
    lesson.source_provenance?.length || 0
  }<br/>Lesson ID: ${lesson.id || "unknown"}`;
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

export function parseHistoryObjectNames(payloadText) {
  try {
    const parsed = JSON.parse(payloadText);
    if (Array.isArray(parsed.objects)) {
      return parsed.objects.map((item) => item.name).filter(Boolean);
    }
    if (Array.isArray(parsed.data?.objects)) {
      return parsed.data.objects.map((item) => item.name).filter(Boolean);
    }
  } catch (_error) {
    // Try XML fallback next.
  }

  const names = [];
  const matches = payloadText.matchAll(/<(?:name|Name|key|Key)>([^<]+)<\/(?:name|Name|key|Key)>/g);
  for (const match of matches) {
    names.push(match[1]);
  }
  return names;
}

async function fetchHistoryObjectNames() {
  const listUrl = `${PAR_BASE_URL}?prefix=published/history/&limit=1000`;
  const response = await fetch(listUrl);
  if (!response.ok) {
    throw new Error(`Failed history listing: HTTP ${response.status}`);
  }
  const text = await response.text();
  return parseHistoryObjectNames(text).filter((name) => name.endsWith(".json"));
}

export function extractLessonIdFromHistoryName(historyName) {
  const filename = historyName.split("/").pop() || "";
  const match = filename.match(/^\d{8}T\d{6}\.\d{6}Z-(.+)\.json$/);
  if (match && match[1]) {
    return match[1];
  }
  return null;
}

async function loadLesson() {
  const status = document.getElementById("status");
  const title = document.getElementById("title");
  const abstract = document.getElementById("learning-abstract");
  const distilled = document.getElementById("distilled-points");
  const links = document.getElementById("deep-dive-links");
  const steps = document.getElementById("steps");
  const trust = document.getElementById("trust");
  if (!status || !title || !abstract || !distilled || !links || !steps || !trust) {
    return;
  }

  try {
    const manifest = await fetchJson(DEFAULT_MANIFEST_URL);
    const lesson = await fetchJson(`${PAR_BASE_URL}published/${manifest.current_lesson_id}.json`);
    renderLesson(title, abstract, distilled, links, steps, trust, lesson);
    status.textContent = `Live lesson loaded (${manifest.current_lesson_id}).`;
    await chrome.storage.local.set({ [STORAGE_KEY]: lesson });
  } catch (_error) {
    const cached = await chrome.storage.local.get(STORAGE_KEY);
    const lesson = cached[STORAGE_KEY];
    if (lesson) {
      renderLesson(title, abstract, distilled, links, steps, trust, lesson);
      status.textContent = `Offline mode: showing cached lesson (${lesson.id || "unknown"}).`;
      return;
    }
    status.textContent = "Failed to load lesson and no cache is available.";
  }
}

async function loadRandomPreviousLesson() {
  const status = document.getElementById("status");
  const title = document.getElementById("title");
  const abstract = document.getElementById("learning-abstract");
  const distilled = document.getElementById("distilled-points");
  const links = document.getElementById("deep-dive-links");
  const steps = document.getElementById("steps");
  const trust = document.getElementById("trust");
  if (!status || !title || !abstract || !distilled || !links || !steps || !trust) {
    return;
  }

  try {
    const manifest = await fetchJson(DEFAULT_MANIFEST_URL);
    const currentId = manifest.current_lesson_id;
    const historyNames = await fetchHistoryObjectNames();
    const candidateIds = historyNames
      .map((name) => extractLessonIdFromHistoryName(name))
      .filter((item) => item && item !== currentId);

    if (candidateIds.length === 0) {
      status.textContent = "No previous lessons found yet.";
      return;
    }

    const randomId = candidateIds[Math.floor(Math.random() * candidateIds.length)];
    const lesson = await fetchJson(`${PAR_BASE_URL}published/${randomId}.json`);
    renderLesson(title, abstract, distilled, links, steps, trust, lesson);
    status.textContent = `Random previous lesson loaded (${randomId}).`;
    await chrome.storage.local.set({ [STORAGE_KEY]: lesson });
  } catch (_error) {
    status.textContent = "Could not load random previous lesson.";
  }
}

export function initializePopup() {
  const retry = document.getElementById("retry");
  const randomPrevious = document.getElementById("random-previous");
  if (retry) {
    retry.addEventListener("click", () => {
      loadLesson().catch(() => undefined);
    });
  }
  if (randomPrevious) {
    randomPrevious.addEventListener("click", () => {
      loadRandomPreviousLesson().catch(() => undefined);
    });
  }
  loadLesson().catch(() => undefined);
}

initializePopup();
