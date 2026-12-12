// Branding of the films, in one file: logo, project name, end card, badge, the 9 days of the roadmap and the glow colour.
// Put your own logo next to the pages and name it in `logo` (null: no logo anywhere); `badge: null` shows no badge.
export const BRAND = {
  logo: null,
  logoOnDark: null,
  alt: '',
  endTitle: 'Mô hình Cơ Điện<br>dựng trong&nbsp;Revit',
  endTitleOneLine: 'Mô hình Cơ Điện dựng trong&nbsp;Revit',
  endSub: 'Ống đúng màu filter, đúng hệ, đúng&nbsp;chỗ',
  roadmapTitle: 'Tiến độ thi công<br>9&nbsp;ngày',
  teaserKicker: '9 ngày',
  teaserTitle: 'Thi công Cơ&nbsp;Điện',
  badge: null,
  badgeShort: null,
  days: ['Khởi công, ống gió', 'Hệ ống gió', 'Kiểm tra', 'Chiller, FCU, van, bảo ôn', 'Kiểm tra', 'Cấp thoát nước, thiết bị',
    'Kiểm tra', 'Chữa cháy và điện', 'Kiểm tra'],
  glow: [242, 177, 52],   // halo around the system being built (lines layer), sRGB 0-255
};

// no logo: an invisible image of the logo's proportions, so every layout keeps its place and page code can still style it
const BLANK = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='6624' height='2000'/%3E";

/** The logo as an <img>, or (no logo) an invisible stand-in of the same size. */
export const logoImg = (id, onDark = false) => (BRAND.logo
  ? `<img${id ? ` id="${id}"` : ''} src="${onDark ? BRAND.logoOnDark : BRAND.logo}" alt="${BRAND.alt}">`
  : (id ? `<img id="${id}" src="${BLANK}" alt="" style="visibility:hidden">` : ''));

/** The badge, or a hidden placeholder when there is none. */
export const badge = (id) => (BRAND.badge
  ? `<div class="fee"${id ? ` id="${id}"` : ''}>${BRAND.badge}</div>`
  : (id ? `<div id="${id}" style="display:none"></div>` : ''));
