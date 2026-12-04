// Giao diện web app trích xuất hóa đơn: gọi API của src/webapp.py.
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const METHOD_INFO = {
  m4: { key: "M4", name: "Luật + ràng buộc + LLM", tag: "Đề xuất", need: "Ollama với file mới" },
  m1a: { key: "M1a", name: "Mẫu bố cục (9 mẫu)", need: "CPU · tức thì" },
  m1b: { key: "M1b", name: "Anchor + regex", need: "CPU · tức thì" },
  m2: { key: "M2", name: "LLM Qwen3-4B few-shot", need: "Ollama với file mới" },
};
const GROUPS = [
  ["Hóa đơn", ["template_code", "series", "number", "issue_date", "tax_authority_code"]],
  ["Người bán", ["seller_name", "seller_tax_code", "seller_address"]],
  ["Người mua", ["buyer_name", "buyer_tax_code", "buyer_address"]],
  ["Thanh toán", ["payment_method", "currency", "total_before_tax", "total_tax", "total_discount", "total_payment"]],
];
const AMOUNTS = new Set(["total_before_tax", "total_tax", "total_discount", "total_payment"]);
const KINDS = { 1: "Hàng hóa", 2: "Khuyến mại", 3: "Chiết khấu", 4: "Ghi chú" };

const state = { doc: null, page: 1, method: "m4", ollama: false, busy: false };

async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `Lỗi ${r.status}`);
  return data;
}
const postJSON = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function show(el, on = true) { el.classList.toggle("hidden", !on); }
const pct = (x) => x.toFixed(1).replace(".", ",") + "%";
const dec2 = (x) => x.toFixed(2).replace(".", ",");

function fmtSec(s) { return s >= 1 ? `${s.toFixed(1).replace(".", ",")} s` : `${Math.max(1, Math.round(s * 1000))} ms`; }

// ---------------------------------------------------------------- điều hướng
document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x === t));
  show($("#view-extract"), t.dataset.view === "extract");
  show($("#view-bench"), t.dataset.view === "bench");
  if (t.dataset.view === "bench") loadBench();
}));

// ---------------------------------------------------------------- trạng thái Ollama + phương pháp
async function loadStatus() {
  const pill = $("#llm-status");
  try {
    const s = await api("/api/status");
    state.ollama = s.ollama;
    pill.className = "pill " + (s.ollama ? "pill-ok" : "pill-warn");
    $(".pill-text", pill).textContent = s.ollama ? "Ollama sẵn sàng" : "Ollama chưa sẵn sàng";
    pill.title = s.message + " · " + s.model;
  } catch {
    pill.className = "pill pill-warn";
    $(".pill-text", pill).textContent = "Không kết nối được máy chủ";
  }
  renderMethods();
}

function renderMethods() {
  const box = $("#methods");
  box.innerHTML = Object.entries(METHOD_INFO).map(([k, m]) => `
    <button class="method" role="radio" data-m="${k}" aria-checked="${k === state.method}">
      ${m.tag ? `<span class="m-tag">${m.tag}</span>` : ""}
      <div class="m-key">${m.key}</div><div class="m-name">${m.name}</div><div class="m-need">${m.need}</div>
    </button>`).join("");
  box.querySelectorAll(".method").forEach((b) => b.addEventListener("click", () => {
    state.method = b.dataset.m;
    box.querySelectorAll(".method").forEach((x) => x.setAttribute("aria-checked", x === b));
  }));
}

// ---------------------------------------------------------------- tài liệu
async function loadSamples() {
  try {
    const list = await api("/api/samples");
    const sel = $("#sample-select");
    let last = null;
    for (const s of list) {
      if (s.platform !== last) {
        last = s.platform;
        const g = document.createElement("optgroup");
        g.label = s.platform || "khác";
        sel.appendChild(g);
      }
      const o = document.createElement("option");
      o.value = s.doc_id;
      o.textContent = `${s.doc_id} · ${s.platform || "?"}`;
      sel.lastElementChild.appendChild(o);
    }
  } catch { /* không có tập dev: chỉ dùng tải file */ }
}

