// Pure view-model helpers for the settings screen (no DOM).

export const AGENTS = Object.freeze([
  { value: 'generic', label: 'Generic (copy a plain prompt)' },
  { value: 'cursor', label: 'Cursor' },
  { value: 'claude_code', label: 'Claude Code' },
  { value: 'codex', label: 'Codex' },
]);

export const SOURCES = Object.freeze([
  { value: 'arxiv', label: 'arXiv' },
  { value: 'hf', label: 'Hugging Face Papers' },
  { value: 'openalex', label: 'OpenAlex' },
  { value: 's2', label: 'Semantic Scholar' },
  { value: 'github', label: 'GitHub' },
]);

export const FEED_SIZE_MIN = 1;
export const FEED_SIZE_MAX = 50;
export const DELETE_WORD = 'DELETE';
export const STALE_HOURS = 48;

export function draftFromSettings(settings) {
  return {
    default_agent: settings.default_agent,
    exploration_on: settings.exploration_on === true,
    feed_size: String(settings.feed_size),
    sources_on: [...settings.sources_on],
  };
}

export function parseFeedSize(text) {
  const clean = String(text ?? '').trim();
  if (!/^\d+$/.test(clean)) return null;
  const n = Number(clean);
  return n >= FEED_SIZE_MIN && n <= FEED_SIZE_MAX ? n : null;
}

export function settingsFromDraft(draft) {
  const feedSize = parseFeedSize(draft.feed_size);
  if (feedSize === null) return { error: `Feed size must be a whole number from ${FEED_SIZE_MIN} to ${FEED_SIZE_MAX}.` };
  if (!AGENTS.some((a) => a.value === draft.default_agent)) return { error: 'Pick a default agent.' };
  return {
    settings: {
      default_agent: draft.default_agent,
      exploration_on: draft.exploration_on === true,
      feed_size: feedSize,
      sources_on: SOURCES.map((s) => s.value).filter((v) => draft.sources_on.includes(v)),
    },
  };
}

export function toggleSource(draft, source, on) {
  const rest = draft.sources_on.filter((s) => s !== source);
  return { ...draft, sources_on: on ? [...rest, source] : rest };
}

export function ageLabel(finishedAt, now = new Date()) {
  const then = Date.parse(finishedAt);
  if (Number.isNaN(then)) return '';
  const minutes = Math.max(0, Math.round((now.getTime() - then) / 60000));
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} h ago`;
  return `${Math.round(hours / 24)} days ago`;
}

export function ingestRows(status, now = new Date()) {
  return SOURCES.map(({ value, label }) => {
    const line = status.by_source?.[value] ?? null;
    if (!line) return { source: value, label, never: true };
    return {
      source: value,
      label,
      never: false,
      finishedAt: line.finished_at,
      age: ageLabel(line.finished_at, now),
      papersNew: line.papers_new,
      papersDup: line.papers_dup,
      requests: line.requests,
      requestCap: line.request_cap,
      stoppedByBudget: line.stopped_by_budget === true,
      error: typeof line.error === 'string' && line.error ? line.error : null,
    };
  });
}

export function buildView({ settings, status }, now = new Date()) {
  const rows = ingestRows(status, now);
  return {
    draft: draftFromSettings(settings),
    rows,
    neverRun: rows.every((r) => r.never),
    stale: status.stale === true,
  };
}

export function exportFilename(now = new Date()) {
  return `lasse-export-${now.toISOString().slice(0, 10)}.json`;
}

export function exportCounts(text) {
  try {
    const data = JSON.parse(text);
    return { swipeEvents: data.swipe_events.length, feeds: data.feeds.length, handoffOutcomes: data.handoff_outcomes.length };
  } catch {
    return null;
  }
}
