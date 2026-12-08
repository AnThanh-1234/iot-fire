// Bảng màu sáng/tối. Tông xanh nước (Mệnh Thuỷ), đỏ chỉ dùng cho DỪNG và cảnh báo.
export type Theme = typeof light;

export const light = {
  bg: '#eef3f8',
  card: '#ffffff',
  text: '#0f1d2b',
  sub: '#5a6b7c',
  line: '#d8e1ea',
  accent: '#0a6cbd',
  accentSoft: '#e2effa',
  ok: '#13824f',
  okSoft: '#e1f4ea',
  warn: '#a35a00',
  warnSoft: '#fdf0de',
  danger: '#c62828',
  dangerSoft: '#fde8e8',
  input: '#f5f8fb',
};

export const dark: Theme = {
  bg: '#0b1220',
  card: '#131d2e',
  text: '#e6edf5',
  sub: '#93a3b6',
  line: '#24324a',
  accent: '#4aa8f0',
  accentSoft: '#15304a',
  ok: '#43c48a',
  okSoft: '#12301f',
  warn: '#f0a54a',
  warnSoft: '#35260f',
  danger: '#ff5a5a',
  dangerSoft: '#3a1616',
  input: '#0f1828',
};
