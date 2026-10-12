import { SwipeDeck } from './SwipeDeck.js';
import { Feed } from './feed.js';
import { cssVariables, designTokens } from './designTokens.js';
import { createLiveAnnouncer, describeCardPosition, prefersReducedMotion } from './accessibility.js';
import { getActionForDirection } from './gestures.js';

const params = new URLSearchParams(location.search);
const api = params.get('api') || 'http://127.0.0.1:8000';
const user = params.get('user') || 'justin';

for (const [name, value] of Object.entries(cssVariables())) document.documentElement.style.setProperty(name, value);

const deckEl = document.getElementById('deck');
const statusEl = document.getElementById('status');
const nodes = new Map();
const seen = new Set();
let seed = 0;
let swiped = 0;
let loading = false;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

export function codeRow(card) {
  const view = Feed.codeView(card);
  const row = el('div', 'code');
  if (view.noCodeFlag) {
    row.append(el('span', 'chip nocode', view.noCodeFlag));
    return row;
  }
  const link = el('a', '', view.repo);
  link.href = view.url;
  link.target = '_blank';
  link.rel = 'noopener';
  row.append(el('span', `chip ${view.chip.state}`, view.chip.label), link);
  for (const action of view.copyActions) {
    const button = el('button', 'copy', action.label);
    button.type = 'button';
    button.addEventListener('click', () => navigator.clipboard.writeText(action.text));
    row.append(button);
  }
  if (view.notice) row.append(el('p', 'notice', view.notice));
  return row;
}

function renderCard(card) {
  const node = el('article', 'card');
  node.dataset.id = card.id;
  const authors = card.authors.length > 3 ? `${card.authors.slice(0, 3).join(', ')} et al.` : card.authors.join(', ');
  const arxiv = el('a', '', `arXiv:${card.arxiv_id}`);
  arxiv.href = card.abs_url;
  arxiv.target = '_blank';
  arxiv.rel = 'noopener';
  const meta = el('p', 'meta');
  meta.append(arxiv, ` · ${card.categories.join(' ') || card.source}`);
  node.append(el('span', 'overlay'), el('h2', '', card.title), el('p', 'meta', authors), meta,
    el('p', 'abstract', card.abstract), codeRow(card));
  return node;
}

const effects = {
  applyDragTransform(id, dx, dy, rot, overlay) {
    const node = nodes.get(id);
    node.style.transform = `translate(${dx}px, ${dy}px) rotate(${rot}deg)`;
    node.querySelector('.overlay').textContent = overlay || '';
  },
  clearDragTransform(id) {
    const node = nodes.get(id);
    node.style.transform = '';
    node.querySelector('.overlay').textContent = '';
  },
  flyOff(id, direction) {
    const node = nodes.get(id);
    node.querySelector('.overlay').textContent = getActionForDirection(direction);
    if (prefersReducedMotion()) return undefined;
    const [x, y] = { right: [1.5, 0], left: [-1.5, 0], up: [0, -1.5] }[direction];
    node.classList.add('flying');
    node.style.transform = `translate(${x * innerWidth}px, ${y * innerHeight}px)`;
    return new Promise((resolve) => setTimeout(resolve, designTokens.motion.flyOffMs));
  },
  removeCard(id) {
    nodes.get(id).remove();
    nodes.delete(id);
  },
  reconcile(windowCards) {
    for (const card of windowCards) {
      if (!nodes.has(card.id)) {
        const node = renderCard(card);
        nodes.set(card.id, node);
        deckEl.append(node);
      }
    }
    const top = deck.getTopCard();
    statusEl.textContent = top
      ? describeCardPosition(swiped, swiped + deck.size(), top.title)
      : loading ? 'Loading more papers…' : 'No more papers right now.';
  },
};

const deck = new SwipeDeck({
  config: { animation: prefersReducedMotion() ? 'instant' : 'smooth' },
  effects,
  announcer: createLiveAnnouncer(document.getElementById('live')),
  onSwipe: (direction, card) => {
    Feed.send(api, user, card.arxiv_id, getActionForDirection(direction)).catch((e) => console.error(e));
  },
  onCardLeftScreen: () => {
    swiped += 1;
  },
  onExpand: (card) => nodes.get(card.id).classList.toggle('expanded'),
  onNeedMore: () => loadPage(),
});

async function loadPage() {
  if (loading) return;
  loading = true;
  try {
    const fresh = (await Feed.page(api, user, seed++)).filter((card) => !seen.has(card.id));
    fresh.forEach((card) => seen.add(card.id));
    loading = false;
    deck.appendPage(fresh);
  } catch (e) {
    loading = false;
    statusEl.textContent = `Could not reach the feed at ${api}.`;
    console.error(e);
  }
}

deckEl.addEventListener('pointerdown', (e) => {
  const node = e.target.closest('.card');
  if (e.target.closest('a, button') || !node || !deck.pointerDown(node.dataset.id, e.clientX, e.clientY, e.timeStamp)) return;
  node.setPointerCapture(e.pointerId);
});
deckEl.addEventListener('pointermove', (e) => deck.pointerMove(e.clientX, e.clientY, e.timeStamp));
deckEl.addEventListener('pointerup', (e) => deck.pointerUp(e.clientX, e.clientY, e.timeStamp));
deckEl.addEventListener('pointercancel', (e) => deck.pointerUp(e.clientX, e.clientY, Infinity));
deckEl.addEventListener('keydown', (e) => {
  if (deck.keyAction(e.key)) e.preventDefault();
});
for (const button of document.querySelectorAll('[data-direction]')) {
  button.addEventListener('click', () => deck.swipeProgrammatically(button.dataset.direction));
}

loadPage();
