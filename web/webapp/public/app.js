// Bảng điều khiển vòi phun chữa cháy — Firebase Auth + Realtime Database + Cloud Messaging.
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import { getAuth, connectAuthEmulator, onAuthStateChanged, signInWithEmailAndPassword, signOut, sendPasswordResetEmail }
  from "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js";
import { getDatabase, connectDatabaseEmulator, ref, onValue, push, set, remove, serverTimestamp,
  onDisconnect, query, limitToLast } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-database.js";

const $ = (id) => document.getElementById(id);
const C = self.FIRE_APP || { firebase: {} };
const HOST = location.hostname;
const EMU = !C.firebase.apiKey && (HOST === "localhost" || HOST === "127.0.0.1");
const DEV_ID = C.deviceId || "turret1";
const DEV = `devices/${DEV_ID}`;

if (!C.firebase.apiKey && !EMU) {
  $("setup").hidden = false;
  throw new Error("Chưa cấu hình firebase-config.js");
}
const fbCfg = EMU
  ? { apiKey: "demo-key", projectId: "demo-fireturret", authDomain: "demo-fireturret.firebaseapp.com",
      databaseURL: `http://${HOST}:9000?ns=demo-fireturret-default-rtdb` }
  : C.firebase;
const app = initializeApp(fbCfg);
const auth = getAuth(app);
const db = getDatabase(app);
if (EMU) {
  connectAuthEmulator(auth, `http://${HOST}:9099`, { disableWarnings: true });
  connectDatabaseEmulator(db, HOST, 9000);
  $("emuNote").hidden = false;
}
$("devName").textContent = C.deviceName || DEV_ID;

// ---------------------------------------------------------------- tiện ích
let offset = 0;                                   // lệch giờ máy ↔ máy chủ Firebase
const serverNow = () => Date.now() + offset;
const fmt = (x, d = 1) => (x == null || Number.isNaN(+x) ? "–" : (+x).toFixed(d).replace(".", ","));
const timeVi = (ms) => new Date(ms).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
const dateVi = (ms) => new Date(ms).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
let toastT;
function toast(msg) {
  const t = $("toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("show"), 2600);
}
const lsGet = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} };

let user = null;
let status = null;
let live = null;
const unsubs = [];

async function send(cmd, args) {
  if (!user) return;
  const body = { cmd, ts: serverTimestamp(), by: user.uid };
  if (args && Object.keys(args).length) body.args = args;
  try { await push(ref(db, `${DEV}/control/commands`), body); }
  catch (e) { toast("Không gửi được lệnh: " + (e.code || e.message)); }
}

// ---------------------------------------------------------------- đăng nhập
$("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("loginErr").textContent = "";
  try { await signInWithEmailAndPassword(auth, $("email").value.trim(), $("password").value); }
  catch (err) {
    $("loginErr").textContent = /invalid|wrong|not-found|credential/.test(err.code || "")
      ? "Sai email hoặc mật khẩu." : "Lỗi đăng nhập: " + (err.code || err.message);
  }
});
$("forgotPw").addEventListener("click", async () => {
  const email = $("email").value.trim();
  $("loginErr").textContent = ""; $("loginMsg").textContent = "";
  if (!email) { $("loginErr").textContent = "Nhập email trước rồi bấm Quên mật khẩu."; $("email").focus(); return; }
  const btn = $("forgotPw"); btn.disabled = true;
  try {
    auth.languageCode = "vi";
    await sendPasswordResetEmail(auth, email, { url: location.origin + location.pathname });
    $("loginMsg").textContent = `Nếu ${email} đã được cấp tài khoản, thư đặt mật khẩu mới đã được gửi tới đó. Xem cả mục Spam.`;
  } catch (err) {
    $("loginErr").textContent = /invalid-email/.test(err.code || "") ? "Email không hợp lệ."
      : /too-many/.test(err.code || "") ? "Gửi quá nhiều lần, thử lại sau ít phút."
      : "Không gửi được thư: " + (err.code || err.message);
  } finally { setTimeout(() => { btn.disabled = false; }, 30000); }
});
$("logout").addEventListener("click", async () => { await leaveViewer(); await signOut(auth); });

onAuthStateChanged(auth, (u) => {
  user = u;
  unsubs.splice(0).forEach((f) => f());
  $("login").hidden = !!u;
  $("main").hidden = !u;
  if (u) start();
});

