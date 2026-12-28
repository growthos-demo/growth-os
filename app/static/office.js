/* مكتب الوكالة — المشهد الأيزومتري + الحالة الحقيقية من الفحص */

const ISO = { sx: 46, sy: 23, zs: 29, ox: 462, oy: 252 };
const ROOM = { w: 10, d: 6.6, h: 2.6 };

const STATIONS = {
  researcher: { x: 1.10, y: 1.15, name: "الباحث", en: "Researcher", ini: "بح", z: 2.95 },
  analyst:    { x: 4.25, y: 1.00, name: "المحلل", en: "Analyst", ini: "تح", z: 2.95 },
  strategist: { x: 7.40, y: 1.20, name: "الاستراتيجي", en: "Strategist", ini: "ست", z: 2.95 },
  writer:     { x: 2.60, y: 4.45, name: "الكاتب", en: "Writer", ini: "كت", z: 2.25 },
  designer:   { x: 6.10, y: 4.35, name: "المصمم", en: "Designer", ini: "صم", z: 2.35 },
};

const STATUS_LABEL = { working: "شغال دلوقتي", done: "خلّص", queued: "في الانتظار", idle: "مستني" };

const DEMO = !!window.GROWTHOS_DEMO;
let STATE = null;
let SELECTED = "researcher";
let TAB = "team";
let pollTimer = null;
let labelEls = {};

/* ---------- projection ---------- */
function P(x, y, z = 0) {
  return [ISO.ox + (x - y) * ISO.sx, ISO.oy + (x + y) * ISO.sy - z * ISO.zs];
}
const pts = (arr) => arr.map((p) => p.join(",")).join(" ");
const poly = (arr, fill, stroke = "none", extra = "") =>
  `<polygon points="${pts(arr)}" fill="${fill}" stroke="${stroke}" ${extra}/>`;

function box(x, y, w, d, h, top, left, right, stroke = "rgba(255,255,255,.10)") {
  const a = P(x, y, h), b = P(x + w, y, h), c = P(x + w, y + d, h), dd = P(x, y + d, h);
  const e = P(x, y + d, 0), f = P(x + w, y + d, 0), g = P(x + w, y, 0);
  return (
    poly([a, b, c, dd], top, stroke) +
    poly([dd, c, f, e], left, stroke) +
    poly([b, c, f, g], right, stroke)
  );
}

