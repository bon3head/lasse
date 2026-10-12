/**
 * Design tokens - Material M3 + Astryx
 * Cards, chips, sheets, toasts
 */
export const tokens = Object.freeze({
  card: Object.freeze({ radius: 16, elevation: 2, padding: 16 }),
  chip: Object.freeze({
    allow: Object.freeze({ bg: '#e6f4ea', fg: '#137333' }),
    flag: Object.freeze({ bg: '#fef7e0', fg: '#b06000' }),
    block: Object.freeze({ bg: '#fce8e6', fg: '#a50e0e' }),
  }),
  motion: Object.freeze({ durationMs: 200, easing: 'cubic-bezier(0.2,0,0,1)' }),
});

export const HARD_DOM_CAP_REEXPORT = 30;
