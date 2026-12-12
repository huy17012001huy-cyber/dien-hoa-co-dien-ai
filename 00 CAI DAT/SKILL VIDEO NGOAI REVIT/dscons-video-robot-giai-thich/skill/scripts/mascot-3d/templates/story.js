// D8 "VRF hay Chiller" (bản thử): what each scene says and shows, and when. film/index.html stages it.
// Scene order: hook (the owner's question) → reveal (Gió and the DSCons logo, on the drop) → action (VRF diagram) →
// result (Chiller diagram) → features (four things to weigh) → benefits (recap card) → end (the question back, logo).
// MUSIC: tools/place-lines.py sets the drop from the voice, then music.py writes the measured beat and drop.
// word(id, k, nth) = start of a word of line id (index, or the first word starting with that text; nth = which one).
// Every claim on screen is a line of data/facts.md, waiting for Sếp.
window.MUSIC = { beat: 0.5001, drop: 8.0 };

window.STORY = ({ DROP, word, VO }) => {
  const start = (id) => VO[id].at, end = (id) => VO[id].at + VO[id].dur;
  return {
    duration: 52.3,
    scenes: { reveal: DROP - 1.8, action: start('M03') - 0.5, result: start('M05') - 0.5, features: start('M07') - 0.5, benefits: start('M08') - 0.5, end: start('M09') - 0.5 },

    hook: {
      headline: { line: 'M01', words: 'VRF hay Chiller?', from: 9, acc: [0, 2] },
      card: { title: 'chủ đầu tư hỏi', question: 'Tòa nhà này dùng hệ nào?', options: ['VRF', 'Chiller'], optionsAt: [word('M01', 'vrf'), word('M01', 'chiller')] },
    },
    reveal: { title: ['VRF hay ', 'Chiller?'] },

    vrf: {
      title: 'VRF · hệ dùng gas lạnh',
      headlines: [
        { line: 'M03', words: 'VRF: nhiều dàn lạnh, một hệ gas', acc: [0] },
        { line: 'M04', words: 'Hợp tòa nhà vừa, nhiều phòng', from: 2, acc: [] },
      ],
      labels: { outdoor: 'Dàn nóng', indoor: 'Dàn lạnh', pipe: 'Ống gas lạnh' },
      zonesAt: word('M03', 'mỗi'),
      items: [
        { big: 'Nhiều dàn lạnh', small: 'chung một hệ ống gas', at: word('M03', 'nhiều') },
        { big: 'Bật tắt riêng', small: 'theo từng khu', at: word('M03', 'mỗi') },
        { big: 'Không vòng nước', small: 'không cần ống nước lạnh', at: word('M03', 'không') },
        { big: 'Hợp tòa nhà vừa', small: 'nhiều phòng, giờ dùng khác nhau', at: word('M04', 'hợp') },
      ],
    },

    chiller: {
      title: 'Chiller · hệ nước lạnh',
      headlines: [
        { line: 'M05', words: 'Chiller: máy làm lạnh nước', acc: [0] },
        { line: 'M06', words: 'Hợp tòa nhà lớn, tải lớn và đều', from: 7, acc: [] },
      ],
      labels: { chiller: 'Chiller', plant: 'Phòng máy', tower: 'Tháp giải nhiệt', ahu: 'AHU', fcu: 'FCU', water: 'Nước lạnh' },
      waterAt: word('M05', 'nước', 1), ahuAt: word('M05', 'ahu'), fcuAt: word('M05', 'fcu'), plantAt: word('M06', 'phòng'), towerAt: word('M06', 'tháp'),
      items: [
        { big: 'AHU', small: 'tủ xử lý không khí', at: word('M05', 'ahu') },
        { big: 'FCU', small: 'dàn quạt lạnh trong phòng', at: word('M05', 'fcu') },
        { big: 'Phòng máy trung tâm', small: 'đặt máy Chiller', at: word('M06', 'phòng') },
        { big: 'Hợp tòa nhà lớn', small: 'tải lạnh lớn và đều', at: word('M06', 'hợp') },
        { big: 'Tháp giải nhiệt', small: 'với loại giải nhiệt nước', at: word('M06', 'tháp') },
      ],
    },

    // the four things to weigh: each card lands on its word; visual: size | zones | plant | team
    features: [
      { title: 'Quy mô tòa nhà', visual: 'size', at: word('M07', 'quy') },
      { title: 'Cách dùng từng khu', visual: 'zones', at: word('M07', 'cách') },
      { title: 'Chỗ đặt phòng máy', visual: 'plant', at: word('M07', 'chỗ') },
      { title: 'Đội vận hành', visual: 'team', at: word('M07', 'đội') },
    ],
    featuresHeadline: { line: 'M07', words: 'Vậy chọn hệ nào?', acc: [1] },

    recap: {
      headline: { line: 'M08', words: 'Tóm lại', acc: [] },
      cols: [
        { title: 'VRF', items: ['Nhiều phòng', 'Dùng giờ khác nhau'], at: word('M08', 'nhiều') },
        { title: 'Chiller', items: ['Tòa nhà lớn, tải đều', 'Có chỗ đặt phòng máy'], at: word('M08', 'tòa') },
      ],
    },

    end: { cta: word('M09', 'kể'), click: end('M09') + 0.3 },
  };
};
