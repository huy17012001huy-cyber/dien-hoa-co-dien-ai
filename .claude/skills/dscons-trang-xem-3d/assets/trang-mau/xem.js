// Trang xem mô hình Cơ Điện: three.js r170 (lib/three.module.js), dữ liệu trong du-lieu/ do chuan_bi.py ghi.
// Tọa độ trong tệp là mm (Z hướng lên); cảnh vẽ theo mét. Chữ đọc từ Revit chỉ đưa vào trang bằng textContent.
import * as THREE from './lib/three.module.js';

// Chữ trên trang: sửa ở đây khi người dùng muốn đổi tên hiển thị
const TEN_NHOM = { air: 'Ống gió', chw: 'Nước lạnh điều hòa', water: 'Cấp thoát nước', fire: 'Chữa cháy', elec: 'Điện',
  context_arc: 'Kiến trúc', context_str: 'Kết cấu', context_ceil: 'Trần' };
const AN_LUC_DAU = ['context_ceil'];   // trần che ống khi nhìn từ trên: tắt sẵn
const TEN_THONG_SO = { 'System Classification': 'Phân loại hệ', 'System Type': 'Loại hệ', 'System Name': 'Tên hệ',
  'System Abbreviation': 'Viết tắt hệ', Size: 'Kích thước', 'Overall Size': 'Kích thước bao', Diameter: 'Đường kính',
  'Outside Diameter': 'Đường kính ngoài', Width: 'Rộng', Height: 'Cao', Length: 'Chiều dài', Flow: 'Lưu lượng',
  Velocity: 'Vận tốc', 'Insulation Type': 'Loại bảo ôn', 'Insulation Thickness': 'Dày bảo ôn', 'Middle Elevation': 'Cao độ giữa',
  Offset: 'Cao độ đặt', 'Offset from Host': 'Cao độ so với chủ', 'Elevation from Level': 'Cao độ so với tầng', Mark: 'Ký hiệu',
  Comments: 'Ghi chú', 'Apparent Load': 'Công suất biểu kiến', Voltage: 'Điện áp', 'Number of Poles': 'Số cực', Panel: 'Tủ điện',
  'Circuit Number': 'Số mạch', 'Load Classification': 'Phân loại tải' };
const MM = 0.001;
const $ = (id) => document.getElementById(id);
const KHOA = 'xem3d:' + location.pathname;   // góc và nhãn đã lưu, riêng cho từng trang

const XEM = (window.XEM = { ready: false });
const canvas = $('canh');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.localClippingEnabled = true;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#EBF5FA');
scene.add(new THREE.HemisphereLight(0xffffff, 0xb9c4c9, 2.2));
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-0.7, -1, 1.4); scene.add(sun);
const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 5000);
camera.up.set(0, 0, 1);
const model = new THREE.Group(); model.scale.setScalar(MM); scene.add(model);
const catTren = new THREE.Plane(new THREE.Vector3(0, 0, -1), 1e6);   // giữ phần thấp hơn cao độ cắt
const catDuoi = new THREE.Plane(new THREE.Vector3(0, 0, 1), 1e6);    // giữ phần cao hơn sàn tầng đang xem
const meshes = {};   // nhóm → [mesh]
let info, thietBi = [], ve = true;

// ---- tải ------------------------------------------------------------------------------------------------------------
async function taiCoTienDo(url, moTa) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const tong = +res.headers.get('content-length') || 0;
  if (!res.body || !tong) return res.arrayBuffer();
  const doc = res.body.getReader(), phan = [];
  let da = 0;
  for (;;) {
    const { done, value } = await doc.read();
    if (done) break;
    phan.push(value); da += value.length;
    $('cho-tien').style.width = `${Math.round((da / tong) * 100)}%`;
    $('cho-chu').textContent = `${moTa} ${Math.round((da / tong) * 100)}%`;
  }
  const buf = new Uint8Array(da); let o = 0;
  for (const p of phan) { buf.set(p, o); o += p.length; }
  return buf.buffer;
}