/* ---------- scene ---------- */
function drawScene() {
  const statuses = (STATE && STATE.statuses) || {};
  const s = [];

  // defs
  s.push(`<defs>
    <linearGradient id="floorG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0a2321"/><stop offset="1" stop-color="#050d0d"/>
    </linearGradient>
    <linearGradient id="wallG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0a1a19"/><stop offset="1" stop-color="#07100f"/>
    </linearGradient>
    <linearGradient id="deskTop" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#173433"/><stop offset="1" stop-color="#0d1f1e"/>
    </linearGradient>
    <radialGradient id="glowT"><stop offset="0" stop-color="#2DD4BF" stop-opacity=".55"/><stop offset="1" stop-color="#2DD4BF" stop-opacity="0"/></radialGradient>
    <radialGradient id="glowL"><stop offset="0" stop-color="#A3E635" stop-opacity=".45"/><stop offset="1" stop-color="#A3E635" stop-opacity="0"/></radialGradient>
    <radialGradient id="glowQ"><stop offset="0" stop-color="#5b6b6f" stop-opacity=".28"/><stop offset="1" stop-color="#5b6b6f" stop-opacity="0"/></radialGradient>
    <filter id="blur8"><feGaussianBlur stdDeviation="8"/></filter>
  </defs>`);

  // floor
  s.push(poly([P(0, 0), P(ROOM.w, 0), P(ROOM.w, ROOM.d), P(0, ROOM.d)], "url(#floorG)", "#1c4a45"));

  // grid
  const grid = [];
  for (let x = 0; x <= ROOM.w; x += 0.8) grid.push(`<path d="M${P(x, 0).join(" ")} L${P(x, ROOM.d).join(" ")}" />`);
  for (let y = 0; y <= ROOM.d; y += 0.8) grid.push(`<path d="M${P(0, y).join(" ")} L${P(ROOM.w, y).join(" ")}" />`);
  s.push(`<g stroke="#1b4a45" stroke-width=".6" opacity=".55">${grid.join("")}</g>`);

  // walls
  s.push(poly([P(0, 0, ROOM.h), P(ROOM.w, 0, ROOM.h), P(ROOM.w, 0, 0), P(0, 0, 0)], "url(#wallG)", "#1c4a45"));
  s.push(poly([P(0, 0, ROOM.h), P(0, ROOM.d, ROOM.h), P(0, ROOM.d, 0), P(0, 0, 0)], "url(#wallG)", "#1c4a45"));

  // wall screen (live board)
  const ws = [P(3.0, 0, 1.95), P(6.6, 0, 1.95), P(6.6, 0, 1.15), P(3.0, 0, 1.15)];
  s.push(poly(ws, "rgba(45,212,191,.07)", "rgba(45,212,191,.35)"));
  const bars = [];
  const vals = [0.55, 0.3, 0.8, 0.45, 0.65, 0.35, 0.72];
  vals.forEach((v, i) => {
    const x0 = 3.25 + i * 0.46;
    bars.push(`<path d="M${P(x0, 0, 1.2).join(" ")} L${P(x0, 0, 1.2 + v * 0.65).join(" ")}" stroke="#2DD4BF" stroke-width="6" opacity="${0.25 + v * 0.5}" stroke-linecap="round"/>`);
  });
  s.push(bars.join(""));

  // glass partition
  s.push(poly([P(0.9, 3.2, 1.7), P(4.6, 3.2, 1.7), P(4.6, 3.2, 0), P(0.9, 3.2, 0)], "rgba(120,220,210,.05)", "rgba(120,220,210,.22)"));

  // plants
  [[0.35, 0.35], [9.15, 0.45], [0.4, 5.75], [9.1, 5.6]].forEach(([px, py]) => {
    s.push(box(px, py, 0.34, 0.34, 0.35, "#123a2e", "#0a1f19", "#0d2a21"));
    s.push(`<ellipse cx="${P(px + 0.17, py + 0.17, 0.75)[0]}" cy="${P(px + 0.17, py + 0.17, 0.75)[1]}" rx="13" ry="9" fill="#1f7a52" opacity=".85"/>`);
    s.push(`<ellipse cx="${P(px + 0.17, py + 0.17, 0.95)[0]}" cy="${P(px + 0.17, py + 0.17, 0.95)[1]}" rx="9" ry="6" fill="#2ea86f" opacity=".8"/>`);
  });

  // radar tower
  const rx = 8.75, ry = 5.1;
  s.push(box(rx, ry, 0.22, 0.22, 1.1, "#143230", "#0a1c1b", "#0e2523"));
  const rc = P(rx + 0.11, ry + 0.11, 1.35);
  s.push(`<circle cx="${rc[0]}" cy="${rc[1]}" r="16" fill="none" stroke="#2DD4BF" stroke-width="1.2" opacity=".55"/>`);
  s.push(`<circle cx="${rc[0]}" cy="${rc[1]}" r="7" fill="#2DD4BF" opacity=".8"/>`);

  // meeting table in the middle
  const tc = P(5.0, 3.1, 0);
  s.push(`<ellipse cx="${tc[0]}" cy="${tc[1]}" rx="62" ry="31" fill="#0c1c1b" stroke="rgba(94,234,212,.25)"/>`);
  s.push(`<ellipse cx="${tc[0]}" cy="${tc[1] - 7}" rx="62" ry="31" fill="#123130" stroke="rgba(94,234,212,.3)"/>`);
  [[-0.9, 0], [0.9, 0], [0, 0.95]].forEach(([dx, dy]) => {
    const p = P(5.0 + dx, 3.1 + dy, 0);
    s.push(`<ellipse cx="${p[0]}" cy="${p[1]}" rx="15" ry="9" fill="#0e2523" stroke="rgba(94,234,212,.18)"/>`);
  });


  // stations
  Object.entries(STATIONS).forEach(([key, st]) => {
    const status = statuses[key] || "idle";
    const glow = status === "working" ? "url(#glowT)" : status === "done" ? "url(#glowL)" : "url(#glowQ)";
    const cx = st.x + 0.8, cy = st.y + 0.5;

    // glow ring on the floor
    const g = P(cx, cy, 0.01);
    s.push(`<ellipse cx="${g[0]}" cy="${g[1]}" rx="82" ry="41" fill="${glow}"/>`);
    s.push(`<ellipse cx="${g[0]}" cy="${g[1]}" rx="58" ry="29" fill="none" stroke="${status === "working" ? "#2DD4BF" : status === "done" ? "#A3E635" : "#2a4a48"}" stroke-width="1" opacity="${status === "queued" || status === "idle" ? .45 : .8}"/>`);

    // shadow + desk
    const sh = P(st.x + 0.8, st.y + 0.55, 0);
    s.push(`<ellipse cx="${sh[0]}" cy="${sh[1]}" rx="52" ry="22" fill="rgba(0,0,0,.45)"/>`);
    s.push(box(st.x, st.y, 1.6, 1.0, 0.74, "url(#deskTop)", "#0c2120", "#102b28", "rgba(94,234,212,.22)"));

    // monitor
    const mTop = status === "working" ? "#5EEAD4" : status === "done" ? "#A3E635" : "#22625c";
    s.push(box(st.x + 0.48, st.y + 0.30, 0.62, 0.07, 0.66, mTop, "#0b2b2a", "#0d3331", "rgba(0,0,0,.25)"));
    if (status === "working") {
      const mp = P(st.x + 0.79, st.y + 0.33, 0.72);
      s.push(`<circle cx="${mp[0]}" cy="${mp[1]}" r="22" fill="#2DD4BF" opacity=".18" filter="url(#blur8)"/>`);
    }

    // chair
    s.push(box(st.x + 0.58, st.y + 1.04, 0.44, 0.32, 0.36, "#12262a", "#0b1719", "#0e1e21"));

    // agent avatar
    const a = P(cx, cy, 1.62);
    const ringColor = status === "working" ? "#2DD4BF" : status === "done" ? "#A3E635" : "#4b5c60";
    s.push(`<circle cx="${a[0]}" cy="${a[1]}" r="19" fill="#08110f" stroke="${ringColor}" stroke-width="2" opacity="${status === "queued" || status === "idle" ? .7 : 1}"/>`);
    s.push(`<circle cx="${a[0]}" cy="${a[1]}" r="5" fill="${ringColor}"/>`);
    if (status === "working") {
      s.push(`<circle cx="${a[0]}" cy="${a[1]}" r="26" fill="none" stroke="${ringColor}" stroke-width="1.2" opacity=".5">
        <animate attributeName="r" values="22;34;22" dur="2.2s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values=".55;.05;.55" dur="2.2s" repeatCount="indefinite"/>
      </circle>`);
    }
  });

  document.getElementById("scene").innerHTML = s.join("");
  buildLabels();
}

