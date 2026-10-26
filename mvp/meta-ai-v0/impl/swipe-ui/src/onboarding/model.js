// Pure onboarding logic: no DOM, no network. Tested with node --test.
export const MIN_SEEDS = 3;
export const MAX_SEEDS = 5;

// Finish is allowed for 3 to 5 distinct, non-empty seed ids and nothing else.
export function canFinish(seeds) {
  if (!Array.isArray(seeds)) return false;
  if (!seeds.every((id) => typeof id === 'string' && id !== '')) return false;
  if (new Set(seeds).size !== seeds.length) return false;
  return seeds.length >= MIN_SEEDS && seeds.length <= MAX_SEEDS;
}

export function finishHint(seeds) {
  const n = Array.isArray(seeds) ? seeds.length : 0;
  if (n < MIN_SEEDS) {
    const need = MIN_SEEDS - n;
    return `Pick ${need} more seed paper${need === 1 ? '' : 's'} to finish (${MIN_SEEDS} to ${MAX_SEEDS} needed).`;
  }
  if (n > MAX_SEEDS) return `Remove ${n - MAX_SEEDS} seed paper${n - MAX_SEEDS === 1 ? '' : 's'}; ${MAX_SEEDS} is the most.`;
  return `${n} seed papers picked.`;
}

export function initialState() {
  return { topics: [], seeds: [], titles: {} };
}

export function toggleTopic(state, topic) {
  const topics = state.topics.includes(topic) ? state.topics.filter((t) => t !== topic) : [...state.topics, topic];
  return { ...state, topics };
}

export function addSeed(state, paper) {
  if (state.seeds.includes(paper.id) || state.seeds.length >= MAX_SEEDS) return state;
  return { ...state, seeds: [...state.seeds, paper.id], titles: { ...state.titles, [paper.id]: paper.title } };
}

export function removeSeed(state, id) {
  if (!state.seeds.includes(id)) return state;
  return { ...state, seeds: state.seeds.filter((s) => s !== id) };
}

export function toggleSeed(state, paper) {
  return state.seeds.includes(paper.id) ? removeSeed(state, paper.id) : addSeed(state, paper);
}

export function buildPayload(state) {
  return { topics: [...state.topics], seed_paper_ids: [...state.seeds] };
}

export function searchPath(query, topics) {
  const params = new URLSearchParams();
  params.set('q', query || '');
  if (topics && topics.length) params.set('topics', topics.join(','));
  return `/api/v2/papers/search?${params.toString()}`;
}