function docGlb(buf) {
  const dv = new DataView(buf);
  if (dv.getUint32(0, true) !== 0x46546c67) throw new Error('tệp mô hình không phải .glb');
  const n = dv.getUint32(12, true);
  const g = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n)));
  const base = 20 + n + 8;
  const KIEU = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array };
  const SO = { SCALAR: 1, VEC3: 3, VEC4: 4 };
  const lay = (i) => { const a = g.accessors[i], bv = g.bufferViews[a.bufferView];
    return { arr: new KIEU[a.componentType](buf, base + (bv.byteOffset || 0), a.count * SO[a.type]), k: SO[a.type], norm: !!a.normalized }; };
  return g.nodes.map((node) => { const p = g.meshes[node.mesh].primitives[0];
    return { ten: node.name, pos: lay(p.attributes.POSITION), mau: lay(p.attributes.COLOR_0), tam: lay(p.indices) }; });
}

function vatLieu(trongSuot, laNen) {
  return new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide, roughness: 0.8,
    metalness: 0, transparent: trongSuot || laNen, opacity: 1, depthWrite: !trongSuot, clippingPlanes: [catTren, catDuoi] });
}

function dungCanh(nodes) {
  for (const n of nodes) {
    const [nhom, t] = n.ten.split('__');
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(n.pos.arr, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(n.mau.arr, 4, n.mau.norm));
    geo.setIndex(new THREE.BufferAttribute(n.tam.arr, 1));
    geo.computeBoundingBox(); geo.computeBoundingSphere();
    const laNen = nhom.startsWith('context_');
    const mesh = new THREE.Mesh(geo, vatLieu(!!t, laNen));
    mesh.userData = { nhom, laNen, trongSuot: !!t };
    mesh.renderOrder = t ? 2 : laNen ? 1 : 0;
    model.add(mesh);
    (meshes[nhom] ||= []).push(mesh);
  }
}

function mauNhom(nhom) {   // màu ô vuông cạnh tên hệ: màu gặp nhiều nhất trong nhóm
  const m = meshes[nhom]?.[0]; if (!m) return '#999';
  const c = m.geometry.attributes.color, dem = new Map(), buoc = Math.max(1, Math.floor(c.count / 2000));
  for (let i = 0; i < c.count; i += buoc) { const k = new THREE.Color(c.getX(i), c.getY(i), c.getZ(i)).getHexString(); dem.set(k, (dem.get(k) || 0) + 1); }
  return '#' + [...dem].sort((a, b) => b[1] - a[1])[0][0];
}

// ---- điều khiển: xoay, thu phóng, kéo ------------------------------------------------------------------------------
const nhin = { tam: new THREE.Vector3(), r: 30, huong: -2.2, cao: 0.6 };
let chuyen = null;   // chuyển góc mềm
function datCamera() {
  const { tam, r, huong, cao } = nhin;
  camera.position.set(tam.x + r * Math.cos(cao) * Math.cos(huong), tam.y + r * Math.cos(cao) * Math.sin(huong), tam.z + r * Math.sin(cao));
  camera.lookAt(tam); ve = true;
}
function tuMatNhin(matMm, nhinMm) {
  const tam = new THREE.Vector3(...nhinMm).multiplyScalar(MM), d = new THREE.Vector3(...matMm).multiplyScalar(MM).sub(tam);
  const r = d.length();
  return { tam, r, huong: Math.atan2(d.y, d.x), cao: Math.asin(THREE.MathUtils.clamp(d.z / r, -1, 1)) };
}
function denGoc(g, mem = true) {
  const dich = tuMatNhin(g.mat, g.nhin);
  if (camera.aspect < 1) dich.r /= Math.max(camera.aspect, 0.45);   // màn hình dọc (điện thoại): lùi ra cho vừa bề ngang
  if (!mem) { Object.assign(nhin, dich); datCamera(); return; }
  let dh = dich.huong - nhin.huong; dh = Math.atan2(Math.sin(dh), Math.cos(dh));
  chuyen = { tu: { tam: nhin.tam.clone(), r: nhin.r, huong: nhin.huong, cao: nhin.cao }, den: { ...dich, huong: nhin.huong + dh }, t0: performance.now() };
}
function gocHienTai(ten) {
  return { ten, mat: camera.position.toArray().map((v) => Math.round(v / MM)), nhin: nhin.tam.toArray().map((v) => Math.round(v / MM)) };
}

