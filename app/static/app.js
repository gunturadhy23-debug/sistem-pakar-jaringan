"use strict";

// Ambil basis pengetahuan dari server, gambar form, lalu hitung ulang diagnosis tiap jawaban berubah.
const state = { kb: null, facts: {}, timer: null, controller: null };
const $ = (id) => document.getElementById(id);

/** Buat elemen DOM. Teks dimasukkan lewat textContent supaya aman dari injeksi HTML. */
function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child != null) node.append(child.nodeType ? child : document.createTextNode(child));
  }
  return node;
}

const fmt = (n) => Number(n).toFixed(3).replace(/0+$/, "").replace(/\.$/, ".0");

// ---------- form gejala ----------
function levelLabel(value) {
  const level = state.kb.cf_levels.find((l) => l.value === value);
  return value ? level.label : "";
}

function renderSymptom(symptom) {
  const levels = state.kb.cf_levels;
  const row = h("div", { class: "symptom", id: `row-${symptom.id}` },
    h("div", { class: "symptom-text" }, h("span", { class: "code" }, symptom.id), symptom.text),
    h("div", { class: "symptom-hint" }, symptom.hint),
    h("div", { class: "meter" },
      h("div", { class: "bars", role: "group", "aria-label": `Tingkat keyakinan untuk ${symptom.text}` },
        levels.slice(1).map((level) =>
          h("button", {
            type: "button", class: "bar", "data-value": level.value, "aria-label": level.label, title: level.label,
            "aria-pressed": "false",
            onclick: () => setFact(symptom.id, state.facts[symptom.id] === level.value ? 0 : level.value),
          }))),
      h("span", { class: "level-label" })));
  return row;
}

function paintSymptom(id) {
  const row = $(`row-${id}`);
  const value = state.facts[id] || 0;
  row.classList.toggle("active", value > 0);
  row.querySelectorAll(".bar").forEach((bar) => {
    const lit = Number(bar.dataset.value) <= value;
    bar.classList.toggle("lit", lit);
    bar.setAttribute("aria-pressed", String(Number(bar.dataset.value) === value));
  });
  row.querySelector(".level-label").textContent = levelLabel(value);
}

function setFact(id, value) {
  if (value > 0) state.facts[id] = value; else delete state.facts[id];
  paintSymptom(id);
  scheduleDiagnosis();
}

function replaceFacts(facts) {
  state.facts = { ...facts };
  state.kb.symptoms.forEach((s) => paintSymptom(s.id));
  scheduleDiagnosis();
}

// ---------- diagnosis ----------
function scheduleDiagnosis() {
  clearTimeout(state.timer);
  state.timer = setTimeout(runDiagnosis, 80);
}

async function runDiagnosis() {
  state.controller?.abort();            // batalkan permintaan lama agar hasil tidak tertukar
  state.controller = new AbortController();
  try {
    const response = await fetch("/api/diagnose", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ facts: state.facts }), signal: state.controller.signal,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Permintaan gagal.");
    renderResults(data);
  } catch (error) {
    if (error.name === "AbortError") return;
    $("results-body").replaceChildren(h("p", { class: "error" },
      `Diagnosis gagal dihitung: ${error.message} Pastikan server masih berjalan, lalu coba lagi.`));
  }
}

function renderTrace(dx) {
  const rules = dx.fired_rules.map((rule) => {
    const premises = rule.premises.map((p) => `${p.id} (${p.cf.toFixed(1)})`).join(" DAN ");
    return h("div", { class: "trace-rule" },
      h("b", {}, `${rule.id}: `), `JIKA ${premises}`, h("br"),
      `bukti = min = ${rule.evidence.toFixed(2)}`, h("br"),
      `CF = ${rule.expert_cf.toFixed(2)} x ${rule.evidence.toFixed(2)} = ${fmt(rule.cf)}`);
  });
  const combos = dx.steps.slice(1).map((s) =>
    h("div", { class: "trace-rule" },
      h("b", {}, `Gabung ${s.rule}: `),
      `${fmt(s.before)} + ${fmt(s.rule_cf)} x (1 - ${fmt(s.before)}) = ${fmt(s.after)}`));
  return h("details", { class: "why" },
    h("summary", {}, `Kenapa hasilnya begini? (${dx.fired_rules.length} aturan)`),
    h("div", { class: "trace" }, rules, combos));
}

function renderDiagnosis(dx, index) {
  return h("article", { class: `dx${index === 0 ? " top" : ""}` },
    h("div", { class: "dx-head" },
      h("div", {},
        index === 0 ? h("span", { class: "tag" }, "Paling mungkin") : null,
        h("h3", { class: "dx-name" }, dx.name)),
      h("div", { class: "dx-score" },
        h("span", { class: "dx-percent" }, `${Math.round(dx.percent)}%`),
        h("span", { class: "dx-label" }, dx.label))),
    h("div", { class: "cf-track", role: "img", "aria-label": `Tingkat kepastian ${Math.round(dx.percent)} persen` },
      h("div", { class: "cf-fill", style: `width:${dx.percent}%` })),
    h("p", { class: "dx-desc" }, dx.description),
    h("h4", {}, "Yang bisa dicoba"),
    h("ul", {}, dx.solutions.map((s) => h("li", {}, s))),
    renderTrace(dx));
}

function renderResults(data) {
  const body = $("results-body");
  const parts = data.warnings.map((w) => h("p", { class: "warning" }, w));
  if (data.message) {
    const empty = !Object.keys(data.facts).length;
    parts.push(h("p", { class: "empty" }, empty
      ? [h("strong", {}, "Belum ada gejala. "), "Mulai dari bagian \"Siapa yang terdampak?\" atau pilih salah satu kasus contoh."]
      : data.message));
  } else {
    parts.push(h("p", { class: "summary" },
      `${data.fired_count} dari ${data.total_rules} aturan menyala, ${data.diagnoses.length} kemungkinan penyebab.`));
    data.diagnoses.forEach((dx, i) => parts.push(renderDiagnosis(dx, i)));
  }
  body.replaceChildren(...parts);
}

// ---------- mulai ----------
async function init() {
  try {
    const response = await fetch("/api/knowledge");
    state.kb = await response.json();
  } catch {
    $("results-body").replaceChildren(h("p", { class: "error" },
      "Basis pengetahuan gagal dimuat. Jalankan ulang server dengan: python -m app.main"));
    return;
  }
  const { kb } = state;
  $("method").textContent = `${kb.meta.method}, ${kb.rule_count} aturan`;
  $("refs").textContent = `Rujukan: ${kb.meta.references.join("; ")}.`;

  $("groups").replaceChildren(...kb.categories.map((category) =>
    h("section", { class: "group" },
      h("h3", {}, category.title),
      kb.symptoms.filter((s) => s.category === category.id).map(renderSymptom))));

  $("examples").replaceChildren(...kb.examples.map((ex) =>
    h("button", { type: "button", class: "chip", onclick: () => replaceFacts(ex.facts) }, ex.name)));
  $("reset").addEventListener("click", () => replaceFacts({}));
  runDiagnosis();
}

init();
