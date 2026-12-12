// DSCons brand for the robot explainer (first made for demo D8 "VRF hay Chiller"). Colours from the DSCons brand: #005082 (main), #64C8DC (large accents
// only), #EBF5FA (very light), white. Font Arial (system font on this Windows machine). The official logo is an image
// (assets/logo/, never retyped); the 3D mark below is not used in the film, only on the internal character sheet.
window.BRAND = {
  name: 'DSCons',
  wordmark: ['DSCons', ''],               // not printed in the film: the film shows the official logo image
  tagline: ['Công trình anh chị ', 'dùng hệ nào?'],   // the end card's question back to the viewer: write it for each video
  cta: 'Kể mình nghe nhé',
  logo: { dark: '../assets/logo/08_DSCons_XepNgang_AmBan-2Mau_KhongNen.png', symbol: '../assets/logo/02_DSCons_BieuTrung_AmBan-2Mau_KhongNen.png' },
  draftNote: 'Bản thử – nội dung chờ kiểm',
  aiNote: 'Nhân vật hoạt hình và sơ đồ do AI dựng, chỉ để minh họa',
  mark: { arcs: 3, sweep: 70, emblem: 'drop', emblemRotate: 0 },
  colors: {
    accent: '#64C8DC', accentSoft: '#EBF5FA',   // DSCons light blue (large accents), very light blue
    bg: '#012A45', glow: '#005082',             // deep shade of DSCons blue, DSCons blue halo
    panel: '#02324F', line: '#2A6C94',          // card glass and hairlines
    ink: '#FFFFFF', mute: '#EBF5FA', danger: '#EBF5FA',
  },
  fonts: { display: 'Arial', mono: 'Arial' },
  web: {
    lang: 'vi', title: 'DSCons · bản thử', tag: 'Bản thử',
    headline: ['Câu hỏi của video', '?'],   // landing page only (hero loop), not in the film
    text: 'Bản thử, nội dung chờ kiểm.',
    placeholder: '', button: '', note: 'Bản thử – nội dung chờ kiểm',
    formAction: '',
  },
};
