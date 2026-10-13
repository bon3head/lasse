// The only file in the UI allowed to hold color and spacing literals.
const color = Object.freeze({
  page: '#f4f1ea',
  surface: '#ffffff',
  text: '#1c1b1f',
  textMuted: '#4a4458',
  accent: '#0b57d0',
  onAccent: '#ffffff',
  outline: '#79747e',
});

const license = Object.freeze({
  allow: Object.freeze({ foreground: '#0d652d', background: '#e6f4ea' }),
  flag: Object.freeze({ foreground: '#8a4b00', background: '#fef7e0' }),
  block: Object.freeze({ foreground: '#a50e0e', background: '#fce8e6' }),
});

const noCode = Object.freeze({ foreground: '#3c4043', background: '#e8eaed' });

export const designTokens = Object.freeze({
  color,
  space: Object.freeze({ line: 1, xs: 4, sm: 8, md: 16, lg: 24 }),
  font: Object.freeze({ small: 13, body: 15, title: 20 }),
  card: Object.freeze({ cornerRadiusPx: 16, widthPx: 420, heightPx: 560 }),
  chip: Object.freeze({ license, noCode, cornerRadiusPx: 8 }),
  sheet: Object.freeze({ maxWidthPx: 480 }),
  toast: Object.freeze({ displayDurationMs: 2500, foreground: '#f2f2f2', background: '#313033' }),
  motion: Object.freeze({ flyOffMs: 220 }),
});

export const a11yPairs = Object.freeze([
  { name: 'text on surface', foreground: color.text, background: color.surface },
  { name: 'muted text on surface', foreground: color.textMuted, background: color.surface },
  { name: 'text on page', foreground: color.text, background: color.page },
  { name: 'muted text on page', foreground: color.textMuted, background: color.page },
  { name: 'accent link on surface', foreground: color.accent, background: color.surface },
  { name: 'button label on accent', foreground: color.onAccent, background: color.accent },
  { name: 'license allow chip', ...license.allow },
  { name: 'license flag chip', ...license.flag },
  { name: 'license block chip', ...license.block },
  { name: 'no-code flag', ...noCode },
  { name: 'toast', foreground: designTokens.toast.foreground, background: designTokens.toast.background },
]);

export function cssVariables() {
  const px = (n) => `${n}px`;
  const vars = {};
  for (const [k, v] of Object.entries(color)) vars[`--color-${k}`] = v;
  for (const [k, v] of Object.entries(license)) {
    vars[`--chip-${k}-fg`] = v.foreground;
    vars[`--chip-${k}-bg`] = v.background;
  }
  vars['--chip-nocode-fg'] = noCode.foreground;
  vars['--chip-nocode-bg'] = noCode.background;
  for (const [k, v] of Object.entries(designTokens.space)) vars[`--space-${k}`] = px(v);
  for (const [k, v] of Object.entries(designTokens.font)) vars[`--font-${k}`] = px(v);
  vars['--card-radius'] = px(designTokens.card.cornerRadiusPx);
  vars['--card-width'] = px(designTokens.card.widthPx);
  vars['--card-height'] = px(designTokens.card.heightPx);
  vars['--chip-radius'] = px(designTokens.chip.cornerRadiusPx);
  vars['--fly-off-ms'] = `${designTokens.motion.flyOffMs}ms`;
  return vars;
}