/* ---------- labels ---------- */
function buildLabels() {
  const wrap = document.getElementById("labels");
  const statuses = (STATE && STATE.statuses) || {};
  wrap.innerHTML = "";
  labelEls = {};

  Object.entries(STATIONS).forEach(([key, st]) => {
    const status = statuses[key] || "idle";
    const el = document.createElement("div");
    el.className = `agent-chip ${status} ${key === SELECTED ? "sel" : ""}`;
    el.innerHTML = `
      <div class="nm"><i></i>${st.name}</div>
      <div class="st">${STATUS_LABEL[status] || ""}</div>
      <div class="tail"></div>`;
    el.addEventListener("click", () => selectAgent(key));
    wrap.appendChild(el);
    labelEls[key] = el;
  });
  placeLabels();
}

function placeLabels() {
  const svg = document.getElementById("scene");
  const stage = document.getElementById("stage");
  if (!svg.getScreenCTM || !stage) return;
  const r = stage.getBoundingClientRect();
  const pt = svg.createSVGPoint();
  const m = svg.getScreenCTM();
  Object.entries(STATIONS).forEach(([key, st]) => {
    const el = labelEls[key];
    if (!el) return;
    const [X, Y] = P(st.x + 0.8, st.y + 0.5, st.z);
    pt.x = X; pt.y = Y;
    const p = pt.matrixTransform(m);
    el.style.left = p.x - r.left + "px";
    el.style.top = p.y - r.top + "px";
  });
}

/* ---------- state ---------- */
async function loadState() {
  if (DEMO) {
    STATE = window.GROWTHOS_STATE;
    render();
    return STATE;
  }
  const res = await fetch("/api/office/state");
  STATE = await res.json();
  render();
  return STATE;
}

