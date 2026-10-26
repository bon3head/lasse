// Pure view-model helpers for the saved library screen (no DOM).

export const SORTS = Object.freeze([
  { value: 'saved_at', label: 'Date saved' },
  { value: 'listed_at', label: 'Date listed' },
]);
export const ORDERS = Object.freeze([
  { value: 'desc', label: 'Newest first' },
  { value: 'asc', label: 'Oldest first' },
]);
export const DEFAULT_QUERY = Object.freeze({ sort: 'saved_at', order: 'desc', q: '' });

export function normalizeQuery(query = {}) {
  const sort = SORTS.some((s) => s.value === query.sort) ? query.sort : DEFAULT_QUERY.sort;
  const order = ORDERS.some((o) => o.value === query.order) ? query.order : DEFAULT_QUERY.order;
  return { sort, order, q: typeof query.q === 'string' ? query.q : '' };
}

export function libraryUrl(base, query) {
  const { sort, order, q } = normalizeQuery(query);
  const params = new URLSearchParams({ sort, order });
  if (q.trim() !== '') params.set('q', q.trim());
  return `${String(base || '').replace(/\/+$/, '')}/api/v2/library?${params}`;
}

export function handoffHash(paperId) {
  return `#/handoff/${encodeURIComponent(paperId)}`;
}

export function shortDate(value) {
  const m = /^(\d{4}-\d{2}-\d{2})/.exec(String(value ?? ''));
  return m ? m[1] : String(value ?? '');
}

export function buildView(data, query) {
  if (!data || !Array.isArray(data.items)) throw new Error('library response has no items');
  const items = data.items.map((item) => {
    const { paper } = item;
    if (!paper || typeof paper.id !== 'string' || typeof paper.title !== 'string') throw new Error('library item has no paper');
    return {
      id: paper.id,
      title: paper.title,
      authors: Array.isArray(paper.authors) ? paper.authors : [],
      abstract: typeof paper.abstract === 'string' ? paper.abstract : '',
      listedAt: shortDate(paper.listed_at),
      savedAt: shortDate(item.saved_at),
      handoffHash: handoffHash(paper.id),
    };
  });
  const q = normalizeQuery(query);
  let state = 'normal';
  if (items.length === 0) state = q.q.trim() === '' ? 'empty' : 'no-match';
  return { items, query: q, state };
}
