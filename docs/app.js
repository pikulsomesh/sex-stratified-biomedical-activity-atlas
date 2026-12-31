"use strict";

const BUCKETS = {
  female_predominant_or_specific: "Female-specific or female-predominant",
  male_predominant_or_specific: "Male-specific or male-predominant",
  shared_or_sex_neutral: "Shared by both sexes",
  unassigned_or_missing: "Unassigned or missing",
};
const RECORD = {
  female_predominant_or_specific: "Female terms only",
  male_predominant_or_specific: "Male terms only",
  shared_or_sex_neutral: "Both female and male terms",
  unassigned_or_missing: "No sex term",
};
const TABLES = ["condition_summary", "papers_by_year", "approvals_by_year", "grants_by_year",
  "country_counts", "coverage", "source_rows"];
const EU_EEA = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IS IT LI LT LU LV MT NL NO PL PT RO SE SI SK".split(" ");

const $ = (id) => document.getElementById(id);
const data = {};
let snapshot = "";
let selected = "";

function el(tag, text, attrs) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  return node;
}

function link(url, text) {
  return /^https?:\/\//.test(url || "")
    ? el("a", text, { href: url, rel: "noopener" })
    : el("span", text);
}

function repoLink(path, text) {
  return link("https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas/blob/main/" + path, text);
}

async function load(name) {
  const response = await fetch(`data/${name}.json`);
  if (!response.ok) throw new Error(name);
  const payload = await response.json();
  snapshot = payload.snapshot_id;
  return payload.rows.map((values) => {
    const row = {};
    payload.columns.forEach((column, i) => {
      const value = values[i];
      row[column] = payload.url_columns.includes(column) && value !== "" ? payload.urls[value] : value;
    });
    return row;
  });
}

const fmt = (v) => (v === null || v === undefined || v === "" ? "n/c" : Number(v).toLocaleString("en-US"));
const add = (map, key, value) => map.set(key, (map.get(key) || 0) + Number(value || 0));

function options(select, entries, first) {
  select.replaceChildren(el("option", first, { value: "" }));
  for (const [value, label] of entries) select.append(el("option", label, { value }));
}

function setup() {
  const conditions = data.condition_summary;
  options($("bucket"), Object.entries(BUCKETS), "All categories");
  options($("record"), Object.entries(RECORD), "Any");
  options($("condition"), conditions.map((c) => [c.condition_id, c.condition_name])
    .sort((a, b) => a[1].localeCompare(b[1])), "All listed");
  options($("funder"), [...new Set(data.grants_by_year.map((r) => r.funder_type))].filter(Boolean).sort()
    .map((v) => [v, v]), "All funder types");
  const names = new Intl.DisplayNames(["en"], { type: "region" });
  const codes = [...new Set(data.country_counts
    .filter((r) => r.dimension !== "grant_funder").map((r) => r.country))];
  options($("country"), codes.filter((c) => /^[A-Z]{2}$/.test(c)).map((c) => [c, names.of(c) || c])
    .sort((a, b) => a[1].localeCompare(b[1])), "All countries");
  const years = [...new Set([...data.papers_by_year, ...data.approvals_by_year, ...data.grants_by_year]
    .map((r) => Number(r.year)).filter((y) => y > 1900))].sort((a, b) => a - b);
  for (const id of ["from", "to"]) {
    $(id).replaceChildren(...years.map((y) => el("option", y, { value: y })));
  }
  $("from").value = years[0];
  $("to").value = years[years.length - 1];
  $("from").dataset.first = $("from").value;
  $("to").dataset.last = $("to").value;
  $("filter-form").addEventListener("change", () => { selected = $("condition").value; render(); });
  $("filters").hidden = false;
  $("filters-toggle").hidden = false;
  $("filters-toggle").addEventListener("click", () => {
    const open = $("filters").classList.toggle("open");
    $("filters-toggle").setAttribute("aria-expanded", String(open));
  });
  $("measure").addEventListener("change", render);
}

function filters() {
  return {
    bucket: $("bucket").value, group: $("group").value, condition: $("condition").value,
    record: $("record").value, jurisdiction: $("jurisdiction").value, funder: $("funder").value,
    country: $("country").value, from: Number($("from").value), to: Number($("to").value),
  };
}

function inWindow(year, f) {
  // Records with no year count only while the window is left at its full width.
  if (!year) return $("from").value === $("from").dataset.first && $("to").value === $("to").dataset.last;
  return Number(year) >= f.from && Number(year) <= f.to;
}