function render() {
  if (!STATE) return;
  const b = STATE.business || {};
  document.getElementById("bizName").textContent = b.name || "مفيش نشاط";
  document.getElementById("bizMeta").textContent = [b.sector, b.area, b.city].filter(Boolean).join(" · ") || "—";

  const a = STATE.audit;
  document.getElementById("hudScore").textContent = a && a.overall != null ? a.overall + "%" : "—";
  document.getElementById("hudGaps").textContent = a ? a.findings : "—";
  const tasks = STATE.tasks || [];
  document.getElementById("hudTasks").textContent = tasks.length ? `${tasks.filter(t => t.done).length}/${tasks.length}` : "—";
  const pending = (STATE.approvals || []).filter(x => x.status === "pending").length;
  document.getElementById("hudAppr").textContent = pending || "0";

  document.getElementById("rcScore").textContent = a && a.overall != null ? a.overall + "%" : "—";
  document.getElementById("rcGaps").textContent = a ? a.findings : "—";
  document.getElementById("rcTasks").textContent = a ? a.plan_count : "—";
  document.getElementById("rcTime").textContent = a ? (a.created_at || "").slice(0, 10) : "—";

  const live = document.getElementById("live");
  const liveText = document.getElementById("liveText");
  const stage = document.getElementById("stage");
  if (STATE.running) {
    live.className = "live on";
    liveText.textContent = STATE.stage_detail || "الوكالة شغالة…";
    stage.classList.add("running");
    document.getElementById("runBtn").disabled = true;
  } else {
    stage.classList.remove("running");
    document.getElementById("runBtn").disabled = false;
    if (a) { live.className = "live ok"; liveText.textContent = "آخر تحليل جاهز"; }
    else { live.className = "live"; liveText.textContent = "مستني تشغيل التحليل"; }
  }

  drawScene();
  renderTeamBar();
  renderPanel();
  if (window.Office3D) window.Office3D.setState(STATE);
}

/* ---------- team bar ---------- */
function renderTeamBar() {
  const bar = document.getElementById("teamBar");
  const statuses = STATE.statuses || {};
  bar.innerHTML = "";
  (STATE.agents || []).forEach((ag) => {
    const st = statuses[ag.key] || "idle";
    const el = document.createElement("div");
    el.className = `member ${st} ${ag.key === SELECTED ? "sel" : ""}`;
    el.innerHTML = `<span class="dot"></span><span class="m-nm">${ag.name}</span><span class="m-st">${STATUS_LABEL[st] || ""}</span>`;
    el.addEventListener("click", () => selectAgent(ag.key));
    bar.appendChild(el);
  });
}

function selectAgent(key) {
  SELECTED = key;
  if (window.Office3D && window.Office3D.focus) window.Office3D.focus(key);
  TAB = "team";
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === "team"));
  render();
}

window.OfficePick = selectAgent;

/* ---------- panel ---------- */
function agentOutput(key) {
  const a = STATE.audit;
  if (!a) return "";
  const comps = (STATE.competitors || []).length;
  if (key === "researcher") return `قرأ موقع النشاط و${comps} مواقع منافسين`;
  if (key === "analyst") return `23 فحص · درجة ${a.overall}% · ${a.findings} فجوة`;
  if (key === "strategist") return `${a.plan_count} مهمة على 4 أسابيع · ${a.hours} ساعة تقديري`;
  if (key === "writer") return "ملخص تنفيذي + رسالة واتساب للعميل";
  if (key === "designer") return "تقرير PDF عربي 4 صفحات";
  return "";
}