const tro = new Map();
let cham = null;
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  tro.set(e.pointerId, { x: e.clientX, y: e.clientY, nut: e.button, shift: e.shiftKey });
  cham = tro.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now() } : null;
  chuyen = null;
});
canvas.addEventListener('pointermove', (e) => {
  const p = tro.get(e.pointerId); if (!p) return;
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  if (tro.size === 1) {
    if (p.nut === 2 || p.shift) keo(dx, dy);
    else { nhin.huong -= dx * 0.006; nhin.cao = THREE.MathUtils.clamp(nhin.cao + dy * 0.006, -0.15, 1.55); }
  } else if (tro.size === 2) {
    const [a, b] = [...tro.values()];
    const truoc = Math.hypot(a.x - b.x, a.y - b.y);
    p.x = e.clientX; p.y = e.clientY;
    const sau = Math.hypot(a.x - b.x, a.y - b.y);
    if (truoc > 0 && sau > 0) nhin.r = THREE.MathUtils.clamp(nhin.r * (truoc / sau), 0.5, 4000);
    keo(dx / 2, dy / 2);
  }
  p.x = e.clientX; p.y = e.clientY;
  if (cham && Math.hypot(e.clientX - cham.x, e.clientY - cham.y) > 6) cham = null;
  datCamera();
});
const tha = (e) => {
  if (cham && tro.size === 1 && performance.now() - cham.t < 400) chon(e.clientX, e.clientY);
  tro.delete(e.pointerId); cham = null;
};
canvas.addEventListener('pointerup', tha);
canvas.addEventListener('pointercancel', (e) => { tro.delete(e.pointerId); cham = null; });
canvas.addEventListener('wheel', (e) => { e.preventDefault(); nhin.r = THREE.MathUtils.clamp(nhin.r * Math.exp(e.deltaY * 0.001), 0.5, 4000); datCamera(); }, { passive: false });
function keo(dx, dy) {
  const s = (2 * nhin.r * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) / canvas.clientHeight;
  const phai = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 0), len = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 1);
  nhin.tam.addScaledVector(phai, -dx * s).addScaledVector(len, dy * s);
}

// ---- bấm vào thiết bị ------------------------------------------------------------------------------------------------
const tia = new THREE.Raycaster();
let dangChon = null, khungChon = null;
function chon(x, y) {
  if (!thietBi.length) return;
  const r = canvas.getBoundingClientRect();
  tia.setFromCamera(new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), camera);
  const thay = Object.values(meshes).flat().filter((m) => m.visible && !m.userData.laNen);
  const trung = tia.intersectObjects(thay, false).find((h) => catTren.distanceToPoint(h.point) >= 0 && catDuoi.distanceToPoint(h.point) >= 0);
  if (!trung) return;
  const p = model.worldToLocal(trung.point.clone()), dem = 30;   // mm
  let tot = null, nho = Infinity;
  for (const e of thietBi) {
    const h = e.hop;
    if (p.x < h[0] - dem || p.x > h[3] + dem || p.y < h[1] - dem || p.y > h[4] + dem || p.z < h[2] - dem || p.z > h[5] + dem) continue;
    const v = (h[3] - h[0] + 1) * (h[4] - h[1] + 1) * (h[5] - h[2] + 1);
    if (v < nho) { nho = v; tot = e; }
  }
  if (tot) hienTin(tot);
}
function hienTin(e) {
  dangChon = e;
  $('tin-ten').textContent = e.kieu || e.loai || `Phần tử ${e.id}`;
  $('tin-phu').textContent = [e.loai, e.he, e.tang].filter(Boolean).join(' · ');
  const bang = $('tin-bang'); bang.replaceChildren();
  const dong = (k, v) => { if (v == null || v === '') return; const tr = bang.insertRow(); tr.insertCell().textContent = k; tr.insertCell().textContent = String(v); };
  dong('Họ (family)', e.ho); dong('Kiểu (type)', e.kieu); dong('Hệ', e.he); dong('Tầng', e.tang); dong('Màu trong view', e.mau);
  for (const [k, v] of e.thong_so || []) dong(TEN_THONG_SO[k] || k, v);
  dong('Mã phần tử Revit', e.id);
  $('ghim').textContent = nhan.some((n) => n.id === e.id) ? 'Bỏ ghim nhãn' : 'Ghim nhãn';
  $('the-tin').hidden = false;
  if (khungChon) model.remove(khungChon);
  const h = e.hop;
  khungChon = new THREE.Box3Helper(new THREE.Box3(new THREE.Vector3(h[0], h[1], h[2]), new THREE.Vector3(h[3], h[4], h[5])), 0x005082);
  khungChon.material.depthTest = false; khungChon.renderOrder = 9;
  model.add(khungChon); ve = true;
}
$('dong-tin').onclick = () => { $('the-tin').hidden = true; if (khungChon) model.remove(khungChon); khungChon = null; dangChon = null; ve = true; };