/* Papers per condition and year for the chosen record-level sex category. */
function paperYears(f) {
  const variants = new Map();
  for (const r of data.papers_by_year) {
    const key = `${r.condition_id}|${r.year}`;
    if (!variants.has(key)) variants.set(key, {});
    variants.get(key)[r.query_variant] = Number(r.count);
  }
  const out = new Map();
  for (const [key, v] of variants) {
    const all = v.condition_only || 0, female = v.female_terms || 0, male = v.male_terms || 0;
    const both = v.female_and_male_terms || 0;
    const value = {
      "": all,
      female_predominant_or_specific: female - both,
      male_predominant_or_specific: male - both,
      shared_or_sex_neutral: both,
      unassigned_or_missing: all - female - male + both,
    }[f.record];
    out.set(key, Math.max(value, 0));
  }
  return out;
}

function compute(f) {
  const papers = new Map(), approvals = new Map(), grants = new Map(), money = new Map();
  const jurisdictionOfCountry = f.country === "US" ? "US" : EU_EEA.includes(f.country) ? "EU_EEA" : "none";
  if (f.country) {
    for (const r of data.country_counts) {
      if (r.country !== f.country) continue;
      if (r.dimension === "paper_affiliation") add(papers, r.condition_id, r.count);
      if (r.dimension === "grant_recipient") add(grants, r.condition_id, r.count);
    }
  } else {
    for (const [key, value] of paperYears(f)) {
      const [condition, year] = key.split("|");
      if (inWindow(year, f)) add(papers, condition, value);
    }
    for (const r of data.grants_by_year) {
      if (!inWindow(r.year, f) || (f.funder && r.funder_type !== f.funder)) continue;
      if (f.record && r.record_sex_bucket !== f.record) continue;
      add(grants, r.condition_id, r.grant_count);
      add(money, r.condition_id, r.commitment_usd);
    }
  }
  for (const r of data.approvals_by_year) {
    if (!inWindow(r.year, f) || (f.jurisdiction && r.jurisdiction !== f.jurisdiction)) continue;
    if (f.record && r.record_sex_bucket !== f.record) continue;
    if (f.country && r.jurisdiction !== jurisdictionOfCountry) continue;
    add(approvals, r.condition_id, r.count);
  }
  const collected = (dimension) => data.source_rows.some((s) => s.dimension === dimension &&
    (s.status === "collected" || s.status === "partial"));
  const value = (map, id, available) => (available ? map.get(id) || 0 : null);
  return data.condition_summary.filter((c) =>
    (!f.bucket || c.sex_bucket === f.bucket) &&
    (!f.condition || c.condition_id === f.condition) &&
    (!f.group || (f.group === "cancer") === (c.is_cancer === "true")))
    .map((c) => ({
      ...c,
      papers: value(papers, c.condition_id, c.papers_total !== "" &&
        !(f.country && (f.record))),
      approvals: value(approvals, c.condition_id, collected("approvals")),
      grants: value(grants, c.condition_id, collected("grants") && !(f.country && (f.record || f.funder))),
      money: value(money, c.condition_id, collected("grants") && !f.country),
    }));
}

function svg(tag, attrs, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function barChart(pairs, labelWidth) {
  const width = 760, step = 24, height = Math.max(pairs.length * step + 6, 30);
  const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, width, height, role: "img" });
  const peak = Math.max(...pairs.map((p) => p[1]), 1);
  pairs.forEach(([label, value], i) => {
    const y = i * step + 2, length = Math.max((width - labelWidth - 90) * value / peak, value ? 2 : 0);
    const group = svg("g", {});
    group.append(svg("title", {}, `${label}: ${fmt(value)}`),
      svg("rect", { class: "hit", x: 0, y, width, height: step }),
      svg("text", { class: "muted", x: labelWidth - 8, y: y + 14, "text-anchor": "end" },
        label.length > 42 ? label.slice(0, 41) + "…" : label),
      svg("rect", { class: "bar", x: labelWidth, y: y + 3, width: length, height: 14, rx: 3 }),
      svg("text", { x: labelWidth + length + 6, y: y + 14 }, fmt(value)));
    root.append(group);
  });
  return root;
}

function fillTable(table, headers, rows) {
  const head = el("tr");
  headers.forEach((h) => head.append(el("th", h)));
  table.replaceChildren(head);
  for (const cells of rows) {
    const tr = el("tr");
    for (const content of cells) {
      const td = el("td");
      td.append(content instanceof Node ? content : document.createTextNode(content));
      tr.append(td);
    }
    table.append(tr);
  }
}

function sourceLinks(c) {
  const box = el("p", "Sources: ");
  for (const [field, label] of [["source_url_papers", "papers query"], ["source_url_fda", "US label query"],
    ["source_url_ema", "EU medicines file"]]) {
    if (c[field]) box.append(link(c[field], label), document.createTextNode(" · "));
  }
  box.append(repoLink(`data/snapshots/${snapshot}/manifests`, "grant and other manifests"),
    document.createTextNode(` · snapshot ${snapshot}`));
  return box;
}