function renderPanel() {
  const body = document.getElementById("panelBody");
  if (!STATE) { body.innerHTML = `<div class="loading">بيحمّل…</div>`; return; }

  if (TAB === "team") {
    const ag = (STATE.agents || []).find((x) => x.key === SELECTED);
    const st = (STATE.statuses || {})[SELECTED] || "idle";
    body.innerHTML = `
      <div class="p-head"><h3>${ag ? ag.name : ""}</h3><span>${ag ? ag.en : ""}</span></div>
      <div class="row-card">
        <p>${ag ? ag.role : ""}</p>
        <div class="meta"><span class="pill ${st === "working" ? "work" : st === "done" ? "ok" : ""}">${STATUS_LABEL[st]}</span></div>
      </div>
      <div class="p-head"><h3>آخر مخرجات</h3><span>من التحليل الحقيقي</span></div>
      <div class="row-card"><p>${agentOutput(SELECTED) || "لسه مفيش تحليل متشغل"}</p></div>
      <div class="p-head"><h3>الفريق كله</h3><span>${(STATE.agents || []).length} وكلاء</span></div>
      ${(STATE.agents || []).map((x) => {
        const s2 = (STATE.statuses || {})[x.key] || "idle";
        return `<div class="row-card" data-agent="${x.key}" style="cursor:pointer">
          <h4>${x.name} <span class="pill ${s2 === "working" ? "work" : s2 === "done" ? "ok" : ""}">${STATUS_LABEL[s2]}</span></h4>
          <p>${x.role}</p></div>`;
      }).join("")}`;
    body.querySelectorAll("[data-agent]").forEach((el) =>
      el.addEventListener("click", () => selectAgent(el.dataset.agent))
    );
    return;
  }

  if (TAB === "tasks") {
    const tasks = STATE.tasks || [];
    if (!tasks.length) { body.innerHTML = `<div class="loading">شغّل التحليل عشان الخطة تتولد</div>`; return; }
    const weeks = {};
    tasks.forEach((t) => { (weeks[t.week] = weeks[t.week] || []).push(t); });
    body.innerHTML =
      `<div class="p-head"><h3>خطة 30 يوم</h3><span>${tasks.filter(t => t.done).length}/${tasks.length} خلصت</span></div>` +
      Object.keys(weeks).sort().map((w) => `
        <div class="week-h">الأسبوع ${w}</div>
        ${weeks[w].map((t) => `
          <div class="task ${t.done ? "done" : ""}">
            <button class="cb ${t.done ? "on" : ""}" data-task="${t.id}">✓</button>
            <div>
              <span class="t-title">${t.title}</span>
              <span class="t-meta">تقديري ${t.minutes} دقيقة</span>
            </div>
          </div>`).join("")}
      `).join("");
    body.querySelectorAll("[data-task]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.task);
        if (DEMO) {
          const t = (STATE.tasks || []).find((x) => Number(x.id) === id);
          if (t) t.done = t.done ? 0 : 1;
          render();
          return;
        }
        await fetch(`/api/office/task/${id}/toggle`, { method: "POST" });
        await loadState();
      })
    );
    return;
  }

  if (TAB === "approvals") {
    const appr = STATE.approvals || [];
    if (!appr.length) { body.innerHTML = `<div class="loading">مفيش موافقات لسه</div>`; return; }
    body.innerHTML =
      `<div class="p-head"><h3>الموافقات</h3><span>${appr.filter(a => a.status === "pending").length} مستنية</span></div>` +
      appr.map((a) => `
        <div class="appr" data-appr="${a.id}">
          <h4>${a.title}<span class="status">${a.status === "approved" ? "معتمد" : a.status === "rejected" ? "مرفوض" : "مستني"}</span></h4>
          <pre>${(a.detail || "").replace(/</g, "&lt;")}</pre>
          <div class="acts">
            <button class="btn tiny ok" data-approve="${a.id}">اعتمد</button>
            <button class="btn tiny no" data-reject="${a.id}">ارفض</button>
          </div>
        </div>`).join("");
    body.querySelectorAll("[data-approve]").forEach((b) =>
      b.addEventListener("click", async () => {
        if (DEMO) { setDemoApproval(Number(b.dataset.approve), "approved"); return; }
        await fetch(`/api/office/approval/${b.dataset.approve}?status=approved`, { method: "POST" });
        await loadState();
      })
    );
    body.querySelectorAll("[data-reject]").forEach((b) =>
      b.addEventListener("click", async () => {
        if (DEMO) { setDemoApproval(Number(b.dataset.reject), "rejected"); return; }
        await fetch(`/api/office/approval/${b.dataset.reject}?status=rejected`, { method: "POST" });
        await loadState();
      })
    );
    return;
  }

  if (TAB === "report") {
    const a = STATE.audit;
    if (!a) { body.innerHTML = `<div class="loading">شغّل التحليل عشان التقرير يتولد</div>`; return; }
    const AX = { visibility: "الظهور", trust: "الثقة", conversion: "التحويل", content: "المحتوى" };
    body.innerHTML = `
      <div class="p-head"><h3>التقرير</h3><span>${(a.created_at || "").slice(0, 10)}</span></div>
      <div class="score-big"><b>${a.overall}%</b><span>من 23 فحص</span></div>
      ${Object.entries(AX).map(([k, label]) => {
        const v = (a.axes || {})[k];
        return `<div class="axis">
          <div class="axis-top"><span>${label}</span><b>${v != null ? v + "%" : "—"}</b></div>
          <div class="axis-bar"><span class="${v != null && v < 40 ? "low" : ""}" style="width:${v || 0}%"></span></div>
        </div>`;
      }).join("")}
      <div class="p-head" style="margin-top:16px"><h3>أهم الفجوات</h3><span>${a.findings} فجوة</span></div>
      ${(a.top || []).map((f) => `<div class="find"><b>${f.label}</b>${f.evidence}</div>`).join("")}
      <div class="link-row">
        <a class="btn tiny" href="${DEMO ? "report.html" : "/business/" + STATE.business.id + "/report"}">التقرير الكامل</a>
        <a class="btn tiny" href="${DEMO ? "report.pdf" : "/business/" + STATE.business.id + "/report.pdf"}">تحميل PDF</a>
      </div>`;
    return;
  }
}

