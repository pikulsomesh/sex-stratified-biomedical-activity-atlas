// Views, filters and addresses. Each view is a function of the filters.
(function () {
  "use strict";
  const A = window.Atlas;
  const C = A.charts;
  const { el } = A;
  const $ = (id) => document.getElementById(id);

  const FILTERS = ["bucket", "group", "condition", "record", "from", "to"];
  const SEXES = ["female_predominant_or_specific", "male_predominant_or_specific", "shared_or_sex_neutral"];
  const CATEGORY_LABEL = Object.fromEntries(SEXES.map((b) => [b, A.CATEGORY[b].label]));
  const USES = {
    mapping: ["bucket", "group", "condition"],
    overview: ["bucket", "group", "condition", "from", "to"],
    conditions: FILTERS,
    condition: ["from", "to"],
    map: ["bucket", "group", "condition"],
    records: ["bucket", "group", "condition", "record", "from", "to"],
    burden: ["condition"],
    coverage: [],
    data: [],
  };
  const REASON = {
    overview: "The overview splits records by the condition's sex category.",
    condition: "This page shows one condition.",
    mapping: "The mapping does not change by year or by the words on a record.",
    map: "Country counts are not split by sex terms or year.",
    burden: "Grant records by country are shown for one condition, all years.",
    coverage: "Coverage describes the whole snapshot.",
    data: "Filters do not apply to this page.",
  };
  const state = { view: "overview", id: "", f: {}, layer: "paper_affiliation", sort: "name", dir: 1, search: "" };

  /* ---------- address ---------- */
  function readHash() {
    const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
    const [view, id] = path.split("/");
    state.view = USES[view] ? view : "overview";
    state.id = id || "";
    const p = new URLSearchParams(query || "");
    state.f = Object.fromEntries(FILTERS.map((k) => [k, p.get(k) || ""]));
    state.f.from = Number(state.f.from) || 0;
    state.f.to = Number(state.f.to) || 0;
  }
  function query() {
    const p = new URLSearchParams();
    for (const k of FILTERS) if (state.f[k]) p.set(k, state.f[k]);
    const s = p.toString();
    return s ? "?" + s : "";
  }
  const hashFor = (view, id) => `#/${view}${id ? "/" + id : ""}${query()}`;

  /* The filters a view can apply; others are left out so they cannot silently change numbers. */
  function active() {
    const uses = USES[state.view];
    return Object.fromEntries(FILTERS.map((k) => [k, uses.includes(k) ? state.f[k] : ""]));
  }

  /* ---------- shared pieces ---------- */
  const chip = (c) => el("span", { class: "cat", title: A.CATEGORY[c.sex_bucket].label, "aria-label": A.CATEGORY[c.sex_bucket].label, text: A.CATEGORY[c.sex_bucket].chip });
  const conditionLink = (c) => el("span", null, chip(c), el("a", { href: hashFor("condition", c.id), text: c.name }));
  const card = (label, value, sub, href) => el(href ? "a" : "div", { class: "card", href },
    el("span", { class: "muted small", text: label }),
    el("b", { class: value === null ? "nc" : null, text: value === null ? "not collected" : typeof value === "number" ? A.fmt(value) : value }),
    el("span", { class: "muted small", text: sub }));
  const pooledNote = () => C.empty("Cancer types are not added together. Choose one cancer type, or compare them in the Conditions table.");
  const head = (title, lede) => [el("h1", { text: title }), el("p", { class: "lede", text: lede })];
  const sourcesFor = (ids) => ids.filter((id) => A.data.state !== "ok" || A.usable(id));

  /* Primary view: records grouped by the sex category of the condition they matched. */
  function categoryPanel(conditions, f) {
    const rows = [], bars = [];
    for (const m of A.MEASURES) {
      let split = null;
      for (const b of SEXES) {
        const v = A.sum(conditions.filter((c) => c.sex_bucket === b), m.id, f);
        if (v !== null) (split = split || Object.fromEntries(SEXES.map((k) => [k, 0])))[b] = v;
      }
      bars.push(C.sexBar(m.label, "by the condition matched", split, m.unit, CATEGORY_LABEL, SEXES));
      if (split) SEXES.forEach((b) => rows.push([m.label, CATEGORY_LABEL[b], split[b], m.unit]));
    }
    return C.panel({
      title: "Records by the sex category of the condition", file: "condition-category",
      note: "Each condition is mapped to female, male or both by a stated rule; its records count under that category.",
      body: el("div", null, C.sexLegend(false, CATEGORY_LABEL, SEXES), bars,
        el("p", { class: "small" }, el("a", { href: hashFor("mapping"), text: "See and correct the mapping" }))),
      table: { headers: ["Records", "Category of condition", "Count", "Unit"], rows },
      sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
      foot: "A category describes the condition, not the people in a study. Sums count condition-record pairs.",
    });
  }

  function sexPanel(conditions, f, level) {
    const rows = [], bars = [];
    for (const m of A.MEASURES) {
      const split = A.sexSplit(conditions, m.id, f);
      bars.push(C.sexBar(m.label, m.note, split, m.unit));
      if (split) A.BUCKETS.forEach((b) => rows.push([m.label, A.RECORD[b], split[b], m.unit]));
    }
    return C.panel({
      title: "Records that mention sex", level, file: "sex-terms",
      note: "A secondary measure, read from each record's own words. It does not say which sex a condition relates to.",
      body: el("div", null, C.sexLegend(), bars),
      table: { headers: ["Records", "Sex terms named", "Count", "Unit"], rows },
      sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
      foot: "A term shows that sex was mentioned, not that results were analyzed by sex.",
    });
  }

  function waffle(conditions) {
    const shown = new Set(conditions.map((c) => c.id));
    const columns = ["female_predominant_or_specific", "male_predominant_or_specific", "shared_or_sex_neutral"].map((bucket) => {
      const list = A.data.conditions.filter((c) => c.sex_bucket === bucket).sort((a, b) => b.is_cancer - a.is_cancer || a.name.localeCompare(b.name));
      const cancers = list.filter((c) => c.is_cancer).length;
      return el("div", null,
        el("h3", null, el("span", { class: "cat", text: A.CATEGORY[bucket].chip }), A.CATEGORY[bucket].label),
        el("p", { class: "muted small", text: `${list.length} conditions, ${cancers} of them cancer types` }),
        el("div", { class: "dot-grid" }, list.map((c) => el("a", {
          class: `dot${c.is_cancer ? " cancer" : ""}${shown.has(c.id) ? "" : " off"}`, href: hashFor("condition", c.id),
          "aria-label": c.name, "data-tip": `${c.name}\nDecided by: ${A.basisOf(c)}`,
        }))));
    });
    return C.panel({
      title: "Which conditions fall in each category", file: "condition-list",
      note: "One square per condition, grouped by the category of the condition (not by what its records say).",
      body: el("div", null, el("ul", { class: "legend" }, el("li", null, el("span", { class: "key cancer" }), "Cancer type"), el("li", null, el("span", { class: "key" }), "Other condition")), el("div", { class: "dots" }, columns)),
      table: { headers: ["Condition", "Category", "Decided by", "Cancer type"], rows: A.data.conditions.map((c) => [c.name, A.CATEGORY[c.sex_bucket].label, A.basisOf(c), c.is_cancer ? "yes" : "no"]) },
      foot: "Categories come from anatomy, a rate ratio or a cited source; see Sex mapping.",
    });
  }

  function statusPill(status) { return el("span", { class: "state " + status, text: status.replace("_", " ") }); }

  /* ---------- overview ---------- */
  function overview(f) {
    const conditions = A.filtered(f);
    const pooled = A.pooledCancer(f);
    const total = (m) => (pooled ? "not pooled" : A.sum(conditions, m, f));
    const collectedSources = Object.keys(A.SOURCES).filter(A.usable).length;
    const countries = A.data.state === "ok" && A.collected("papers")
      ? A.countryTotals("paper_affiliation", new Set(conditions.map((c) => c.id))).totals.size : null;
    const view = [
      ...head("What public records show, by sex category, condition and country",
        "Research papers, drug approvals and research grants for 100 conditions, with 30 cancer types kept separate. Counts, coverage and missing data only."),
      el("p", { class: "muted small", text: A.data.snapshot ? `Data snapshot ${A.data.snapshot}. ${collectedSources} of ${Object.keys(A.SOURCES).length} sources collected.` : `No data snapshot yet. 0 of ${Object.keys(A.SOURCES).length} sources collected.` }),
      el("div", { class: "cards" },
        card("Conditions", conditions.length, `${conditions.filter((c) => c.is_cancer).length} cancer types, listed one by one`, hashFor("conditions")),
        card("Papers", total("papers"), "condition-paper pairs", hashFor("conditions")),
        card("US approvals", total("fda"), "condition-product pairs", hashFor("records")),
        card("EU medicines", total("ema"), "condition-product pairs", hashFor("records")),
        card("Grants", total("grants"), "condition-grant pairs", hashFor("records")),
        card("Author countries", pooled ? "not pooled" : countries, "countries with a paper", hashFor("map"))),
      pooled ? el("figure", { class: "panel" }, el("h2", { text: "Records by the sex category of the condition" }), pooledNote()) : categoryPanel(conditions, f),
      waffle(conditions),
      pooled ? null : A.mapPanel({ conditions, state, compact: true }),
      pooled ? null : sexPanel(conditions, f),
    ];
    return view;
  }

  /* ---------- conditions table ---------- */
  const COLUMNS = [
    { id: "name", label: "Condition" },
    { id: "papers", label: "Papers" }, { id: "fda", label: "US approvals" }, { id: "ema", label: "EU medicines" }, { id: "grants", label: "Grants" },
    { id: "nih", label: "NIH awards, latest fiscal year (USD)" }, { id: "commitment", label: "Multi-year commitments (USD)" },
  ];
  function conditionsView(f) {
    const narrowed = A.isNarrowed(f);
    const columns = COLUMNS.map((c) => (c.id === "grants" && narrowed ? { ...c, label: "Grant-years" } : c));
    const all = A.filtered(f).map((c) => {
      const row = { c, name: c.name };
      for (const col of columns.slice(1)) row[col.id] = A.value(c, col.id, f);
      return row;
    });
    const peaks = Object.fromEntries(columns.slice(1).map((col) => [col.id, Math.max(...all.map((r) => r[col.id] || 0), 1)]));
    const body = el("div", { class: "table-wrap" });
    const count = el("p", { class: "muted small", "aria-live": "polite" });
    function draw() {
      const q = state.search.trim().toLowerCase();
      const rows = all.filter((r) => !q || [r.name, ...(r.c.synonyms || [])].some((s) => s.toLowerCase().includes(q)));
      rows.sort((a, b) => {
        if (state.sort === "name") return state.dir * a.name.localeCompare(b.name);
        const x = a[state.sort], y = b[state.sort];
        if (x === null || y === null) return (x === null) - (y === null) || a.name.localeCompare(b.name);
        return state.dir * (x - y) || a.name.localeCompare(b.name);
      });
      const headRow = el("tr", null, columns.map((col) => el("th", { scope: "col", "aria-sort": state.sort === col.id ? (state.dir > 0 ? "ascending" : "descending") : null },
        el("button", { type: "button", text: col.label + (state.sort === col.id ? (state.dir > 0 ? " ▲" : " ▼") : ""), onclick: () => {
          state.dir = state.sort === col.id ? -state.dir : col.id === "name" ? 1 : -1;
          state.sort = col.id; draw();
        } }))));
      const bodyRows = rows.map((r) => el("tr", null,
        el("td", { class: "l" }, conditionLink(r.c)),
        columns.slice(1).map((col) => (r[col.id] === null
          ? el("td", { class: "nc", "data-label": col.label }, el("span", { text: "not collected" }))
          : el("td", { class: "meter", "data-label": col.label }, el("span", { text: A.fmt(r[col.id]) }), el("i", { style: `width:${(100 * r[col.id] / peaks[col.id]).toFixed(1)}%` }))))));
      body.replaceChildren(el("table", { class: "stackable" }, el("thead", null, headRow), el("tbody", null, bodyRows)));
      count.textContent = `${rows.length} of ${A.data.conditions.length} conditions.`;
    }
    draw();
    const search = el("input", { type: "search", placeholder: "Search a condition or synonym", "aria-label": "Search a condition or synonym", value: state.search,
      oninput: (e) => { state.search = e.target.value; draw(); } });
    const groups = el("div", { class: "seg", role: "group", "aria-label": "Group" },
      [["", "All 100"], ["cancer", "30 cancer types"], ["other", "70 others"]].map(([value, label]) =>
        el("button", { type: "button", text: label, "aria-pressed": String(state.f.group === value), onclick: () => { state.f.group = value; state.f.condition = ""; go(); } })));
    const sort = el("select", { "aria-label": "Sort by", onchange: (e) => { state.sort = e.target.value; state.dir = state.sort === "name" ? 1 : -1; draw(); } },
      columns.map((c) => el("option", { value: c.id, text: "Sort by " + c.label, selected: state.sort === c.id ? "" : null })));
    return [
      ...head("Conditions", "One row per condition. Each bar is scaled within its own column, so compare down a column, not across."),
      C.panel({
        title: "Records by condition", file: "conditions",
        note: f.record ? `Showing records that name: ${A.RECORD[f.record].toLowerCase()}. Award amounts are not split by sex terms.` : "NIH yearly awards and multi-year commitments are different measures and are never added.",
        body: el("div", null, el("div", { class: "map-bar" }, groups, search, sort), count, body),
        table: { headers: columns.map((c) => c.label).concat(["Category"]), rows: all.map((r) => [r.name, ...columns.slice(1).map((c) => (r[c.id] === null ? "not collected" : r[c.id])), A.CATEGORY[r.c.sex_bucket].label]) },
        sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
        foot: "F, M and S mark the category of the condition.",
      }),
    ];
  }

  /* ---------- sex mapping ---------- */
  /* Female over male rate, only for rows the rule decided from rates. */
  function ratioText(c) {
    const found = A.data.ratios && A.data.ratios.ratios;
    const v = found && c.sex_rule_basis !== "anatomical" ? found[c.id] : null;
    return v === null || v === undefined ? null : v.toFixed(2);
  }

  function mappingView(f) {
    const conditions = [...A.filtered(f)].sort((a, b) => a.name.localeCompare(b.name));
    const cells = (c) => [A.CATEGORY[c.sex_bucket].label, A.basisOf(c), ratioText(c) || (c.sex_rule_basis === "burden_rate" ? "not available" : "not used")];
    const headers = ["Condition", "Category", "Decided by", "Female to male rate ratio", "Evidence"];
    const edit = `${A.REPO}/edit/main/config/sex_mapping.csv`;
    return [
      ...head("Sex mapping", "Which sex each condition is mapped to, and why. This is the main sex measure of the atlas."),
      C.panel({
        title: "The rule", sources: [],
        body: el("ul", null, [
          "Conditions tied to female or male anatomy or pregnancy are labelled by anatomy.",
          "Other conditions that the World Health Organization (WHO) estimates: female if the female rate of disability-adjusted life years (DALY) is at least 1.5 times the male rate, male if the reverse, shared otherwise.",
          "Rates use each sex's own population and the same age mix for both. The oldest age band is 70 and over, so age differences inside it remain.",
          "The rest follow a cited public source. Rows without a figure in the source are marked.",
        ].map((t) => el("li", { text: t }))),
      }),
      C.panel({
        title: `Mapping of ${conditions.length} conditions`, file: "sex-mapping", sources: [],
        note: "A ratio above 1 means a higher rate in females; below 1, in males. The cut points are 1.50 and 0.67.",
        body: el("div", null,
          el("p", { class: "small" }, "To change a row, ", A.link(edit, "edit the mapping file"), ": put female, male or both in your_category and a reason in your_reason."),
          el("div", { class: "table-wrap tall" }, C.table(headers, conditions.map((c) => [conditionLink(c), ...cells(c),
            c.sex_url ? A.link(c.sex_url, c.sex_reason || "source") : el("span", { text: c.sex_reason || "" })]), "stackable words"))),
        table: { headers, rows: conditions.map((c) => [c.name, ...cells(c), c.sex_reason || ""]) },
        foot: "Ratios are computed by the atlas from WHO Global Health Estimates; WHO figures keep WHO's terms. WHO has not endorsed this project.",
      }),
    ];
  }

  /* ---------- yearly helpers ---------- */
  function yearly(table, ids, keep, field) {
    const by = new Map();
    for (const id of ids) {
      for (const r of A.rowsFor(table, id)) {
        const y = Number(r.year);
        if (y > 1900 && keep(r)) by.set(y, (by.get(y) || 0) + Number(r[field]));
      }
    }
    if (!by.size) return [];
    const years = [...by.keys()].sort((a, b) => a - b);
    const out = [];
    for (let y = years[0]; y <= years[years.length - 1]; y++) out.push([y, by.get(y) || 0]);
    return out;
  }

  function approvalsPanels(ids, f) {
    const sides = [["US", "US approvals", "fda"], ["EU_EEA", "EU medicines (EU and EEA)", "ema"]].map(([jurisdiction, title, source]) => {
      const collected = A.data.state === "ok" && A.usable(source);
      const pairs = collected ? yearly("approvals_by_year", ids, (r) => r.jurisdiction === jurisdiction && A.inWindow(r.year, f) && (!f.record || r.record_sex_bucket === f.record), "count") : [];
      return C.panel({
        title, note: "By approval year · condition-product pairs", file: "approvals-" + source, sources: [source],
        body: collected ? C.columns(pairs, { label: title }) : C.empty(),
        table: { headers: ["Year", "Count"], rows: pairs },
        foot: "Currently listed products; withdrawn ones may be absent.",
      });
    });
    return el("div", { class: "grid2" }, sides);
  }

  function fundersPanel(ids, f) {
    const rows = [], values = {};
    for (const type of A.FUNDERS) {
      values[type] = yearly("grants_by_year", ids, (r) => r.funder_type === type && A.inWindow(r.year, f) && (!f.record || r.record_sex_bucket === f.record), "grant_count");
      values[type].forEach(([y, v]) => rows.push([type, y, v]));
    }
    const max = Math.max(1, ...rows.map((r) => r[2]));
    const collected = A.data.state === "ok" && A.collected("grants");
    const present = new Set(A.data.grants_by_year.map((r) => r.funder_type));
    const panels = A.FUNDERS.map((type) => el("div", null,
      el("h3", { text: type[0].toUpperCase() + type.slice(1) }),
      !collected ? C.empty() : !present.has(type)
        ? C.empty(type === "private" ? "Not collected: no open source of private company grants is included." : "No source for this funder type in this snapshot.")
        : C.columns(values[type], { label: type + " grant-years", max, width: 320 })));
    return C.panel({
      title: "Grants by funder type", file: "grants-by-funder-type",
      note: "Grant-years: a multi-year grant counts in each year it is recorded. The three charts share one scale.",
      body: el("div", { class: "dots" }, panels),
      table: { headers: ["Funder type", "Year", "Grant-years"], rows },
      sources: sourcesFor(A.GRANT_SOURCES),
    });
  }

  function sourceTable(ids) {
    const rows = ids.map((id) => {
      const s = A.source(id) || {};
      return [A.link(A.SOURCES[id].terms, A.SOURCES[id].name), A.SOURCES[id].use, statusPill(A.sourceStatus(id)),
        s.records === "" || s.records === undefined ? "not collected" : A.fmt(s.records), (s.retrieved_at || "").slice(0, 10) || "not collected", A.SOURCES[id].licence];
    });
    return el("div", { class: "table-wrap" }, C.table(["Source", "Used for", "Status", "Rows", "Retrieved", "Terms"], rows, "stackable words"));
  }

  function recordsView(f) {
    const conditions = A.filtered(f);
    const ids = conditions.map((c) => c.id);
    const view = [...head("Approvals and grants", "When listed products were approved, and which types of funder appear in the grant records.")];
    if (A.pooledCancer(f)) view.push(pooledNote());
    else {
      view.push(el("p", { class: "muted small", text: `${conditions.length === 1 ? conditions[0].name : conditions.length + " conditions"}. A record that matches several conditions counts under each.` }),
        approvalsPanels(ids, f), fundersPanel(ids, f));
    }
    view.push(C.panel({ title: "Grant and approval sources", body: sourceTable(["fda", "ema", ...A.GRANT_SOURCES]), sources: [] }));
    return view;
  }

  /* ---------- one condition ---------- */
  function conditionView(f) {
    const c = A.data.byId.get(state.id);
    if (!c) return [...head("Condition not found", "Choose one from the Conditions table."), el("a", { href: "#/conditions", text: "All conditions" })];
    const s = (A.data.summaryById && A.data.summaryById.get(c.id)) || {};
    const ids = [c.id];
    const narrowed = A.isNarrowed(f);
    const code = (label, value) => (value ? el("span", { text: `${label} ${value}` }) : el("span", { text: `${label}: none recorded` }));
    const sources = el("p", { class: "small" }, "Record sources: ");
    let any = false;
    for (const [field, label] of [["source_url_papers", "papers query"], ["source_url_fda", "US label query"], ["source_url_ema", "EU medicines file"]]) {
      if (s[field]) { sources.append(any ? " · " : "", A.link(s[field], label)); any = true; }
    }
    if (any) sources.append(" · ", A.link(`${A.REPO}/tree/main/data/snapshots/${A.data.snapshot}/manifests`, "all source manifests"));
    else sources.append("not collected yet.");

    const years = A.data.state === "ok" ? A.paperYears(c.id).filter((y) => A.inWindow(y.year, f)) : [];
    const paperBody = years.length
      ? el("div", { class: "dots" }, A.BUCKETS.map((b) => el("div", null, el("h3", { text: A.RECORD[b] }), C.lines(years, b, A.RECORD[b]))))
      : C.empty(A.value(c, "papers", f) === null ? "Not collected yet." : "No papers with a year in this window.");

    const topics = A.data.topics.filter((t) => t.condition_id === c.id).sort((a, b) => b.count - a.count).slice(0, 10);
    return [
      el("p", { class: "small" }, el("a", { href: hashFor("conditions"), text: "All conditions" })),
      el("h1", { text: c.name }),
      el("p", { class: "lede" }, chip(c), `${A.CATEGORY[c.sex_bucket].label}. Decided by: ${A.basisOf(c)}. ${c.sex_reason || ""}`),
      el("p", { class: "small" }, ratioText(c) === null ? null : `Female to male DALY rate ratio: ${ratioText(c)} (age-standardised, World Health Organization). `,
        c.sex_url ? A.link(c.sex_url, "Source") : null, " ", el("a", { href: hashFor("mapping"), text: "Full mapping" })),
      el("p", { class: "ids" }, code("Mondo", c.mondo_id), code("MeSH", c.mesh_id), code("ICD-10", c.icd10), code("ICD-11", c.icd11)),
      c.synonyms && c.synonyms.length ? el("p", { class: "muted small", text: "Also searched as: " + c.synonyms.join(", ") }) : null,
      sources,
      el("p", { class: "small" }, el("a", { href: `#/burden?condition=${c.id}`, text: "Government grant records by country" })),
      el("div", { class: "cards" },
        card("Papers", A.value(c, "papers", f), "matched in title or abstract"),
        card("US approvals", A.value(c, "fda", f), "applications"),
        card("EU medicines", A.value(c, "ema", f), "authorised"),
        card(narrowed ? "Grant-years" : "Grants", A.value(c, "grants", f), "from the sources collected")),
      sexPanel([c], f),
      C.panel({
        title: "Papers by publication year", file: `papers-${c.id}`, sources: ["openalex"],
        note: "One chart per group, each with its own scale.", body: paperBody,
        table: { headers: ["Year", "All", ...A.BUCKETS.map((b) => A.RECORD[b])], rows: years.map((y) => [y.year, y.all, ...A.BUCKETS.map((b) => y[b])]) },
      }),
      approvalsPanels(ids, { ...f, record: "" }),
      fundersPanel(ids, { ...f, record: "" }),
      A.mapPanel({ conditions: [c], state }),
      C.panel({
        title: "Most frequent research topics", file: `topics-${c.id}`, sources: ["openalex"], note: "Topic labels assigned by OpenAlex.",
        body: topics.length ? el("div", { class: "table-wrap" }, C.ranked(topics.map((t) => ({ label: t.topic_name, value: Number(t.count) })))) : C.empty(),
        table: { headers: ["Topic", "Papers"], rows: topics.map((t) => [t.topic_name, Number(t.count)]) },
      }),
    ];
  }

  /* ---------- map ---------- */
  function mapView(f) {
    const view = [...head("World map", "Where paper authors, grant recipients and funders are recorded. Approvals cover only the United States and the European Union, so they are not mapped.")];
    if (A.pooledCancer(f)) { view.push(pooledNote()); return view; }
    const conditions = A.filtered(f);
    const holder = el("div");
    const top = el("div");
    const draw = () => {
      const data = A.countryTotals(state.layer, new Set(conditions.map((c) => c.id)));
      const items = [...data.totals].sort((a, b) => b[1] - a[1]).slice(0, 15).map(([code, value]) => ({ label: A.countryName(code), value }));
      const info = A.MAP_LAYERS[state.layer];
      top.replaceChildren(C.panel({
        title: `Top 15 countries: ${info.label.toLowerCase()}`, note: info.unit, file: "top-countries", sources: info.sources,
        body: items.length ? el("div", { class: "table-wrap" }, C.ranked(items)) : C.empty(data.collected ? "No records for this selection." : "Not collected yet."),
        table: { headers: ["Country", "Count"], rows: items.map((i) => [i.label, i.value]) },
      }));
    };
    holder.append(A.mapPanel({ conditions, state }));
    holder.addEventListener("click", (e) => { if (e.target.closest(".seg button")) draw(); });
    draw();
    view.push(holder, top);
    return view;
  }

  /* ---------- coverage ---------- */
  function coverageView() {
    const percent = A.data.coverage.map((r) => [r.dimension, r.source, r.metric, r.numerator === "" ? "not collected" : A.fmt(r.numerator),
      r.denominator === "" ? "not collected" : A.fmt(r.denominator),
      el("div", null, el("span", { text: r.percent === "" ? "not collected" : r.percent + "%" }), r.percent === "" ? null : el("div", { class: "meterline" }, el("i", { style: `width:${Number(r.percent)}%` }))),
      A.link(r.source_url, "source")]);
    const measures = [["papers", "Papers"], ["fda", "US"], ["ema", "EU"], ["grants", "Grants"]];
    const availability = A.data.conditions.map((c) => [c, ...measures.map(([m]) => A.value(c, m, {}))]);
    const word = (v) => (v === null ? "not collected" : v > 0 ? "has records" : "zero records");
    const mark = (v) => el("span", { class: "avail " + (v === null ? "nc" : v > 0 ? "has" : ""), role: "img", "aria-label": word(v), "data-tip": word(v) });
    return [
      ...head("Coverage and missing data", "What was collected, what was not, and how complete the collected records are. Not collected is different from zero."),
      C.panel({ title: "Sources", note: "Collected, partial, failed or not collected.", body: sourceTable(Object.keys(A.SOURCES)), sources: [] }),
      C.panel({
        title: "Completeness of collected records", file: "coverage",
        body: percent.length ? el("div", { class: "table-wrap" }, C.table(["Dimension", "Source", "Measure", "Count", "Out of", "Percent", "Link"], percent, "stackable words")) : C.empty(),
        table: { headers: ["Dimension", "Source", "Measure", "Count", "Out of", "Percent"], rows: A.data.coverage.map((r) => [r.dimension, r.source, r.metric, r.numerator, r.denominator, r.percent]) },
        sources: [],
      }),
      C.panel({
        title: "Which conditions have records", file: "availability", sources: [],
        note: "Filled: records found. Outline: zero in the sources collected. Hatched: not collected.",
        body: el("div", { class: "table-wrap tall" }, C.table(["Condition", ...measures.map((m) => m[1])], availability.map(([c, ...v]) => [conditionLink(c), ...v.map(mark)]))),
        table: { headers: ["Condition", ...measures.map((m) => m[1])], rows: availability.map(([c, ...v]) => [c.name, ...v.map(word)]) },
      }),
      C.panel({
        title: "Gaps that come from the sources themselves", sources: [],
        body: el("ul", null,
          ["No open source of grants from private companies is collected.",
            "Approvals cover the United States and the European Union or European Economic Area only.",
            "UK Research and Innovation records carry no recipient country.",
            "Grant funders read so far are listed under Sources; most countries' government funders are not read.",
            "Sex terms for grants are read from the title, and the abstract where the source publishes one.",
            "The total number of grants in each source is not known, so the share that matches a listed condition is not measured."].map((t) => el("li", { text: t }))),
      }),
    ];
  }

  /* ---------- data and methods ---------- */
  function dataView() {
    const files = A.data.state === "ok"
      ? el("ul", null, ["condition_summary", "papers_by_year", "approvals_by_year", "grants_by_year", "country_counts", "topics", "coverage", "source_rows"].map((t) =>
          el("li", null, A.link(`${A.REPO}/blob/main/data/snapshots/${A.data.snapshot}/${t}.csv`, `${t}.csv`))))
      : C.empty("Data files appear here with the first snapshot.");
    const list = (items) => el("ul", null, items.map((t) => el("li", { text: t })));
    const text = (title, body) => C.panel({ title, body, sources: [] });
    return [
      ...head("Data and methods", "Files, definitions, counting rules and terms of reuse."),
      text("Downloads", el("div", null, files, el("p", null, A.link(A.REPO, "Code, configuration and manuscript draft")))),
      text("Two different ideas of sex", el("div", null,
        el("p", { text: "Sex category of the condition (the main measure): female, male or both, fixed for each condition by anatomy, a female to male rate ratio or a cited source. See Sex mapping." }),
        el("p", { text: "Records that mention sex (secondary): words found in a paper's title or abstract, an approval's indication text or a grant's title and abstract. Female terms: female, women, girls and their singulars. Male terms: male, men, boys and their singulars. A term shows mention, not analysis by sex, and it does not say which sex a condition relates to. These groups do not separately represent intersex or transgender people." }))),
      text("Counting rules", list([
        "A record can match several conditions and counts under each, so sums are condition-record pairs.",
        "Cancer types are listed one by one and are not added together.",
        "Maternal conditions overlap pre-eclampsia and postpartum haemorrhage; do not add them.",
        "Yearly grant figures are grant-years. NIH yearly awards and multi-year commitments are never added.",
        "Country counts overlap and are not adjusted for population.",
        "The latest year may be incomplete.",
      ])),
      text("Terms of reuse", el("div", { class: "table-wrap" }, C.table(["Source", "Used for", "Terms", "Page"],
        Object.values(A.SOURCES).map((s) => [s.name, s.use, s.licence, A.link(s.terms, "terms")]), "stackable words"))),
      text("Not an assessment", el("p", { text: "This site reports what public records contain and where they are missing. It does not explain why counts differ, and it is not medical, legal or policy advice." })),
    ];
  }

  const burden = (f) => A.burdenView(f, (id) => { state.f.condition = id; go(); });
  const VIEWS = { overview, mapping: mappingView, burden, conditions: conditionsView, condition: conditionView, map: mapView, records: recordsView, coverage: coverageView, data: dataView };

  /* ---------- filters ---------- */
  function setupFilters() {
    const options = (select, entries, first) => select.replaceChildren(el("option", { value: "", text: first }), ...entries.map(([value, text]) => el("option", { value, text })));
    options($("f-bucket"), A.BUCKETS.filter((b) => A.data.conditions.some((c) => c.sex_bucket === b)).map((b) => [b, A.CATEGORY[b].label]), "All categories");
    options($("f-condition"), A.data.conditions.map((c) => [c.id, c.name]).sort((a, b) => a[1].localeCompare(b[1])), "All listed");
    options($("f-record"), Object.entries(A.RECORD), "Any");
    const years = A.years();
    for (const k of ["from", "to"]) {
      $("f-" + k).replaceChildren(...(years.length ? years.map((y) => el("option", { value: y, text: y })) : [el("option", { value: "", text: "no data" })]));
    }
    $("filter-form").addEventListener("change", (e) => {
      const k = e.target.name;
      if (!k) return;
      let v = e.target.value;
      if (k === "from" || k === "to") {
        v = Number(v) || 0;
        if ((k === "from" && v === years[0]) || (k === "to" && v === years[years.length - 1])) v = 0;
      }
      state.f[k] = v;
      if (k === "bucket" || k === "group") state.f.condition = "";
      if (k === "condition" && v) { state.f.bucket = ""; state.f.group = ""; }
      if (k === "from" && state.f.to && v > state.f.to) state.f.to = v;
      if (k === "to" && state.f.from && v && v < state.f.from) state.f.from = v;
      go();
    });
    const close = () => { $("filters").classList.remove("open"); $("filters-toggle").setAttribute("aria-expanded", "false"); };
    $("filters-toggle").addEventListener("click", () => {
      $("filters").classList.add("open"); $("filters-toggle").setAttribute("aria-expanded", "true"); $("f-bucket").focus();
    });
    $("f-done").addEventListener("click", () => { close(); $("filters-toggle").focus(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
    $("f-reset").addEventListener("click", () => { state.f = Object.fromEntries(FILTERS.map((k) => [k, ""])); state.search = ""; go(); });
  }

  function syncFilters() {
    const uses = USES[state.view];
    const years = A.years();
    let disabled = false;
    for (const k of FILTERS) {
      const select = $("f-" + k);
      const off = !uses.includes(k) || (["record", "from", "to"].includes(k) && A.data.state !== "ok");
      select.disabled = off;
      disabled = disabled || !uses.includes(k);
      select.value = k === "from" ? state.f.from || years[0] || "" : k === "to" ? state.f.to || years[years.length - 1] || "" : state.f[k];
    }
    const reason = disabled ? REASON[state.view] || "" : A.data.state !== "ok" ? "Sex terms and years can be filtered once data is collected." : "";
    $("f-reason").textContent = reason;
    $("f-reason").hidden = !reason;

    const f = active();
    const label = { bucket: (v) => A.CATEGORY[v].label, group: (v) => (v === "cancer" ? "30 cancer types" : "70 other conditions"),
      condition: (v) => (A.data.byId.get(v) || {}).name || v, record: (v) => A.RECORD[v], from: (v) => "From " + v, to: (v) => "To " + v };
    const chips = FILTERS.filter((k) => f[k]).map((k) => el("button", { type: "button", text: label[k](f[k]) + " ✕", "aria-label": "Remove filter: " + label[k](f[k]),
      onclick: () => { state.f[k] = ""; go(); } }));
    $("chips").replaceChildren(...chips);
    $("chips").hidden = !chips.length;
    $("filters-toggle").textContent = chips.length ? `Filters (${chips.length})` : "Filters";
  }

  let lastRoute = "";
  function render() {
    readHash();
    syncFilters();
    for (const a of document.querySelectorAll("header.top nav a")) {
      const view = a.getAttribute("href").slice(2).split("?")[0];
      if (view === (state.view === "condition" ? "conditions" : state.view)) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    $("view").replaceChildren(...VIEWS[state.view](active()).filter(Boolean));
    const route = state.view + "/" + state.id;
    if (lastRoute && route !== lastRoute) window.scrollTo(0, 0);
    lastRoute = route;
    document.title = (state.view === "condition" && A.data.byId.get(state.id) ? A.data.byId.get(state.id).name + " · " : "") + "Sex-Stratified Biomedical Activity Atlas";
  }
  function go() {
    const next = hashFor(state.view, state.id);
    if (location.hash === next) render(); else location.hash = next;
  }

  (async function main() {
    const banner = $("banner");
    try {
      await A.load();
    } catch (error) {
      banner.textContent = "The page could not load its files. Check the connection and reload.";
      banner.hidden = false;
      return;
    }
    if (A.data.state !== "ok") {
      banner.replaceChildren(el("strong", { text: "No data snapshot has been published yet. " }), "The condition list, definitions and sources are real. Counts, charts and maps fill in after the first monthly run.");
      banner.hidden = false;
    }
    /* Navigation keeps the chosen filters. */
    for (const a of document.querySelectorAll("header.top nav a, header.top .brand")) {
      a.addEventListener("click", (e) => { e.preventDefault(); location.hash = `#/${a.getAttribute("href").slice(2).split("?")[0]}${query()}`; });
    }
    setupFilters();
    window.addEventListener("hashchange", render);
    render();
  })();
})();