function setDoc(info) {
  state.doc = info;
  state.page = 1;
  show($("#doc-card"));
  $("#doc-meta").innerHTML = [
    `<span class="chip">Mã <b>${esc(info.doc_id)}</b></span>`,
    `<span class="chip">Nền tảng <b>${esc(info.platform || "không rõ")}</b></span>`,
    `<span class="chip">${info.pages} trang</span>`,
    info.labeled ? `<span class="chip chip-accent">Có nhãn · đối chiếu đúng/sai</span>` : "",
    info.cached_llm ? `<span class="chip">Có kết quả LLM lưu sẵn</span>` : "",
  ].join("");
  renderPage();
  $("#btn-run").disabled = $("#btn-compare").disabled = false;
  show($("#result"), false);
  show($("#error"), false);
  show($("#empty"), false);
}

function renderPage() {
  const d = state.doc;
  $("#page-img").src = `/api/docs/${d.doc_id}/page/${state.page}`;
  $("#page-label").textContent = `${state.page} / ${d.pages}`;
  $("#page-prev").disabled = state.page <= 1;
  $("#page-next").disabled = state.page >= d.pages;
}
$("#page-prev").addEventListener("click", () => { state.page--; renderPage(); });
$("#page-next").addEventListener("click", () => { state.page++; renderPage(); });

async function uploadFile(file) {
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  setLoading(true, "Đang đọc PDF…", file.name);
  try {
    setDoc(await api("/api/upload", { method: "POST", body: fd }));
    $("#sample-select").value = "";
  } catch (e) { showError(e.message); } finally { setLoading(false); }
}