function detail(f, rows) {
  const section = $("detail");
  const c = rows.find((r) => r.condition_id === selected);
  section.hidden = !c;
  if (!c) return;
  section.replaceChildren(el("h2", c.condition_name),
    el("p", `${BUCKETS[c.sex_bucket]} (basis: ${c.sex_basis.replace("_", " ")})`, { class: "muted" }),
    sourceLinks(c));
  const years = [...paperYears(f)].filter(([key]) => key.startsWith(c.condition_id + "|"))
    .map(([key, value]) => [key.split("|")[1], value])
    .filter(([year]) => inWindow(year, f)).sort((a, b) => a[0] - b[0]);
  if (years.length) section.append(el("h3", "Papers by publication year"), barChart(years, 60));
  const sexRows = Object.entries(RECORD).map(([bucket, label]) => {
    const sum = (table, field) => data[table].filter((r) => r.condition_id === c.condition_id &&
      r.record_sex_bucket === bucket && inWindow(r.year, f)).reduce((a, r) => a + Number(r[field]), 0);
    let papers = 0;
    for (const [key, value] of paperYears({ ...f, record: bucket })) {
      const [condition, year] = key.split("|");
      if (condition === c.condition_id && inWindow(year, f)) papers += value;
    }
    return [label, fmt(papers), fmt(sum("approvals_by_year", "count")), fmt(sum("grants_by_year", "grant_count"))];
  });
  const sexTable = el("table");
  fillTable(sexTable, ["Sex named on the record", "Papers", "Approved products", "Grants"], sexRows);
  section.append(el("h3", "Sex terms on records"), sexTable);
  for (const [dimension, title] of [["paper_affiliation", "Papers by author affiliation country"],
    ["grant_recipient", "Grants by recipient country"], ["grant_funder", "Grants by funder country"]]) {
    const top = data.country_counts.filter((r) => r.condition_id === c.condition_id && r.dimension === dimension)
      .map((r) => [r.country, Number(r.count)]).sort((a, b) => b[1] - a[1]).slice(0, 10);
    if (top.length) section.append(el("h3", `${title} (all years)`), barChart(top, 90));
  }
}

function render() {
  const f = filters();
  const rows = compute(f);
  const sum = (key) => (rows.every((r) => r[key] === null) ? null : rows.reduce((a, r) => a + (r[key] || 0), 0));
  $("totals").replaceChildren(...[["Conditions shown", rows.length],
    ["Condition-paper pairs", sum("papers")], ["Condition-product pairs", sum("approvals")],
    ["Condition-grant pairs", sum("grants")]].map(([label, value]) => {
      const tile = el("div", undefined, { class: "tile" });
      tile.append(el("span", label, { class: "muted" }), el("b", fmt(value)));
      return tile;
    }));
  $("notes").textContent = f.country
    ? "A country filter uses author affiliation and grant recipient countries over all collected years. Approvals are shown only for the United States and European Union or European Economic Area countries."
    : "A record that matches several conditions is counted under each.";
  const measure = $("measure").value;
  const top = rows.filter((r) => r[measure] !== null).sort((a, b) => b[measure] - a[measure]).slice(0, 20)
    .map((r) => [r.condition_name, r[measure]]);
  $("chart").replaceChildren(top.length ? barChart(top, 270) : el("p", "Not collected for this selection.", { class: "muted" }));
  detail(f, rows);
  fillTable($("table"), ["Condition", "Category", "Papers", "Approved products", "Grants",
    "Multi-year commitments (US dollars)", "Snapshot"],
    [...rows].sort((a, b) => (b.papers || 0) - (a.papers || 0)).map((r) => {
      const button = el("button", r.condition_name, { type: "button", class: "link" });
      button.addEventListener("click", () => {
        selected = r.condition_id;
        render();
        $("detail").scrollIntoView({ behavior: "smooth" });
      });
      return [button, BUCKETS[r.sex_bucket], fmt(r.papers), fmt(r.approvals), fmt(r.grants), fmt(r.money),
        repoLink(`data/snapshots/${snapshot}/condition_summary.csv`, snapshot)];
    }));
}

function staticTables() {
  fillTable($("coverage"), ["Measure", "Source", "Count", "Out of", "Percent", "Link"],
    data.coverage.map((r) => [r.metric, r.source, fmt(r.numerator), fmt(r.denominator),
      r.percent === "" ? "n/c" : `${r.percent}%`, link(r.source_url, "source")]));
  fillTable($("sources"), ["Source", "Status", "Records", "Retrieved (UTC)", "Link"],
    data.source_rows.map((r) => [r.source, r.status.replace("_", " "), fmt(r.records),
      r.retrieved_at || "n/c", link(r.source_url, "source")]));
}

(async function main() {
  try {
    const loaded = await Promise.all(TABLES.map(load));
    TABLES.forEach((name, i) => { data[name] = loaded[i]; });
  } catch (error) {
    return;
  }
  $("empty").hidden = true;
  $("app").hidden = false;
  $("snapshot").textContent = `Data snapshot ${snapshot}.`;
  setup();
  staticTables();
  render();
})();