// ---- nhãn bám thiết bị ------------------------------------------------------------------------------------------------
let nhan = [];
const tamHop = (h) => new THREE.Vector3((h[0] + h[3]) / 2, (h[1] + h[4]) / 2, h[5]).multiplyScalar(MM);
function veNhan() {
  const lop = $('nhan');
  while (lop.children.length < nhan.length) { const d = document.createElement('div'); d.className = 'nhan'; lop.appendChild(d); }
  while (lop.children.length > nhan.length) lop.lastChild.remove();
  const w = canvas.clientWidth, h = canvas.clientHeight;
  nhan.forEach((n, i) => {
    const d = lop.children[i], p = tamHop(n.hop).project(camera);
    d.textContent = n.chu;
    const thay = p.z < 1 && Math.abs(p.x) <= 1.05 && Math.abs(p.y) <= 1.05;
    d.style.display = thay ? '' : 'none';
    if (thay) d.style.transform = `translate(${((p.x + 1) / 2) * w}px, ${((1 - p.y) / 2) * h}px) translate(-50%, -100%)`;
    d.style.left = d.style.top = '0';
  });
}
$('ghim').onclick = () => {
  if (!dangChon) return;
  const co = nhan.findIndex((n) => n.id === dangChon.id);
  if (co >= 0) nhan.splice(co, 1);
  else nhan.push({ id: dangChon.id, hop: dangChon.hop, chu: [dangChon.kieu || dangChon.loai, dangChon.he].filter(Boolean).join(' · ') });
  localStorage.setItem(KHOA + ':nhan', JSON.stringify(nhan));
  $('ghim').textContent = co >= 0 ? 'Ghim nhãn' : 'Bỏ ghim nhãn'; ve = true;
};