// ---------------------------------------------------------------- dữ liệu thời gian thực
function start() {
  unsubs.push(onValue(ref(db, ".info/serverTimeOffset"), (s) => { offset = s.val() || 0; }));
  unsubs.push(onValue(ref(db, `${DEV}/status`), (s) => { status = s.val(); render(); },
    (err) => { $("connText").textContent = err.code === "PERMISSION_DENIED" ? "Tài khoản chưa được cấp quyền" : "Lỗi: " + err.code; }));
  unsubs.push(onValue(ref(db, `${DEV}/live`), (s) => {
    live = s.val();
    if (live && live.jpg) { $("live").src = "data:image/jpeg;base64," + live.jpg; $("camEmpty").hidden = true; }
    renderLiveAge();
  }));
  unsubs.push(onValue(ref(db, `${DEV}/control/settings/pump_level`), (s) => {
    if (typeof s.val() === "number" && !sliderBusy) showLevel(s.val());
  }));
  unsubs.push(onValue(ref(db, `${DEV}/control/settings/auto_pump`), (s) => {
    if (typeof s.val() === "boolean") $("autoPump").checked = s.val();
  }));
  unsubs.push(onValue(ref(db, `${DEV}/log`), (s) => {
    const v = s.val();
    if (!v || !v.lines) return;
    const el = $("log"), atEnd = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
    el.textContent = v.lines.join("\n");
    if (atEnd) el.scrollTop = el.scrollHeight;
  }));
  unsubs.push(onValue(query(ref(db, `${DEV}/alerts`), limitToLast(15)), (s) => renderIncidents(s.val() || {})));
  joinViewer();
  initNotif();
}

// đăng ký "đang xem" -> Pi chỉ gửi hình khi có người xem (tiết kiệm băng thông Firebase)
const viewerId = (lsGet("viewerId") || (() => { const v = Math.random().toString(36).slice(2, 10); lsSet("viewerId", v); return v; })())
  + "-" + Math.random().toString(36).slice(2, 6);
let viewerTimer = null;
async function joinViewer() {
  if (!user || document.hidden) return;
  const r = ref(db, `${DEV}/control/viewers/${viewerId}`);
  try {
    await onDisconnect(r).remove();
    await set(r, { ts: serverTimestamp(), uid: user.uid });
  } catch {}
  clearInterval(viewerTimer);
  viewerTimer = setInterval(() => set(r, { ts: serverTimestamp(), uid: user.uid }).catch(() => {}), 30000);
}
async function leaveViewer() {
  clearInterval(viewerTimer);
  try { await remove(ref(db, `${DEV}/control/viewers/${viewerId}`)); } catch {}
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) { leaveViewer(); stopHold(); } else joinViewer();
});

// ---------------------------------------------------------------- hiển thị
const BADGE = { STOP: "STOP", MANUAL: "MANUAL", PUMP: "SPRAY", LOCKED: "LOCKED", TRACK: "AIM",
  RECALL: "AIM", SEARCH: "SCAN", RADAR: "SCAN", HOLD: "" };
const PHASE = { radar: "quét radar", track: "bám lửa", recall: "quay lại chỗ lửa cũ", search: "quét hẹp quanh chỗ cũ" };
const SERVO_MODE = { radar: "radar", track: "bám", hold: "đứng yên", search: "quét hẹp" };
const DEFAULT_TILT_LIMITS = [80, 120];

function online() { return status && status.updatedAt && serverNow() - status.updatedAt < 6000; }

