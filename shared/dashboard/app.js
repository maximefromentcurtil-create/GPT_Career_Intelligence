const $ = (id) => document.getElementById(id);
const STAGES = [
  { key: "lead", label: "Leads", color: "#b9c6c7" },
  { key: "screened", label: "Screened", color: "#d5ac63" },
  { key: "tailored", label: "Tailored", color: "#ce765f" },
  { key: "submitted", label: "Submitted", color: "#507f98" },
];
const ADVANCED = new Set(["Phone Screen", "Interview", "Take-Home", "Final Round", "Offer"]);
const TERMINAL = new Set(["Rejected", "Withdrawn", "Ghosted"]);
const OUTCOMES = [
  { key: "Applied", label: "Applied", color: "#bac9ce" },
  { key: "In process", label: "In process", color: "#507f98" },
  { key: "Rejected", label: "Rejected", color: "#ce765f" },
  { key: "Ghosted", label: "Ghosted", color: "#d5ac63" },
  { key: "Withdrawn", label: "Withdrawn", color: "#9da9ab" },
];
let allJobs = [];
let asOf = "";

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
function clear(element) { element.replaceChildren(); }
function parseDay(value) { return /^\d{4}-\d{2}-\d{2}$/.test(value || "") ? new Date(`${value}T12:00:00`) : null; }
function dateText(value) { const d = parseDay(value); return d ? d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—"; }
function shortDate(value) { const d = parseDay(value); return d ? d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }) : "—"; }
function count(jobs, predicate) { return jobs.filter(predicate).length; }
function safeUrl(value) { try { const url = new URL(value); return ["https:", "http:"].includes(url.protocol) ? url.href : ""; } catch { return ""; } }
function selectedJobs() {
  const period = $("period").value;
  const market = $("market").value;
  const country = $("country").value;
  const source = $("source").value;
  const now = parseDay(asOf) || new Date();
  const cutoff = new Date(now);
  if (period !== "all") cutoff.setDate(cutoff.getDate() - Number(period) + 1);
  return allJobs.filter(job =>
    (market === "all" || job.market === market) &&
    (country === "all" || job.country === country) &&
    (source === "all" || job.source === source) &&
    (period === "all" || (parseDay(job.captured) && parseDay(job.captured) >= cutoff))
  );
}
function fillOptions(id, values, labels = {}) {
  const select = $(id);
  for (const value of [...new Set(values.filter(Boolean))].sort()) {
    const option = node("option", "", labels[value] || value);
    option.value = value;
    select.append(option);
  }
}
function dueJobs(jobs) {
  const today = asOf;
  return jobs.filter(job => job.stage === "submitted" && job.next_date && job.next_date <= today && !TERMINAL.has(job.status));
}
function renderMetrics(jobs) {
  const sent = count(jobs, j => !!j.status);
  const inProcess = count(jobs, j => ADVANCED.has(j.status));
  $("metric-tracked").textContent = jobs.length;
  $("metric-sent").textContent = sent;
  $("metric-process").textContent = inProcess;
  $("metric-due").textContent = dueJobs(jobs).length;
  $("sent-detail").textContent = `${sent ? Math.round(sent / jobs.length * 100) : 0}% of tracked opportunities`;
  $("process-detail").textContent = sent ? `${Math.round(inProcess / sent * 100)}% of sent applications` : "No sent applications yet";
}
function renderPipeline(jobs) {
  const bar = $("pipeline-bar"), list = $("pipeline-list");
  clear(bar); clear(list);
  const total = jobs.length;
  for (const stage of STAGES) {
    const number = count(jobs, job => job.stage === stage.key);
    if (number) {
      const segment = node("div");
      segment.style.width = `${number / total * 100}%`;
      segment.style.background = stage.color;
      segment.title = `${stage.label}: ${number}`;
      bar.append(segment);
    }
    const item = node("div", "pipeline-item");
    item.style.setProperty("--item-color", stage.color);
    item.append(node("strong", "", String(number)), node("span", "", stage.label));
    list.append(item);
  }
  bar.setAttribute("aria-label", STAGES.map(s => `${s.label}: ${count(jobs, j => j.stage === s.key)}`).join(", "));
}
function outcomeKey(job) { return ADVANCED.has(job.status) ? "In process" : job.status; }
function renderOutcomes(jobs) {
  const sent = jobs.filter(job => !!job.status);
  const total = sent.length;
  const list = $("outcome-list"); clear(list);
  let angle = 0;
  const slices = [];
  for (const outcome of OUTCOMES) {
    const number = count(sent, j => outcomeKey(j) === outcome.key);
    const next = angle + (total ? number / total * 360 : 0);
    if (number) slices.push(`${outcome.color} ${angle}deg ${next}deg`);
    angle = next;
    const row = node("div", "outcome-row");
    const label = node("span");
    const dot = node("i", "dot"); dot.style.background = outcome.color;
    label.append(dot, document.createTextNode(outcome.label));
    row.append(label, node("strong", "", String(number)));
    list.append(row);
  }
  $("outcome-donut").style.background = slices.length ? `conic-gradient(${slices.join(", ")})` : "#edf0ee";
  $("outcome-donut").setAttribute("aria-label", OUTCOMES.map(o => `${o.label}: ${count(sent, j => outcomeKey(j) === o.key)}`).join(", "));
  $("donut-count").textContent = total;
}
function renderActivity(jobs) {
  const chart = $("activity-chart"); clear(chart);
  const now = parseDay(asOf) || new Date();
  const months = Array.from({ length: 6 }, (_, index) => {
    const date = new Date(now.getFullYear(), now.getMonth() - 5 + index, 1);
    return { key: `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`, label: date.toLocaleDateString("en-GB", { month: "short" }) };
  });
  const values = months.map(month => ({ ...month, captured: count(jobs, j => j.captured?.startsWith(month.key)), sent: count(jobs, j => j.applied_on?.startsWith(month.key) && !!j.status) }));
  const maximum = Math.max(1, ...values.flatMap(value => [value.captured, value.sent]));
  for (const value of values) {
    const group = node("div", "month-group");
    const bars = node("div", "month-bars");
    for (const [key, label] of [["captured", "Captured"], ["sent", "Sent"]]) {
      const bar = node("div", `bar ${key === "captured" ? "capture" : "applied"}`);
      bar.style.height = value[key] ? `${Math.max(2, value[key] / maximum * 100)}%` : "0";
      bar.title = `${value.label}: ${value[key]} ${label.toLowerCase()}`;
      bars.append(bar);
    }
    group.append(bars, node("span", "month-label", value.label));
    chart.append(group);
  }
  chart.setAttribute("aria-label", values.map(v => `${v.label}: ${v.captured} captured, ${v.sent} sent`).join("; "));
}
function renderCountries(jobs) {
  const list = $("country-list"); clear(list);
  const counts = new Map();
  for (const job of jobs) counts.set(job.country || "Unknown", (counts.get(job.country || "Unknown") || 0) + 1);
  const values = [...counts].sort((a, b) => b[1] - a[1]).slice(0, 5);
  if (!values.length) { list.append(node("p", "empty", "No locations in this view.")); return; }
  const maximum = values[0][1];
  for (const [country, number] of values) {
    const row = node("div", "country-row");
    const top = node("div", "country-top");
    top.append(node("span", "", country), node("strong", "", String(number)));
    const track = node("div", "track"), fill = node("span");
    fill.style.width = `${number / maximum * 100}%`;
    track.append(fill); row.append(top, track); list.append(row);
  }
}
function renderAttention(jobs) {
  const list = $("attention-list"); clear(list);
  const due = dueJobs(jobs).sort((a, b) => a.next_date.localeCompare(b.next_date));
  $("attention-count").textContent = `${due.length} due`;
  if (!due.length) { list.append(node("p", "attention-empty", "No follow-ups are due in this view.")); return; }
  for (const job of due.slice(0, 6)) {
    const item = node("div", "attention-item");
    const content = node("div");
    content.append(node("strong", "", job.company || "Unknown company"), node("span", "", `${job.role || "Untitled role"} · ${job.status}`));
    item.append(node("div", "attention-date", shortDate(job.next_date)), content);
    list.append(item);
  }
}
function recordRank(job) {
  if (job.stage === "submitted" && job.next_date && job.next_date <= asOf && !TERMINAL.has(job.status)) return 0;
  return { tailored: 1, screened: 2, lead: 3, submitted: 4 }[job.stage] ?? 5;
}
function renderRecords(jobs) {
  const query = $("search").value.trim().toLocaleLowerCase();
  const filtered = jobs.filter(job => `${job.company} ${job.role} ${job.location}`.toLocaleLowerCase().includes(query));
  const sort = $("sort").value;
  filtered.sort((a, b) => {
    if (sort === "company") return a.company.localeCompare(b.company) || a.role.localeCompare(b.role);
    if (sort === "score") return (Number(b.score) || -1) - (Number(a.score) || -1) || b.captured.localeCompare(a.captured);
    if (sort === "newest") return b.captured.localeCompare(a.captured);
    return recordRank(a) - recordRank(b) || (a.next_date || "9999").localeCompare(b.next_date || "9999") || b.captured.localeCompare(a.captured);
  });
  $("record-count").textContent = `(${filtered.length})`;
  const body = $("records-body"); clear(body);
  $("records-empty").hidden = filtered.length !== 0;
  for (const job of filtered) {
    const tr = node("tr"), title = node("td"), company = node("span", "company-name");
    const link = safeUrl(job.url);
    if (link) { const anchor = node("a", "", job.company || "Unknown company"); anchor.href = link; anchor.target = "_blank"; anchor.rel = "noopener noreferrer"; company.append(anchor); }
    else company.textContent = job.company || "Unknown company";
    title.append(company, node("span", "role-name", job.role || "Untitled role"));
    const stage = node("td");
    stage.append(node("span", `stage-pill ${job.stage}`, job.stage === "submitted" ? job.status : job.stage));
    tr.append(title, stage, node("td", "score", job.score ? `${job.score}/100` : "—"), node("td", "", [job.location, job.country].filter(Boolean).join(", ") || "—"), node("td", "", dateText(job.captured)), node("td", "", dateText(job.next_date)));
    body.append(tr);
  }
}
function render() {
  const jobs = selectedJobs();
  renderMetrics(jobs); renderPipeline(jobs); renderOutcomes(jobs);
  renderActivity(jobs); renderCountries(jobs); renderAttention(jobs); renderRecords(jobs);
}
async function refresh() {
  $("refresh").disabled = true;
  try {
    const response = await fetch("/api/jobs", { cache: "no-store" });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
    allJobs = payload.jobs;
    asOf = payload.as_of;
    $("as-of").textContent = dateText(asOf);
    $("footer-date").textContent = `Updated ${dateText(asOf)}`;
    $("refreshed").textContent = `Refreshed ${new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`;
    $("error").hidden = true;
    for (const id of ["market", "country", "source"]) {
      const previous = $(id).value;
      $(id).replaceChildren($(id).firstElementChild);
      fillOptions(id, allJobs.map(job => job[id]), id === "source" ? { chat: "Shared in chat", sweep: "Sweep" } : {});
      if ([...$(id).options].some(option => option.value === previous)) $(id).value = previous;
    }
    render();
  } catch (error) {
    $("error").textContent = `Could not load job data: ${error.message}`;
    $("error").hidden = false;
    $("refreshed").textContent = "Refresh failed";
  } finally { $("refresh").disabled = false; }
}
for (const id of ["period", "market", "country", "source", "search", "sort"]) $(id).addEventListener(id === "search" ? "input" : "change", render);
$("clear-filters").addEventListener("click", () => { for (const id of ["period", "market", "country", "source"]) $(id).value = "all"; $("search").value = ""; render(); });
$("refresh").addEventListener("click", refresh);
refresh();
