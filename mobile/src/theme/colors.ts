export type Palette = {
  background: string;
  surface: string;
  surfaceAlt: string;
  text: string;
  textMuted: string;
  border: string;
  accent: string;
  accentText: string;
  accentSoft: string;
  danger: string;
  success: string;
  warning: string;
  info: string;
  inputBackground: string;
  overlay: string;
};

export const lightPalette: Palette = {
  background: '#F6F3F1',
  surface: '#FFFFFF',
  surfaceAlt: '#EFEAE6',
  text: '#1C1B1A',
  textMuted: '#6B6560',
  border: '#DDD6D0',
  accent: '#B3261E',
  accentText: '#FFFFFF',
  accentSoft: '#F6DAD7',
  danger: '#B3261E',
  success: '#2E7D32',
  warning: '#B26A00',
  info: '#1F5FA8',
  inputBackground: '#FFFFFF',
  overlay: 'rgba(0,0,0,0.6)',
};

export const darkPalette: Palette = {
  background: '#121110',
  surface: '#1E1C1B',
  surfaceAlt: '#2A2726',
  text: '#F2EEEB',
  textMuted: '#A39C96',
  border: '#3A3634',
  accent: '#E5534B',
  accentText: '#1A0705',
  accentSoft: '#4A1F1C',
  danger: '#FF8A80',
  success: '#6FCF76',
  warning: '#F2B04D',
  info: '#7FB5F0',
  inputBackground: '#1E1C1B',
  overlay: 'rgba(0,0,0,0.75)',
};