function render() {
  const s = status || {};
  const on = online();
  $("connDot").className = "dot " + (on ? "ok" : "bad");
  $("connText").textContent = !status ? "Thiết bị chưa từng kết nối"
    : on ? (s.sim ? "Trực tuyến · servo giả lập" : "Trực tuyến")
    : "Mất kết nối từ " + timeVi(s.updatedAt);
  const st = on ? s.state : null;
  $("stateBadge").textContent = st ? (s.label || st) : "Ngoại tuyến";
  $("stateBadge").className = "badge " + (st ? BADGE[st] || "" : "");

  const mode = on ? s.mode : null;
  for (const [id, m] of [["bAuto", "auto"], ["bManual", "manual"], ["bStop", "stop"]]) {
    $(id).classList.toggle("on", mode === m);
    $(id).disabled = !on;
  }
  $("autoPump").disabled = !on;
  $("modeNote").textContent = !on ? "" : mode === "auto"
    ? (s.auto_pump ? "Tự động: quét radar → bám lửa → khoá mục tiêu → phun." : "Tự động: quét radar và bám lửa, nhưng KHÔNG phun vì “tự phun” đang tắt.")
    : mode === "manual" ? "Điều khiển tay: AI vẫn chạy và vẫn báo cháy, nhưng servo không tự bám lửa."
    : "Đã dừng: servo đứng yên, bơm tắt, còi tắt. AI vẫn chạy và vẫn báo cháy.";
  if (on && s.pump_hw === false && !s.sim) $("modeNote").textContent += " Pi đang chạy không có relay bơm.";

  const manual = on && mode === "manual";
  document.querySelectorAll(".jog").forEach((b) => (b.disabled = !manual));
  $("spray").disabled = !manual;
  $("panS").disabled = $("tiltS").disabled = !manual;
  $("manualHint").hidden = manual;
  if (!manual) stopHold();
  syncAxes(s);

  $("pumpTag").hidden = !(on && s.pump_on);
  $("pumpTag").textContent = s.level < 100 ? `💧 ĐANG PHUN ${s.level}%` : "💧 ĐANG PHUN";
  $("pFire").innerHTML = !on ? "–" : s.present
    ? `<span class="bad">${esc(s.fire_name || "fire")} ${fmt(s.fire_conf, 2)}</span> <span class="muted">(ngưỡng ${fmt(s.conf_th, 2)})</span>`
    : '<span class="muted">không thấy</span>';
  const lc = s.lock_count || 0, lf = s.lock_frames || 8;
  $("pLock").textContent = !on ? "–" : s.locked ? "ĐÃ KHOÁ" : `${lc}/${lf} khung`;
  $("pLockBar").style.width = (on ? Math.min(100, (100 * lc) / lf) : 0) + "%";
  $("pLockBar").className = s.locked ? "ok" : "";
  $("pFireDir").textContent = s.fire_pan == null ? "–" : `${fmt(s.fire_pan)}° / ${fmt(s.fire_tilt)}°`;
  $("pPan").textContent = s.pan == null ? "–" : `${fmt(s.pan)}° → ${fmt(s.pan_target)}°  [${lim(s.pan_limits)}]`;
  $("pTilt").textContent = s.tilt == null ? "–" : `${fmt(s.tilt)}° → ${fmt(s.tilt_target)}°  [${lim(s.tilt_limits)}]`;
  $("pPhase").textContent = !on ? "–" : s.mode !== "auto" ? "(không dùng khi điều khiển tay / dừng)"
    : `${PHASE[s.phase] || s.phase} · servo ${SERVO_MODE[s.servo_mode] || s.servo_mode}`;
  $("pPump").innerHTML = !on ? "–" : s.pump_on
    ? `<span class="bad">ĐANG PHUN ${fmt(s.pump_s)} / ${fmt(s.pump_max, 0)} s</span> · relay ${s.relay_on ? "đóng" : "mở"}`
    : s.cooldown_s > 0 ? `<span class="warn">nghỉ bảo vệ ${fmt(s.cooldown_s)} s</span>` : "tắt";
  $("pFps").textContent = s.cam_fps == null ? "–" : `${fmt(s.cam_fps, 0)} / ${fmt(s.ai_fps)} khung/s`;
  $("pModel").textContent = s.model_backend ? `${s.model_backend} · ${s.imgsz}px` : "–";
  $("pServo").textContent = s.servo_backend ? `${s.servo_backend}${s.sim ? " (giả lập, không có GPIO)" : ""}` : "–";
  $("pSys").textContent = !on ? "–" : `${s.cpu_temp ? fmt(s.cpu_temp, 0) + " °C" : "–"} · ${dur(s.uptime_s)}`;
  $("pViewers").textContent = on ? s.viewers ?? "–" : "–";
  const hs = s.hotspots || [];
  $("pHot").textContent = hs.length ? hs.map((h) => `PAN ${fmt(h[0], 0)}° (${dur(h[2])} trước)`).join(" · ") : "chưa có";
  if (typeof s.level === "number" && !sliderBusy && lastLevelSet == null) showLevel(s.level);
  if (lastLevelSet != null && s.level === lastLevelSet) lastLevelSet = null;
  drawRadar(s, on);
  renderAlarm();
}
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const lim = (l) => (Array.isArray(l) ? `${fmt(l[0], 0)}–${fmt(l[1], 0)}°` : "–");
const dur = (x) => (x == null ? "–" : x < 60 ? `${Math.round(x)} s` : x < 3600 ? `${Math.floor(x / 60)} ph ${Math.round(x % 60)} s` : `${Math.floor(x / 3600)} giờ ${Math.floor((x % 3600) / 60)} ph`);