/* ---------- run ---------- */
function setDemoApproval(id, status) {
  const a = (STATE.approvals || []).find((x) => Number(x.id) === id);
  if (a) a.status = status;
  render();
}

function demoNotice() {
  let el = document.getElementById("demoNotice");
  if (el) { el.remove(); return; }
  const a = (STATE && STATE.audit) || {};
  el = document.createElement("div");
  el.id = "demoNotice";
  el.setAttribute("role", "dialog");
  el.style.cssText = "position:fixed; inset:0; z-index:50; display:flex; align-items:center; justify-content:center; padding:20px; background:rgba(3,7,8,.72); backdrop-filter:blur(6px)";
  el.innerHTML = `
    <div style="max-width:520px; width:100%; background:#0a1214; border:1px solid rgba(45,212,191,.35); border-radius:18px; padding:22px; font-family:PlexAR, system-ui, sans-serif; color:#e9f1f2">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px">
        <b style="font-size:15px">نسخة عرض ثابتة</b>
        <span style="font-size:11px; color:#2dd4bf; border:1px solid rgba(45,212,191,.4); border-radius:99px; padding:3px 10px">STATIC DEMO</span>
      </div>
      <p style="font-size:13.5px; line-height:1.9; color:#b8c8cb; margin:0 0 10px">
        التحليل الحي بيشتغل على السيرفر المحلي (Python + FastAPI)، مش في النسخة الثابتة دي.
        اللي شايفه هنا نتيجة فحص حقيقية لعيادة طلّه لطب الأسنان اتعملت بتاريخ
        <b style="color:#e9f1f2">${(a.created_at || "").slice(0, 10) || "—"}</b>:
        ${a.overall != null ? a.overall + "% درجة، " : ""}${a.findings != null ? a.findings + " فجوة، " : ""}${a.plan_count != null ? a.plan_count + " مهمة" : ""}.
      </p>
      <p style="font-size:12.5px; line-height:1.9; color:#8ca1a7; margin:0 0 16px">
        لتشغيل فحص لموقعك: نزّل المشروع وشغّل <code style="color:#2dd4bf">python run.py</code>،
        وبعدها زر «ابدأ التحليل» بيشتغل على السيرفر المحلي وبيولّد تقرير جديد.
      </p>
      <button id="demoClose" class="btn primary" style="width:100%">تمام</button>
    </div>`;
  document.body.appendChild(el);
  el.addEventListener("click", (e) => { if (e.target === el || e.target.id === "demoClose") el.remove(); });
}

async function runAudit() {
  if (DEMO) { demoNotice(); return; }
  const btn = document.getElementById("runBtn");
  btn.disabled = true;
  await fetch("/api/office/run", { method: "POST" });
  await loadState();
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    const s = await loadState();
    if (!s.running) { clearInterval(pollTimer); pollTimer = null; }
  }, 900);
}

/* ---------- init ---------- */
document.querySelectorAll("#tabs button").forEach((b) =>
  b.addEventListener("click", () => {
    TAB = b.dataset.tab;
    document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
    renderPanel();
  })
);
document.getElementById("runBtn").addEventListener("click", runAudit);
window.addEventListener("resize", placeLabels);

(async function init() {
  if (DEMO) {
    const b = document.getElementById("runBtn");
    if (b) b.textContent = "نسخة عرض · تحليل تجريبي";
    await loadState();
    return;
  }
  const s = await loadState();
  if (!s.audit && !s.running) {
    setTimeout(runAudit, 700);
  } else if (s.running) {
    pollTimer = setInterval(async () => {
      const st = await loadState();
      if (!st.running) { clearInterval(pollTimer); pollTimer = null; }
    }, 900);
  }
})();