const dz = $("#dropzone");
$("#file-input").addEventListener("change", (e) => uploadFile(e.target.files[0]));
dz.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#file-input").click(); } });
["dragenter", "dragover"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
["dragleave", "drop"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
dz.addEventListener("drop", (e) => uploadFile(e.dataTransfer.files[0]));

$("#sample-select").addEventListener("change", async (e) => {
  if (!e.target.value) return;
  setLoading(true, "Đang mở hóa đơn mẫu…", "");
  try { setDoc(await api(`/api/samples/${e.target.value}`, { method: "POST" })); } catch (err) { showError(err.message); } finally { setLoading(false); }
});

// ---------------------------------------------------------------- chạy
function setLoading(on, title = "", sub = "") {
  state.busy = on;
  show($("#loading"), on);
  if (on) { $("#loading-title").textContent = title; $("#loading-sub").textContent = sub; show($("#empty"), false); }
  $("#btn-run").disabled = $("#btn-compare").disabled = on || !state.doc;
}
function showError(msg) {
  const el = $("#error");
  el.innerHTML = `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/></svg><div>${esc(msg)}</div>`;
  show(el);
}
function llmHint(method) {
  if (!["m4", "m2"].includes(method) || state.doc?.cached_llm) return "";
  return "Gọi Qwen3-4B qua Ollama: khoảng 15–35 giây / hóa đơn.";
}

$("#btn-run").addEventListener("click", async () => {
  if (!state.doc || state.busy) return;
  show($("#error"), false); show($("#result"), false);
  setLoading(true, `Đang chạy ${METHOD_INFO[state.method].key}…`, llmHint(state.method));
  try { renderResult(await postJSON("/api/extract", { doc_id: state.doc.doc_id, method: state.method })); } catch (e) { showError(e.message); } finally { setLoading(false); }
});

$("#btn-compare").addEventListener("click", async () => {
  if (!state.doc || state.busy) return;
  show($("#error"), false); show($("#result"), false);
  setLoading(true, "Đang chạy M1a, M1b, M2, M4…", llmHint("m2"));
  try { renderCompare(await postJSON("/api/compare", { doc_id: state.doc.doc_id })); } catch (e) { showError(e.message); } finally { setLoading(false); }
});

// ---------------------------------------------------------------- hiển thị kết quả
function kpi(label, value, sub = "", accent = false) {
  return `<div class="kpi${accent ? " kpi-accent" : ""}"><div class="kpi-label">${label}</div><div class="kpi-value">${value}</div>${sub ? `<div class="kpi-sub">${sub}</div>` : ""}</div>`;
}
function matchMark(m) {
  if (m === true) return `<span class="mark mark-ok" title="Khớp nhãn">✓ đúng</span>`;
  if (m === false) return `<span class="mark mark-bad" title="Khác nhãn">✗ sai</span>`;
  return "";
}

function renderResult(r) {
  const byField = Object.fromEntries(r.header.map((h) => [h.field, h]));
  const ok = r.issues.length === 0;
  const banner = ok
    ? `<div class="banner banner-ok"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/></svg><div><b>Đủ 7 trường quan trọng và qua mọi ràng buộc kế toán.</b></div></div>`
    : `<div class="banner banner-warn"><svg viewBox="0 0 24 24"><path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/></svg><div><b>Cần người kiểm ${r.issues.length} điểm</b> (các trường liên quan được tô màu):<ul>${r.issues.map((i) => `<li>${esc(i.message)}</li>`).join("")}</ul></div></div>`;

  const route = r.method === "m4" ? kpi("Header lấy từ", r.route || "—", r.route === "Luật" ? "qua mọi ràng buộc · dòng hàng từ LLM" : "luật chưa đạt ràng buộc · dòng hàng từ LLM")
    : r.method === "m1a" ? kpi("Mẫu bố cục", r.template ? "Khớp" : "Không khớp", r.template || "HĐ không thuộc 9 mẫu")
    : kpi("Phương pháp", METHOD_INFO[r.method].key, METHOD_INFO[r.method].name);
  const kpis = [
    kpi("Thời gian", fmtSec(r.seconds), r.cached ? "đo khi chạy bộ dữ liệu" : "lượt chạy này"),
    route,
    kpi("Dòng hàng", r.items.length, `${r.tax.length} dòng thuế suất`),
    kpi("Cảnh báo", r.issues.length, ok ? "không có" : "vi phạm ràng buộc / thiếu"),
    r.labeled ? kpi("So với nhãn", `${r.critical_ok}/7`, "trường quan trọng đúng", true) : "",
  ].join("");

  const groups = GROUPS.map(([title, fields]) => `
    <div class="group"><h4>${title}</h4><div class="fields">${fields.map((f) => {
      const h = byField[f];
      const v = h.value ? `<span class="f-value${AMOUNTS.has(f) ? " num" : ""}">${esc(h.value)}</span>` : `<span class="f-value empty-v">trống</span>`;
      return `<div class="field${h.flagged ? " flagged" : ""}"><span class="f-label">${esc(h.label)}${h.critical ? '<span class="star" title="Trường quan trọng">★</span>' : ""}</span>${v}<span>${h.flagged ? '<span class="mark mark-warn">⚠ kiểm</span>' : ""}${matchMark(h.match)}</span></div>`;
    }).join("")}</div></div>`).join("");

  const items = r.items.length ? `<div class="table-wrap"><table class="table"><thead><tr>
      <th>STT</th><th>Tên hàng hóa, dịch vụ</th><th>ĐVT</th><th class="num">Số lượng</th><th class="num">Đơn giá</th><th class="num">Thành tiền</th><th>Thuế suất</th><th>Tính chất</th></tr></thead><tbody>
      ${r.items.map((it) => `<tr><td>${esc(it.line_no ?? "")}</td><td>${esc(it.name)}</td><td>${esc(it.unit ?? "")}</td><td class="num">${esc(it.quantity)}</td><td class="num">${esc(it.unit_price)}</td><td class="num">${esc(it.amount)}</td><td>${esc(it.tax_rate ?? "")}</td><td>${it.kind ? `<span class="kind">${KINDS[it.kind] || it.kind}</span>` : ""}</td></tr>`).join("")}
    </tbody></table></div>` : `<p class="muted">${r.method === "m1b" ? "M1b chỉ trích header và tổng tiền, không trích dòng hàng." : "Không trích được dòng hàng."}</p>`;

  const tax = r.tax.length ? `<div class="table-wrap"><table class="table"><thead><tr><th>Thuế suất</th><th class="num">Tiền chịu thuế</th><th class="num">Tiền thuế</th></tr></thead><tbody>
      ${r.tax.map((t) => `<tr><td>${esc(t.tax_rate ?? "")}</td><td class="num">${esc(t.taxable_amount)}</td><td class="num">${esc(t.tax_amount)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="muted">Không có.</p>`;

  const base = `/api/export/${r.doc_id}/${r.method}`;
  const dl = `<div class="downloads">
      <a class="btn btn-ghost btn-sm" href="${base}.xlsx"><svg viewBox="0 0 24 24"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>Excel bảng kê</a>
      <a class="btn btn-ghost btn-sm" href="${base}.json"><svg viewBox="0 0 24 24"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>JSON</a></div>`;

  const el = $("#result");
  el.innerHTML = `${banner}
    <div class="kpis">${kpis}</div>
    <div class="card"><div class="card-head"><h2>Thông tin chung</h2><span class="muted small">★ trường quan trọng${r.labeled ? " · ✓/✗ so với nhãn" : ""}</span></div><div class="groups">${groups}</div></div>
    <div class="card"><div class="card-head"><h2>Dòng hàng <span class="muted">(${r.items.length})</span></h2></div>${items}</div>
    <div class="card"><div class="card-head"><h2>Tổng hợp thuế</h2></div>${tax}</div>
    <div class="card"><div class="card-head"><h2>Tải kết quả</h2>${dl}</div>
      <details class="json"><summary>Xem JSON (định dạng Invoice dùng chung)</summary><pre id="json-pre">Đang tải…</pre></details></div>
    ${r.cached ? `<p class="muted small">Hóa đơn thuộc bộ dữ liệu: dùng lại kết quả LLM đã chạy (cùng model, temperature 0); thời gian là thời gian đo khi chạy.</p>` : ""}`;
  show(el);
  $("details.json", el).addEventListener("toggle", async (e) => {
    if (!e.target.open || e.target.dataset.loaded) return;
    e.target.dataset.loaded = 1;
    $("#json-pre").textContent = JSON.stringify(await (await fetch(`${base}.json`)).json(), null, 2);
  }, { once: false });
}

function renderCompare(c) {
  const ms = c.methods;
  const best = Math.max(...ms.map((m) => c.summary[m.key].correct));
  const head = `<tr><th>Trường</th>${ms.map((m) => `<th>${esc(METHOD_INFO[m.key].key)}</th>`).join("")}</tr>`;
  const rows = c.rows.map((row) => `<tr><td>${esc(row.label)}</td>${ms.map((m) => {
    const cell = row.cells[m.key];
    const cls = cell.match === true ? "cell-ok" : cell.match === false ? "cell-bad" : "";
    const icon = cell.match === true ? "✓" : cell.match === false ? "✗" : "";
    return `<td><div class="cell-v"><span>${cell.value ? esc(cell.value) : '<span class="muted">—</span>'}</span><b class="${cls}">${icon}</b></div></td>`;
  }).join("")}</tr>`).join("");
  const sum = (label, f) => `<tr><td>${label}</td>${ms.map((m) => `<td>${f(c.summary[m.key], m.key)}</td>`).join("")}</tr>`;
  const foot = [
    c.labeled ? `<tr class="row-strong"><td>Đúng / 7 trường</td>${ms.map((m) => `<td>${c.summary[m.key].correct}/7${c.summary[m.key].correct === best ? " ★" : ""}</td>`).join("")}</tr>` : "",
    sum("Dòng hàng", (s) => s.items),
    sum("Cảnh báo ràng buộc", (s) => s.issues),
    sum("Thời gian", (s) => fmtSec(s.seconds) + (s.cached ? "*" : "")),
  ].join("");
  const errs = Object.entries(c.errors).map(([m, e]) => `<li><b>${METHOD_INFO[m].key}</b>: ${esc(e)}</li>`).join("");
  const el = $("#result");
  el.innerHTML = `
    <div class="card"><div class="card-head"><h2>4 phương pháp trên cùng hóa đơn</h2><span class="muted small">${c.labeled ? "✓/✗ so với nhãn (sau chuẩn hóa, cùng cách chấm của đồ án)" : "hóa đơn không có nhãn: chỉ so giá trị"}</span></div>
      <div class="table-wrap"><table class="table"><thead>${head}</thead><tbody>${rows}${foot}</tbody></table></div>
      ${Object.values(c.summary).some((s) => s.cached) ? `<p class="muted small note">* thời gian LLM đo khi chạy bộ dữ liệu (dùng lại kết quả đã lưu).</p>` : ""}
    </div>
    ${errs ? `<div class="banner banner-warn"><div><b>Không chạy được:</b><ul>${errs}</ul></div></div>` : ""}`;
  show(el);
}

// ---------------------------------------------------------------- so sánh phương pháp
let benchLoaded = false;
async function loadBench() {
  if (benchLoaded) return;
  let b;
  try { b = await api("/api/benchmark"); } catch (e) { $("#bench-charts").innerHTML = `<div class="banner banner-error">${esc(e.message)}</div>`; return; }
  if (!b.methods.length) { $("#bench-charts").innerHTML = `<p class="muted">Chưa có kết quả — chạy python -m src.eval.compare.</p>`; return; }
  benchLoaded = true;
  const short = (m) => m.label.split(" · ")[0] + (m.key.startsWith("m2") ? (m.key.includes("8b") ? " 8B" : " 4B") : "");
  const top = [...b.methods].filter((m) => m.test_combined != null).sort((a, z) => z.test_combined - a.test_combined);
  $("#bench-kpis").innerHTML = top.slice(0, 4).map((m, i) => kpi(`${short(m)} · gộp 2 tập test`, `${m.test_combined.toFixed(1).replace(".", ",")}%`,
    `${m.n.test_seen + m.n.test_unseen} hóa đơn${i === 0 ? " · cao nhất" : ""}`, i === 0)).join("");

  $("#bench-charts").innerHTML = Object.entries(b.splits).map(([s, title]) => {
    const rows = b.methods.filter((m) => m.acc[s] != null);
    const max = Math.max(...rows.map((m) => m.acc[s]));
    return `<div class="card"><div class="chart-title">${title}</div><div class="chart-sub">${rows[0]?.n[s] ?? ""} hóa đơn · % đúng cả 7 trường</div><div class="bars">
      ${rows.map((m) => `<div class="bar-row${m.acc[s] === max ? " best" : ""}" data-tip="${esc(m.label)} — ${title}: ${m.acc[s].toFixed(1)}% (${m.n[s]} HĐ) · row-F1 ${m.row_f1[s].toFixed(2)}">
        <span class="b-label">${esc(short(m))}</span><div class="bar-track"><div class="bar" style="width:0" data-w="${m.acc[s]}"></div></div><span class="b-value">${m.acc[s].toFixed(1).replace(".", ",")}</span></div>`).join("")}
    </div></div>`;
  }).join("");
  requestAnimationFrame(() => document.querySelectorAll(".bar").forEach((el) => { el.style.width = el.dataset.w + "%"; }));

  const hw = [...new Set(b.methods.flatMap((m) => Object.keys(m.speed)))];
  const sp = Object.keys(b.splits);
  $("#bench-table").innerHTML = `<thead><tr><th>Phương pháp</th>${sp.map((s) => `<th class="num">${b.splits[s]}</th>`).join("")}<th class="num">Gộp test</th>
      ${sp.map((s) => `<th class="num">row-F1 ${b.splits[s]}</th>`).join("")}${hw.map((h) => `<th class="num">p50 ${esc(h)}</th>`).join("")}</tr></thead><tbody>
    ${b.methods.map((m) => `<tr${m.key === "m4" ? ' class="row-strong"' : ""}><td>${esc(m.label)}</td>
      ${sp.map((s) => `<td class="num">${m.acc[s] != null ? pct(m.acc[s]) : "—"}</td>`).join("")}
      <td class="num">${m.test_combined != null ? pct(m.test_combined) : "—"}</td>
      ${sp.map((s) => `<td class="num">${m.key === "m1b" ? "—" : m.row_f1[s] != null ? dec2(m.row_f1[s]) : "—"}</td>`).join("")}
      ${hw.map((h) => `<td class="num">${m.speed[h] != null ? fmtSec(m.speed[h]) : "—"}</td>`).join("")}</tr>`).join("")}</tbody>`;
}

// tooltip cho thanh biểu đồ
const tip = $("#tooltip");
document.addEventListener("mousemove", (e) => {
  const row = e.target.closest?.("[data-tip]");
  if (!row) { show(tip, false); return; }
  tip.textContent = row.dataset.tip;
  show(tip);
  const x = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8);
  tip.style.left = x + "px";
  tip.style.top = e.clientY + 14 + "px";
});

// Liên kết trực tiếp (tiện trình diễn, chụp màn hình): #bench · #doc=<doc_id>&method=m4 · #doc=<doc_id>&compare=1
async function boot() {
  await Promise.all([loadStatus(), loadSamples()]);
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.has("bench")) { document.querySelector('.tab[data-view="bench"]').click(); return; }
  const doc = h.get("doc");
  if (!doc) return;
  if (METHOD_INFO[h.get("method")]) { state.method = h.get("method"); renderMethods(); }
  $("#sample-select").value = doc;
  try { setDoc(await api(`/api/samples/${doc}`, { method: "POST" })); } catch (e) { showError(e.message); return; }
  $(h.has("compare") ? "#btn-compare" : "#btn-run").click();
}
boot();
