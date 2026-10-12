export const designTokens = Object.freeze({
  card: Object.freeze({
    cornerRadiusPx: 16,
    elevation: 2,
    paddingPx: 16,
  }),
  chip: Object.freeze({
    license: Object.freeze({
      allow: Object.freeze({ foreground: '#137333', background: '#e6f4ea' }),
      flag: Object.freeze({ foreground: '#7a4e00', background: '#fef7e0' }),
      block: Object.freeze({ foreground: '#a50e0e', background: '#fce8e6' }),
    }),
  }),
  sheet: Object.freeze({ maxWidthPx: 640 }),
  toast: Object.freeze({ displayDurationMs: 4000 }),
});

export const tokens = designTokens;

export const a11yPairs = [
  { name: 'body on surface', foreground: '#1a1a1a', background: '#ffffff' },
  { name: 'primary on surface', foreground: '#0b57d0', background: '#ffffff' },
  { name: 'on primary', foreground: '#ffffff', background: '#0b57d0' },
  { name: 'chip allow', foreground: '#137333', background: '#e6f4ea' },
  { name: 'chip flag', foreground: '#7a4e00', background: '#fef7e0' },
  { name: 'chip block', foreground: '#a50e0e', background: '#fce8e6' },
  { name: 'muted on surface', foreground: '#5f6368', background: '#ffffff' },
];

export const HARD_DOM_CAP_REEXPORT = 30;