// radar: PAN 0° bên trái, 180° bên phải (nhìn từ trên xuống, như log "sang PHẢI" khi góc tăng)
const RC = { x: 150, y: 150, r: 130 };
const pt = (deg, r = RC.r) => {
  const a = (Math.PI * (180 - deg)) / 180;
  return [RC.x + r * Math.cos(a), RC.y - r * Math.sin(a)];
};
(function ticks() {
  const g = $("rTicks"); let h = "";
  for (let d = 0; d <= 180; d += 15) {
    const [x1, y1] = pt(d, d % 45 ? 124 : 118), [x2, y2] = pt(d, 130);
    h += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="r-tick"/>`;
    if (d % 45 === 0) { const [tx, ty] = pt(d, 104); h += `<text x="${tx}" y="${ty + 4}" class="r-lbl">${d}°</text>`; }
  }
  g.innerHTML = h;
})();
function setLine(el, deg) { const [x, y] = pt(deg, 126); el.setAttribute("x2", x); el.setAttribute("y2", y); }
function drawRadar(s, on) {
  const pan = typeof s.pan === "number" ? s.pan : 90;
  setLine($("rNeedle"), pan);
  setLine($("rTarget"), typeof s.pan_target === "number" ? s.pan_target : pan);
  $("radar").classList.toggle("off", !on);
  const [ax, ay] = pt(pan - 30, 130), [bx, by] = pt(pan + 30, 130);   // camera nhìn ±30° (CAM_HFOV 60°)
  $("rFov").setAttribute("d", `M150 150 L${ax} ${ay} A130 130 0 0 1 ${bx} ${by} Z`);
  const f = $("rFire");
  if (on && s.present && typeof s.fire_pan === "number") { const [x, y] = pt(s.fire_pan, 92); f.setAttribute("cx", x); f.setAttribute("cy", y); }
  else { f.setAttribute("cx", -20); f.setAttribute("cy", -20); }
  $("rHot").innerHTML = (s.hotspots || []).map((h) => {
    const [x, y] = pt(h[0], 92); const o = Math.max(0.25, 1 - h[2] / 120);
    return `<circle cx="${x}" cy="${y}" r="5" class="r-hot" style="opacity:${o}"/>`;
  }).join("");
  const tl = s.tilt_limits || DEFAULT_TILT_LIMITS, span = tl[1] - tl[0] || 1;
  const tp = typeof s.tilt === "number" ? (100 * (s.tilt - tl[0])) / span : 0;
  $("tiltFill").style.width = Math.max(0, Math.min(100, tp)) + "%";
  const tt = typeof s.tilt_target === "number" ? (100 * (s.tilt_target - tl[0])) / span : tp;
  $("tiltMark").style.left = Math.max(0, Math.min(100, tt)) + "%";
  $("tiltOut").textContent = typeof s.tilt === "number" ? `${fmt(s.tilt)}° (${lim(tl)})` : "–";
}

function renderAlarm() {
  const s = status || {};
  const bar = $("alarmBar");
  // nút “Tắt còi”: chỉ hiện khi Pi báo còi đang kêu (bấm rồi thì ẩn ngay, chờ Pi xác nhận)
  const buzzing = online() && s.buzzer === true;
  if (!buzzing) buzzerOffSent = false;
  $("buzzerOff").hidden = !buzzing;
  $("buzzerOff").disabled = buzzerOffSent;
  $("buzzerOff").textContent = buzzerOffSent ? "Đang tắt còi…" : "🔕 Tắt còi";
  if ((!online() || !s.alarm || s.alarm === "IDLE") && !buzzing) { bar.hidden = true; return; }
  bar.hidden = false;
  if (s.alarm === "PENDING") {
    bar.className = "alarm-bar pending";
    $("alarmTitle").textContent = "Camera đang thấy lửa…";
    $("alarmSub").textContent = `xác nhận ${fmt(s.fire_seen_s)} / ${fmt(s.confirm_s, 0)} giây trước khi báo`;
    $("alarmMeterWrap").hidden = false;
    $("alarmMeter").style.width = Math.min(100, (100 * s.fire_seen_s) / (s.confirm_s || 5)) + "%";
  } else {
    bar.className = "alarm-bar fire";
    $("alarmTitle").textContent = "🔥 ĐANG CÓ CHÁY";
    $("alarmSub").textContent = `Sự cố ${s.incident} · vòi: ${s.label || ""}${buzzing ? " · 🔔 còi đang kêu" : ""}`;
    $("alarmMeterWrap").hidden = true;
    beepOnce(s.incident);
  }
}

function renderLiveAge() {
  const tag = $("liveAge");
  if (!live || !live.ts) { tag.textContent = "chưa có hình"; tag.className = "tag"; return; }
  const age = Math.max(0, (serverNow() - live.ts) / 1000);
  tag.textContent = age < 3 ? "● trực tiếp" : `hình cũ ${age < 120 ? fmt(age, 0) + " s" : timeVi(live.ts)}`;
  tag.className = "tag" + (age >= 3 ? " stale" : "");
}
setInterval(() => { render(); renderLiveAge(); }, 1000);

function renderIncidents(map) {
  const items = Object.entries(map).sort((a, b) => (b[1].confirmedAt || 0) - (a[1].confirmedAt || 0));
  const ul = $("incidents");
  ul.replaceChildren();
  if (!items.length) { const li = document.createElement("li"); li.className = "muted"; li.textContent = "Chưa có sự cố nào."; ul.append(li); return; }
  for (const [id, r] of items) {
    const li = document.createElement("li");
    const img = document.createElement("img");
    img.alt = "Ảnh lúc phát hiện";
    if (r.image) img.src = "data:image/jpeg;base64," + r.image;
    const d = document.createElement("div");
    const t = document.createElement("div"); t.className = "t"; t.textContent = r.confirmedAt ? dateVi(r.confirmedAt) : id;
    const m = document.createElement("div"); m.className = "small";
    if (r.open) { m.className = "small open"; m.textContent = "Đang cháy"; }
    else m.textContent = `Đã hết lửa${r.endedAt ? " lúc " + timeVi(r.endedAt) : ""}`;
    const p = document.createElement("div"); p.className = "small muted";
    p.textContent = r.push && r.push.state === "sent" ? `Đã gửi thông báo tới ${r.push.ok} máy` : r.push ? "Đang gửi thông báo…" : "";
    d.append(t, m, p);
    li.append(img, d);
    ul.append(li);
  }
}

// chuông trong trang: kêu 1 lần cho mỗi sự cố (nhớ qua cả lúc tải lại trang)
function beepOnce(inc) {
  if (!inc || lsGet("beeped") === inc) return;
  lsSet("beeped", inc);
  try {
    const ac = new (window.AudioContext || window.webkitAudioContext)();
    [0, 0.35, 0.7].forEach((t) => {
      const o = ac.createOscillator(), g = ac.createGain();
      o.frequency.value = 880; o.connect(g); g.connect(ac.destination);
      g.gain.setValueAtTime(0.0001, ac.currentTime + t);
      g.gain.exponentialRampToValueAtTime(0.3, ac.currentTime + t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + t + 0.25);
      o.start(ac.currentTime + t); o.stop(ac.currentTime + t + 0.3);
    });
  } catch {}
  if (navigator.vibrate && navigator.userActivation?.hasBeenActive) navigator.vibrate([300, 150, 300]);
}

// ---------------------------------------------------------------- điều khiển
document.querySelectorAll("[data-cmd]").forEach((b) => b.addEventListener("click", () => {
  const c = b.dataset.cmd;
  if (c === "estop") stopHold();
  send(c);
  toast(c === "estop" ? "Đã gửi DỪNG (tắt bơm + còi)" : c === "auto" ? "Chuyển sang tự động" : "Chuyển sang điều khiển tay");
}));

let buzzerOffSent = false;
$("buzzerOff").addEventListener("click", () => {
  buzzerOffSent = true;
  send("buzzer_off");
  toast("Đã gửi lệnh tắt còi");
  renderAlarm();
});

$("autoPump").addEventListener("change", (e) => {
  set(ref(db, `${DEV}/control/settings/auto_pump`), e.target.checked)
    .then(() => toast(e.target.checked ? "Bật tự phun khi khoá mục tiêu" : "Tắt tự phun"))
    .catch((err) => { toast("Lỗi: " + err.code); e.target.checked = !e.target.checked; });
});

document.querySelectorAll(".jog").forEach((b) => b.addEventListener("click", () => {
  if (b.dataset.j === "home") { axisHold = Date.now(); return send("home"); }
  const [x, y] = b.dataset.j.split(",").map(Number);
  axisHold = Date.now();
  send("jog", { dpan: x * +$("step").value, dtilt: y * 1 });
}));

// thanh trượt PAN / TILT: kéo xong mới gửi "goto"; trong lúc kéo + 1,5 s sau không ghi đè bằng số của Pi
let axisBusy = false, axisHold = 0;
function syncAxes(s) {
  const pl = s.pan_limits || [0, 180], tl = s.tilt_limits || DEFAULT_TILT_LIMITS;
  $("panS").min = pl[0]; $("panS").max = pl[1];
  $("tiltS").min = tl[0]; $("tiltS").max = tl[1];
  if (axisBusy || Date.now() - axisHold < 1500) return;
  if (typeof s.pan_target === "number") { $("panS").value = s.pan_target; $("panSOut").textContent = fmt(s.pan_target, 0) + "°"; }
  if (typeof s.tilt_target === "number") { $("tiltS").value = s.tilt_target; $("tiltSOut").textContent = fmt(s.tilt_target) + "°"; }
}
for (const id of ["panS", "tiltS"]) {
  $(id).addEventListener("input", (e) => { axisBusy = true; $(id + "Out").textContent = fmt(e.target.value, id === "panS" ? 0 : 1) + "°"; });
  $(id).addEventListener("change", () => {
    axisBusy = false; axisHold = Date.now();
    send("goto", { pan: +$("panS").value, tilt: +$("tiltS").value });
  });
}

// độ mạnh: 3 nút nhanh + thanh trượt, ghi vào control/settings/pump_level
let sliderBusy = false, lastLevelSet = null, levelTimer = null;
function showLevel(v) {
  $("level").value = v;
  $("levelOut").textContent = v + "%";
  document.querySelectorAll(".lvl").forEach((b) => {
    const on = +b.dataset.level === nearestPreset(v);
    b.classList.toggle("on", on); b.setAttribute("aria-checked", on);
  });
}
const nearestPreset = (v) => (v < 48 ? 30 : v < 83 ? 65 : 100);
function setLevel(v) {
  showLevel(v);
  lastLevelSet = v;
  clearTimeout(levelTimer);
  levelTimer = setTimeout(() => set(ref(db, `${DEV}/control/settings/pump_level`), v)
    .then(() => toast(`Độ mạnh: ${v}%`)).catch((e) => toast("Lỗi: " + e.code)), 250);
}
document.querySelectorAll(".lvl").forEach((b) => b.addEventListener("click", () => setLevel(+b.dataset.level)));
$("level").addEventListener("input", (e) => { sliderBusy = true; showLevel(+e.target.value); });
$("level").addEventListener("change", (e) => { sliderBusy = false; setLevel(+e.target.value); });

// GIỮ ĐỂ PHUN: gửi lại mỗi 0,5 s; Pi tự tắt bơm nếu 1,5 s không nhận được -> an toàn khi rớt mạng
let holdTimer = null;
const spray = $("spray");
function startHold(e) {
  e.preventDefault();
  if (holdTimer || spray.disabled) return;
  try { spray.setPointerCapture(e.pointerId); } catch {}
  spray.classList.add("active");
  spray.textContent = "ĐANG PHUN… (nhả để dừng)";
  send("spray_hold", { s: 1.5 });
  holdTimer = setInterval(() => send("spray_hold", { s: 1.5 }), 500);
}
function stopHold() {
  if (!holdTimer) return;
  clearInterval(holdTimer); holdTimer = null;
  spray.classList.remove("active");
  spray.textContent = "GIỮ ĐỂ PHUN";
  send("spray_stop");
}
spray.addEventListener("pointerdown", startHold);
["pointerup", "pointercancel", "lostpointercapture"].forEach((ev) => spray.addEventListener(ev, stopHold));
spray.addEventListener("contextmenu", (e) => e.preventDefault());
spray.addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat) startHold(e); });
spray.addEventListener("keyup", (e) => { if (e.key === " " || e.key === "Enter") stopHold(); });
window.addEventListener("blur", stopHold);

// ---------------------------------------------------------------- thông báo đẩy (FCM)
let messaging = null, swReg = null;
async function sha20(s) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 20);
}
function notifUI(text, enabled) {
  $("notifStatus").textContent = text;
  $("notifOn").hidden = !!enabled;
  $("notifOff").hidden = !enabled;
}
async function initNotif() {
  if (EMU) { notifUI("Emulator không gửi được thông báo đẩy thật — các thông báo được ghi vào nhật ký của Pi. Báo cháy vẫn hiện trên trang này kèm chuông.", false); $("notifOn").disabled = true; return; }
  if (!("Notification" in window) || !("serviceWorker" in navigator)) {
    notifUI("Trình duyệt này không hỗ trợ thông báo. Trên iPhone: Chia sẻ → Thêm vào MH chính, rồi mở từ biểu tượng.", false);
    $("notifOn").disabled = true; return;
  }
  const m = await import("https://www.gstatic.com/firebasejs/10.14.1/firebase-messaging.js");
  if (!(await m.isSupported())) { notifUI("Trình duyệt không hỗ trợ Firebase Messaging.", false); $("notifOn").disabled = true; return; }
  messaging = m.getMessaging(app);
  swReg = await navigator.serviceWorker.register("/firebase-messaging-sw.js");
  // tab đang mở: tự hiện thông báo, CÙNG tag với bản nền -> không bị đôi
  m.onMessage(messaging, (p) => {
    const n = p.notification || {};
    swReg.showNotification(n.title || "Vòi phun", { body: n.body, tag: `fire-${p.data?.incident || ""}`, icon: "/icon.svg" });
    toast(n.title || "Có thông báo mới");
  });
  if (Notification.permission === "granted" && lsGet("fcmKey")) { await enableNotif(true); return; }
  notifUI(Notification.permission === "denied"
    ? "Bạn đã chặn thông báo cho trang này — mở cài đặt trang trong trình duyệt để cho phép lại."
    : "Máy này chưa nhận thông báo.", false);
}
async function enableNotif(silent) {
  try {
    const m = await import("https://www.gstatic.com/firebasejs/10.14.1/firebase-messaging.js");
    if ((await Notification.requestPermission()) !== "granted") { notifUI("Chưa được cấp quyền thông báo.", false); return; }
    const token = await m.getToken(messaging, { vapidKey: C.vapidKey, serviceWorkerRegistration: swReg });
    const key = await sha20(token);                          // khoá = băm token -> 1 trình duyệt 1 bản ghi
    const old = lsGet("fcmKey");
    if (old && old !== key) await remove(ref(db, `fcmTokens/${user.uid}/${old}`)).catch(() => {});
    await set(ref(db, `fcmTokens/${user.uid}/${key}`), { token, ua: navigator.userAgent.slice(0, 120), updatedAt: serverTimestamp() });
    lsSet("fcmKey", key);
    notifUI("✅ Máy này sẽ nhận thông báo khi có cháy.", true);
    if (!silent) toast("Đã bật thông báo");
  } catch (e) {
    notifUI("Không bật được thông báo: " + (e.code || e.message), false);
  }
}
$("notifOn").addEventListener("click", () => enableNotif(false));
$("notifOff").addEventListener("click", async () => {
  const key = lsGet("fcmKey");
  try {
    const m = await import("https://www.gstatic.com/firebasejs/10.14.1/firebase-messaging.js");
    await m.deleteToken(messaging);
  } catch {}
  if (key) await remove(ref(db, `fcmTokens/${user.uid}/${key}`)).catch(() => {});
  lsSet("fcmKey", null);
  notifUI("Đã tắt thông báo trên máy này.", false);
});
