// Pure view-model helpers for the paper detail screen (no DOM).

export const BADGE_FOR_STATE = Object.freeze({ allow: 'ALLOWED', flag: 'RESTRICTED', block: 'UNKNOWN' });

export function paperIdFromHash(hash) {
  const m = /^#\/detail\/([^?]+)/.exec(hash || '');
  if (!m) return null;
  try {
    return decodeURIComponent(m[1]);
  } catch {
    return m[1];
  }
}

export function safeHref(url) {
  return typeof url === 'string' && /^https?:\/\//i.test(url) ? url : null;
}

export function cloneUrl(repo) {
  return repo.url.endsWith('.git') ? repo.url : `${repo.url}.git`;
}

export function filesUrl(repo) {
  return `${repo.url.replace(/\/+$/, '')}/tree/${encodeURIComponent(repo.default_branch)}`;
}

export function hasCodeActions(card) {
  return Array.isArray(card.code_actions) && card.code_actions.length > 0;
}

export function buildView(data) {
  const { paper, repos, provenance } = data;
  return {
    paper,
    links: provenance.map((p) => ({ source: p.source, url: p.url })),
    repos: repos.map((card) => ({
      ...card,
      showCodeActions: hasCodeActions(card),
      showNotice: card.clean_room_notice != null,
    })),
    provenance,
    noCode: repos.length === 0,
    handoffHref: `#/handoff/${paper.id}`,
  };
}
