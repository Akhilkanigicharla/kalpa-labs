// Kalpa design tokens (00-hq/design/tokens.css, copied in ../vendor/tokens.css) as React Native colours.
// World colour --l2 (b2 river). Keep in step with tokens.css: test/theme.test.js reads that file and compares.
export const COLORS = {
  light: { bg: '#F2EEE3', panel: '#FCFAF4', fg: '#1E2A1F', muted: '#5A6152', rule: '#DCD5C3', soft: '#E9E3D3',
    accent: '#2F6A3A', accentFg: '#FFFFFF', madder: '#8A4A28', gold: '#C38E12', flame: '#B35E26', world: '#2F6F78', onWorld: '#FFFFFF' },
  dark: { bg: '#0F1912', panel: '#16231A', fg: '#ECE7D8', muted: '#A8B39B', rule: '#2A3A2D', soft: '#1D2C21',
    accent: '#8FCB8C', accentFg: '#0F1912', madder: '#D98B5F', gold: '#E8B64A', flame: '#E5925A', world: '#6FC2CB', onWorld: '#0F1912' },
};
// onWorld: text on the river colour. White on light #2F6F78 (5.7:1), near-black on dark #6FC2CB (8.8:1).
export const TAP = 48; // every control is at least 48 px tall (UX pattern: thumb-size targets)
