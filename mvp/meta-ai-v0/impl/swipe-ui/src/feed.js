// U3 API: GET /api/feed?user&seed -> {cards}, POST /api/feedback {user, arxiv_id, signal}.
const SIGNALS = Object.freeze({ like: 'like', dismiss: 'dislike', save: 'save' });

export class Feed {
  // Only LINKED cards carry a code artifact (U3 Card.code_status).
  static hasCode(card) {
    return card.code_status === 'LINKED';
  }

  // RECSYS_SPEC L54 ruling: a code artifact whose license blocks use is filtered; no code passes.
  static passesLicense(card) {
    return !Feed.hasCode(card) || (card.license != null && card.license.state !== 'block');
  }

  // What a card may show about its code: the gate chip, the clean-room notice, and copy actions.
  static codeView(card) {
    if (!Feed.hasCode(card)) return { noCodeFlag: 'No code linked', chip: null, notice: null, copyActions: [] };
    const { license } = card;
    return {
      noCodeFlag: null,
      chip: { label: license.chip.label, state: license.state },
      repo: card.repo,
      url: card.code_url,
      notice: license.clean_room_notice_required
        ? `Clean-room only: ${license.license_name} is copyleft. Do not copy code from ${card.repo} into proprietary code; use it as a dependency or reimplement from the paper.`
        : null,
      copyActions: license.code_actions_enabled ? [{ label: 'Copy clone command', text: `git clone ${card.code_url}.git` }] : [],
    };
  }

  static toDeckCards(apiCards) {
    return apiCards.filter(Feed.passesLicense).map((card) => ({ ...card, id: card.arxiv_id }));
  }

  static async page(api, user, seed) {
    const response = await fetch(`${api}/api/feed?user=${encodeURIComponent(user)}&seed=${seed}`);
    if (!response.ok) throw new Error(`feed ${response.status}`);
    return Feed.toDeckCards((await response.json()).cards);
  }

  static async send(api, user, arxivId, action) {
    const response = await fetch(`${api}/api/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user, arxiv_id: arxivId, signal: SIGNALS[action] }),
    });
    if (!response.ok) throw new Error(`feedback ${response.status}`);
  }
}
