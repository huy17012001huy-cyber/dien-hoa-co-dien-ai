// The one file to edit for a new film: which systems to show, on-screen text, cursor colours. Everything else
// (laser, glowing wireframe, cursors, camera) follows from these values and from scene/elements.json.
export const CONFIG = {
  showLogo: false,             // Chỉ bật khi người dùng yêu cầu dùng logo.
  // Chapters in order: [system key, title on screen]. The key must appear as "sys" in scene/elements.json; build_scene.py
  // prints how many elements each system has, and a chapter whose system has no elements shows nothing.
  chapters: [
    ['air', 'Ống gió điều hòa'],
    ['chw', 'Nước lạnh điều hòa'],
    ['water', 'Cấp nước'],
    ['drain', 'Thoát nước'],
    ['fire', 'Phòng cháy chữa cháy'],
    ['elec', 'Điện'],
  ],
  chapterSeconds: 6,           // length of one chapter
  cursors: 28,                 // size of the swarm
  cursorColours: ['#1F6FE0', '#0E9CB3', '#7B48C8', '#D52A22', '#E07F00', '#13985F', '#005082', '#C2185B', '#00897B', '#6D4C41'],
  labels: { chapter: 'HỆ', finish: 'HOÀN THIỆN' },    // "HỆ 2 / 6" chip, and the chip while each system is lit
  // Closing card (sample text of the DSCons course: replace it with your own course name and audience)
  end: { title: 'Mô hình Cơ Điện', sub: 'Bản trình diễn dự án', cta: 'Xem mô hình' },
  ctaSecondsAfterCard: 3.51,   // card appears at END_IN; the button is pressed this long after it. Set it to the music drop.
};

// Timeline derived from the chapters (seconds). 6 chapters of 6 s give the 60 s film.
const n = CONFIG.chapters.length, CH_LEN = CONFIG.chapterSeconds;
const CH0 = 4.6, OVER0 = CH0 + n * CH_LEN, GLOW0 = OVER0 + 0.6, GLOW1 = GLOW0 + 2.0, SPOT0 = GLOW1 + 0.4, SPOT_LEN = 1.2;
const END_IN = SPOT0 + n * SPOT_LEN + 1.4;
export const TL = {
  SCAN0: 2.4, SCAN1: 4.6,                       // laser lays down the architecture
  CH0, CH_LEN, OVER0,                            // chapters, then the swarm flocks
  GLOW0, GLOW1,                                  // glow sweep over the finished model
  SPOT0, SPOT_LEN,                               // each system lit in turn
  END_IN,                                        // closing card (the corner logo watermark must fade out before this)
  CTA_CLICK: END_IN + CONFIG.ctaSecondsAfterCard,
  DURATION: END_IN + 7.8,
};