// ---- bảng chọn ----------------------------------------------------------------------------------------------------
function batNhom(nhom, bat) {
  for (const m of meshes[nhom] || []) m.visible = bat;
  const o = document.querySelector(`input[data-nhom="${nhom}"]`); if (o) o.checked = bat;
  ve = true;
}
function tuongMo(mo) {
  for (const [nhom, ds] of Object.entries(meshes)) {
    if (!nhom.startsWith('context_')) continue;
    for (const m of ds) { m.material.opacity = mo ? 0.25 : 1; m.material.depthWrite = !mo && !m.userData.trongSuot; m.material.needsUpdate = true; }
  }
  ve = true;
}
function datCat(zTren, zDuoi) {
  catTren.constant = zTren * MM; catDuoi.constant = -zDuoi * MM;
  $('cao-do-cat').textContent = `${(zTren / 1000).toFixed(2)} m`; ve = true;
}
function bangChon() {
  const ds = $('ds-he');
  for (const nhom of info.nhom) {
    const l = document.createElement('label'); l.className = 'dong';
    const o = document.createElement('input'); o.type = 'checkbox'; o.dataset.nhom = nhom; o.checked = !AN_LUC_DAU.includes(nhom);
    o.onchange = () => batNhom(nhom, o.checked);
    const i = document.createElement('i'); i.style.background = mauNhom(nhom);
    l.append(o, i, document.createTextNode(TEN_NHOM[nhom] || nhom)); ds.append(l);
    batNhom(nhom, o.checked);
  }
  $('tuong-mo').onchange = (e) => tuongMo(e.target.checked); tuongMo(true);
  const [lo, hi] = info.ca_mo_hinh, zMin = lo[2], zMax = hi[2] + 1;
  const thanh = $('thanh-cat'), chonTang = $('chon-tang');
  let duoi = zMin - 1;
  const capNhat = () => datCat(duoi + ((zMax - duoi) * thanh.value) / 100, duoi);
  chonTang.add(new Option('Cả mô hình', ''));
  info.tang.forEach((t, i) => chonTang.add(new Option(t.ten, String(i))));
  chonTang.onchange = () => {
    const i = chonTang.value === '' ? -1 : +chonTang.value;
    duoi = i < 0 ? zMin - 1 : info.tang[i].z - 200;
    const tren = i < 0 || i === info.tang.length - 1 ? zMax : info.tang[i + 1].z - 50;
    thanh.value = Math.round(((tren - duoi) / (zMax - duoi)) * 100); capNhat();
  };
  thanh.oninput = capNhat; capNhat();
  if (!info.tang.length) chonTang.disabled = true;
  veGoc();
  $('luu-goc').onclick = () => {
    const ten = prompt('Tên góc nhìn', `Góc ${gocLuu().length + 1}`); if (!ten) return;
    localStorage.setItem(KHOA + ':goc', JSON.stringify([...gocLuu(), gocHienTai(ten)])); veGoc();
  };
  $('chep-goc').onclick = async () => {
    const chu = JSON.stringify(gocHienTai('Góc mới'));
    try { await navigator.clipboard.writeText(chu); $('chep-goc').textContent = 'Đã chép'; setTimeout(() => ($('chep-goc').textContent = 'Chép góc'), 1500); }
    catch { prompt('Chép dòng này:', chu); }
  };
  $('mo-bang').onclick = () => { const mo = $('bang').classList.toggle('mo'); $('mo-bang').setAttribute('aria-expanded', String(mo)); };
}
const gocLuu = () => { try { return JSON.parse(localStorage.getItem(KHOA + ':goc')) || []; } catch { return []; } };
function veGoc() {
  const ds = $('ds-goc'); ds.replaceChildren();
  for (const g of [...info.goc_nhin, ...gocLuu()]) {
    const b = document.createElement('button'); b.className = 'nut phu'; b.textContent = g.ten; b.onclick = () => denGoc(g); ds.append(b);
  }
}

// ---- vòng vẽ ------------------------------------------------------------------------------------------------------
function coKhung() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w * renderer.getPixelRatio()) || canvas.height !== Math.round(h * renderer.getPixelRatio())) {
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); ve = true;
  }
}
function vong(t) {
  coKhung();
  if (chuyen) {
    const k = Math.min(1, (t - chuyen.t0) / 700), s = k * k * (3 - 2 * k), { tu, den } = chuyen;
    nhin.tam.lerpVectors(tu.tam, den.tam, s); nhin.r = tu.r + (den.r - tu.r) * s;
    nhin.huong = tu.huong + (den.huong - tu.huong) * s; nhin.cao = tu.cao + (den.cao - tu.cao) * s;
    datCamera(); if (k >= 1) chuyen = null;
  }
  if (ve) { renderer.render(scene, camera); veNhan(); ve = false; }
  requestAnimationFrame(vong);
}

async function batDau() {
  try {
    info = await (await fetch('du-lieu/mo-hinh.json')).json();
    document.title = info.tieu_de; $('tieu-de').textContent = info.tieu_de;
    const buf = await taiCoTienDo('du-lieu/mo-hinh.glb', 'Đang tải mô hình…');
    $('cho-chu').textContent = 'Đang dựng cảnh…';
    dungCanh(docGlb(buf));
    if (info.co_thong_so) thietBi = await (await fetch('du-lieu/thiet-bi.json')).json();
    try { nhan = JSON.parse(localStorage.getItem(KHOA + ':nhan')) || []; } catch { nhan = []; }
    bangChon();
    coKhung();
    denGoc(info.goc_nhin[0], false);
    requestAnimationFrame(vong);
    $('cho').hidden = true;
    Object.assign(XEM, { ready: true, batNhom, tuongMo, denGoc, hienTin, thietBi: () => thietBi,
      nhomDangHien: () => Object.fromEntries(Object.entries(meshes).map(([k, v]) => [k, v.some((m) => m.visible)])) });
  } catch (e) {
    $('cho-chu').textContent = `Không mở được mô hình (${e.message}). Mở trang qua máy chủ cục bộ (mo_trang.py), không mở thẳng tệp.`;
    XEM.loi = String(e);
  }
}
batDau();
