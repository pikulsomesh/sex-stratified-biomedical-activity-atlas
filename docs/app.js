// Views, filters and addresses. Each view is a function of the filters.
(function () {
  "use strict";
  const A = window.Atlas;
  const C = A.charts;
  const { el } = A;
  const $ = (id) => document.getElementById(id);

  const FILTERS = ["sex", "group", "condition", "record", "from", "to"];
  const USES = {
    overview: ["sex", "group", "condition", "from", "to"],
    mapping: ["sex", "group", "condition"],
    conditions: FILTERS,
    condition: ["from", "to"],
    map: ["sex", "group", "condition"],
    records: ["sex", "group", "condition", "record", "from", "to"],
    burden: ["condition"],
    compare: [],
    coverage: [],
    data: [],
  };
  const REASON = {
    overview: "The overview already splits records by the sex words they mention.",
    mapping: "The mapping describes conditions, not records or years.",
    condition: "This page shows one condition.",
    map: "Country counts are not split by sex words or year.",
    burden: "Grant records by country are shown for one condition, all years.",
    coverage: "Coverage describes the whole snapshot.",
    compare: "These comparisons cover the whole snapshot, with fixed time windows.",
    data: "Filters do not apply to this page.",
  };
  const state = { view: "overview", id: "", f: {}, layer: "paper_affiliation", sort: "name", dir: 1, search: "", shown: "papers" };

  /* ---------- address ---------- */
  function readHash() {
    const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
    const [name, id] = path.split("/");
    const view = name === "claims" ? "compare" : name; // old address
    state.view = USES[view] ? view : "overview";
    state.id = id || "";
    const p = new URLSearchParams(query || "");
    state.f = Object.fromEntries(FILTERS.map((k) => [k, p.get(k) || ""]));
    state.f.from = Number(state.f.from) || 0;
    state.f.to = Number(state.f.to) || 0;
    if (!A.GROUPS[state.f.sex]) state.f.sex = "";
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
  const groupChip = (id) => el("span", { class: "cat g-" + id, title: A.GROUPS[id].label, role: "img", "aria-label": A.GROUPS[id].label, text: A.GROUPS[id].chip });
  const chip = (c) => groupChip(A.groupOf(c));
  const conditionLink = (c) => el("span", null, chip(c), el("a", { href: hashFor("condition", c.id), text: c.name }));
  const card = (label, value, sub, href) => el(href ? "a" : "div", { class: "card", href },
    el("span", { class: "muted small", text: label }),
    el("b", { class: value === null ? "nc" : null, text: value === null ? "not collected" : typeof value === "number" ? A.fmt(value) : value }),
    el("span", { class: "muted small", text: sub }));
  const pooledNote = () => C.empty("Cancer types are not added together. Choose one cancer type, or compare them in the Conditions table.");
  const groupKey = () => el("ul", { class: "legend" }, Object.entries(A.GROUPS).map(([id, g]) => el("li", null, groupChip(id), g.label)));
  const yearTables = (f, base) => (A.isNarrowed(f) ? ["papers_by_year", "approvals_by_year", "grants_by_year"] : [base || "condition_summary"]);
  const head = (title, lede) => [el("h1", { text: title }), el("p", { class: "lede", text: lede })];
  const sourcesFor = (ids) => ids.filter((id) => A.data.state !== "ok" || A.usable(id));

  /* The main view: records per condition in each of the five groups. */
  function groupPanel(selected, f, pooled) {
    const conditions = A.noParts(selected);
    const rows = [];
    const charts = A.MEASURES.map((m) => {
      const found = Object.keys(A.GROUPS).map((id) => {
        const list = conditions.filter((c) => A.groupOf(c) === id);
        return { id, list, ...A.median(list, m.id, f), total: pooled ? null : A.sum(list, m.id, f) };
      }).filter((g) => g.list.length);
      const peak = Math.max(1, ...found.map((g) => g.median || 0));
      found.forEach((g) => rows.push([m.label, A.GROUPS[g.id].label, g.list.length, g.n, g.median === null ? "not collected" : g.median,
        pooled ? "cancer types not added" : g.total === null ? "not collected" : g.total]));
      return el("div", { class: "groupchart" },
        el("h3", { text: m.label }),
        el("ul", null, found.map((g) => el("li", null,
          el("a", { class: "g-name", href: `#/conditions?sex=${g.id}` }, A.GROUPS[g.id].short, el("small", { text: ` ${g.list.length}` })),
          el("span", { class: "g-track", "aria-hidden": "true" }, g.median ? el("i", { class: "g-" + g.id, style: `width:${(100 * g.median / peak).toFixed(1)}%` }) : null),
          el("b", { class: g.median === null ? "nc" : null, text: g.median === null ? "not collected" : A.fmt(g.median >= 100 ? Math.round(g.median) : g.median) })))));
    });
    return C.panel({
      title: "Records per condition, by group",
      note: "Median: half of the conditions in a group have more records and half have fewer. The number after each group is how many conditions it holds. Totals are in the table.",
      file: "condition-groups",
      body: el("div", null, el("div", { class: "groupcharts" }, charts),
        el("p", { class: "small" }, el("a", { href: hashFor("mapping"), text: "See and correct the mapping" }))),
      table: { headers: ["Records", "Group", "Conditions", "With a value", "Median per condition", "Total (condition-record pairs)"], rows },
      tables: yearTables(f),
      sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
      foot: "Groups describe the condition, not who is in a study, trial or grant. Each chart has its own scale. Pre-eclampsia and postpartum haemorrhage are not added again, because maternal conditions contains them.",
    });
  }

  /* The secondary measure: sex words on the record itself. */
  function sexPanel(selected, f, level) {
    const conditions = A.noParts(selected);
    const open = conditions.filter((c) => !A.isAnatomical(c));
    const list = open.length ? open : conditions;
    const left = conditions.length - list.length;
    const rows = [], bars = [], notes = [];
    for (const m of A.MEASURES) {
      const split = A.sexSplit(list, m.id, f);
      bars.push(C.sexBar(m.label, m.note, split, m.unit));
      if (!split) continue;
      A.BUCKETS.forEach((b) => rows.push([m.label, A.RECORD[b], split[b], m.unit]));
      const sum = A.BUCKETS.reduce((a, b) => a + split[b], 0);
      const count = A.sum(list, m.id, f);
      if (m.id === "grants" && !A.isNarrowed(f) && count !== null && sum < count) {
        notes.push(`${A.fmt(count - sum)} condition-grant pairs are left out of the grant bar, because their text was not read.`);
      }
      if (m.id === "grants" && !A.isNarrowed(f) && count !== null && sum > count) {
        notes.push(`${A.fmt(sum - count)} condition-grant pairs sit in two groups, because yearly records of one grant mention different sex words, so the grant bar adds to ${A.fmt(sum)} and not ${A.fmt(count)}.`);
      }
    }
    const scope = !open.length
      ? " Conditions tied to sex-specific anatomy or pregnancy: sex words add little here."
      : left ? ` The ${left} conditions tied to sex-specific anatomy or pregnancy are left out, because sex words add little there.` : "";
    return C.panel({
      title: "Records that mention sex", level, file: "records-that-mention-sex",
      note: "A secondary measure: each record is classed from its own words." + scope,
      body: el("div", null, C.sexLegend(), bars, notes.map((t) => el("p", { class: "muted small", text: t }))),
      table: { headers: ["Records", "Sex words mentioned", "Count", "Unit"], rows },
      tables: yearTables(f),
      sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
      foot: "A word shows that sex was mentioned, not that results were analyzed by sex.",
    });
  }

  function waffle(conditions) {
    const shown = new Set(conditions.map((c) => c.id));
    const columns = Object.entries(A.GROUPS).map(([id, g]) => {
      const list = A.data.conditions.filter((c) => A.groupOf(c) === id).sort((a, b) => b.is_cancer - a.is_cancer || a.name.localeCompare(b.name));
      const cancers = list.filter((c) => c.is_cancer).length;
      return el("div", null,
        el("h3", null, groupChip(id), g.short),
        el("p", { class: "muted small", text: `${list.length} conditions, ${cancers} of them cancer types` }),
        el("div", { class: "dot-grid" }, list.map((c) => el("a", {
          class: `dot g-${id}${c.is_cancer ? " cancer" : ""}${shown.has(c.id) ? "" : " off"}`, href: hashFor("condition", c.id),
          "aria-label": `${c.name}, ${g.label}`, "data-tip": `${c.name}\n${g.label}`,
        }))));
    });
    return C.panel({
      title: "The condition list", file: "condition-list",
      note: "One square per condition. Filled squares are cancer types; outlined squares are other conditions.",
      body: el("div", null, el("div", { class: "dots five" }, columns),
        el("p", { class: "small" }, el("a", { href: hashFor("mapping"), text: "See the rule and the source for each condition" }))),
      table: { headers: ["Condition", "Group", "Cancer type"], rows: A.data.conditions.map((c) => [c.name, A.GROUPS[A.groupOf(c)].label, c.is_cancer ? "yes" : "no"]) },
      foot: "Groups come from anatomy, a rate ratio or a cited source; see Sex mapping.",
    });
  }

  /* The stricter grant count beside the current one, for the whole snapshot only. */
  function strictNote(ids, f, narrowed) {
    if (narrowed || f.record || !ids.length) return "";
    let total = 0;
    for (const id of ids) {
      const v = ((A.data.summaryById && A.data.summaryById.get(id)) || {}).grants_count_strict;
      if (v === "" || v === undefined) return "";
      total += Number(v);
    }
    return ` · ${A.fmt(total)} by the stricter rule (title, or two or more sentences)`;
  }

  /* Grants left out of every total, noted where they would have counted. */
  function apartNote(s) {
    if (!s.grants_count_apart) return "";
    return `. Not counted: ${Number(s.grants_count_apart).toLocaleString("en-US")} grants from other 360Giving publishers, mostly relief and service funding`;
  }

  function statusPill(status) { return el("span", { class: "state " + status, text: status.replace("_", " ") }); }

  /* ---------- overview ---------- */
  function overview(f) {
    const conditions = A.filtered(f);
    const pooled = A.pooledCancer(f);
    const total = (m) => (pooled ? "not pooled" : A.sum(conditions, m, f));
    const counted = Object.keys(A.SOURCES).filter((id) => !A.SOURCES[id].countryOnly);
    const collectedSources = counted.filter(A.usable).length;
    const countries = A.data.state === "ok" && A.collected("papers")
      ? A.countryTotals("paper_affiliation", new Set(conditions.map((c) => c.id))).totals.size : null;
    const view = [
      ...head("What public records show, by condition, sex group and country",
        "Research papers, drug approvals and research grants for 100 conditions, with 30 cancer types kept separate. Each condition sits in one of five groups, from anatomy or a documented imbalance. Counts, coverage and missing data only."),
      el("p", { class: "muted small", text: A.data.snapshot ? `Data snapshot ${A.data.snapshot}. ${collectedSources} of ${counted.length} sources collected.` : `No data snapshot yet. 0 of ${counted.length} sources collected.` }),
      el("div", { class: "cards" },
        card("Conditions", conditions.length, `${conditions.filter((c) => c.is_cancer).length} cancer types, listed one by one`, hashFor("conditions")),
        card("Papers", total("papers"), "condition-paper pairs", hashFor("conditions")),
        card("US approvals", total("fda"), "condition-product pairs", hashFor("records")),
        card("EU medicines", total("ema"), "condition-product pairs", hashFor("records")),
        card("Grants", total("grants"), "condition-grant pairs", hashFor("records")),
        card("Author countries", pooled ? "not pooled" : countries, "countries with a paper", hashFor("map"))),
      groupPanel(conditions, f, pooled),
      waffle(conditions),
      pooled ? null : A.mapPanel({ conditions, state, compact: true }),
      pooled ? el("figure", { class: "panel" }, el("h2", { text: "Records that mention sex" }), pooledNote()) : sexPanel(conditions, f),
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
    const fiscal = (A.data.condition_summary[0] || {}).nih_fiscal_year;
    const columns = COLUMNS.map((c) => (c.id === "grants" && narrowed ? { ...c, label: "Grant-years" }
      : c.id === "nih" && fiscal ? { ...c, label: `NIH awards, fiscal year ${fiscal} (USD)` } : c));
    const all = A.filtered(f).map((c) => {
      const row = { c, name: c.name };
      for (const col of columns.slice(1)) row[col.id] = A.value(c, col.id, f);
      return row;
    });
    const peaks = Object.fromEntries(columns.slice(1).map((col) => [col.id, Math.max(...all.map((r) => r[col.id] || 0), 1)]));
    const body = el("div", { class: "table-wrap" });
    const count = el("p", { class: "muted small", "aria-live": "polite" });
    /* On a phone each row shows one measure: the one being sorted by, or papers. */
    const shownColumn = () => (state.sort === "name" ? state.shown : (state.shown = state.sort));
    function draw() {
      const q = A.fold(state.search);
      const rows = all.filter((r) => !q || [r.name, ...(r.c.synonyms || [])].some((s) => A.fold(s).includes(q)));
      rows.sort((a, b) => {
        if (state.sort === "name") return state.dir * a.name.localeCompare(b.name);
        const x = a[state.sort], y = b[state.sort];
        if (x === null || y === null) return (x === null) - (y === null) || a.name.localeCompare(b.name);
        return state.dir * (x - y) || a.name.localeCompare(b.name);
      });
      const shown = shownColumn();
      const headRow = el("tr", null, columns.map((col) => el("th", { scope: "col", "aria-sort": state.sort === col.id ? (state.dir > 0 ? "ascending" : "descending") : null },
        el("button", { type: "button", text: col.label + (state.sort === col.id ? (state.dir > 0 ? " ▲" : " ▼") : ""), onclick: () => {
          state.dir = state.sort === col.id ? -state.dir : col.id === "name" ? 1 : -1;
          state.sort = col.id; sort.value = col.id; pick.value = shownColumn(); draw();
        } }))));
      const bodyRows = rows.map((r) => el("tr", null,
        el("td", { class: "l" }, conditionLink(r.c)),
        columns.slice(1).map((col) => (r[col.id] === null
          ? el("td", { class: "nc" + (col.id === shown ? " shown" : ""), "data-label": col.label }, el("span", { text: "not collected" }))
          : el("td", { class: "meter" + (col.id === shown ? " shown" : ""), "data-label": col.label }, el("span", { text: A.fmt(r[col.id]) }), el("i", { style: `width:${(100 * r[col.id] / peaks[col.id]).toFixed(1)}%` }))))));
      body.replaceChildren(rows.length
        ? el("table", { class: "compact" }, el("thead", null, headRow), el("tbody", null, bodyRows))
        : C.empty(`No condition in this selection matches “${state.search.trim()}”. The atlas lists ${A.data.conditions.length} conditions.`));
      count.textContent = `${rows.length} of ${A.data.conditions.length} conditions.`;
    }
    const search = el("input", { type: "search", placeholder: "Search a condition or synonym", "aria-label": "Search a condition or synonym", value: state.search,
      oninput: (e) => { state.search = e.target.value; draw(); } });
    const groups = el("div", { class: "seg", role: "group", "aria-label": "Group" },
      [["", "All 100"], ["cancer", "30 cancer types"], ["other", "70 others"]].map(([value, label]) =>
        el("button", { type: "button", text: label, "aria-pressed": String(state.f.group === value), onclick: () => { state.f.group = value; state.f.condition = ""; go(); } })));
    const sort = el("select", { "aria-label": "Sort by", onchange: (e) => { state.sort = e.target.value; state.dir = state.sort === "name" ? 1 : -1; draw(); } },
      columns.map((c) => el("option", { value: c.id, text: "Sort by " + c.label, selected: state.sort === c.id ? "" : null })));
    const pick = el("select", { "aria-label": "Measure shown", onchange: (e) => {
      state.shown = e.target.value;
      if (state.sort !== "name") { state.sort = state.shown; sort.value = state.sort; }
      draw();
    } }, columns.slice(1).map((c) => el("option", { value: c.id, text: "Show " + c.label, selected: shownColumn() === c.id ? "" : null })));
    draw();
    return [
      ...head("Conditions", "One row per condition. Each bar is scaled within its own column, so compare down a column, not across."),
      C.panel({
        title: "Records by condition", file: "conditions",
        note: f.record ? `Showing records that mention: ${A.RECORD[f.record].toLowerCase()}. Award amounts are not split by sex words.` : "NIH (National Institutes of Health) yearly awards and multi-year commitments are different measures and are never added. NIH years are US federal fiscal years (October to September).",
        body: el("div", null, el("div", { class: "map-bar" }, groups, search, el("span", { class: "sort-pick" }, sort), el("span", { class: "phone-pick" }, pick)), count, body),
        table: { headers: columns.map((c) => c.label).concat(["Group"]), rows: all.map((r) => [r.name, ...columns.slice(1).map((c) => (r[c.id] === null ? "not collected" : r[c.id])), A.GROUPS[A.groupOf(r.c)].label]) },
        tables: yearTables(f),
        sources: sourcesFor(["openalex", "fda", "ema", ...A.GRANT_SOURCES]),
        foot: "FA female anatomy, FP female-predominant, S shared, MP male-predominant, MA male anatomy.",
      }),
    ];
  }

  /* ---------- sex mapping: which group each condition is in, and why ---------- */
  /* Female over male rate, only for rows the rule decided from rates. */
  function ratioText(c) {
    const found = A.data.ratios && A.data.ratios.ratios;
    const v = found && c.sex_rule_basis !== "anatomical" ? found[c.id] : null;
    return v === null || v === undefined ? null : v.toFixed(2);
  }
  const reasonOf = (c) => (c.sex_reason ? c.sex_reason.replace(/[.\s]*$/, ".") : `Decided by: ${A.basisOf(c)}.`);
  const ruleFor = (c) => [reasonOf(c) + (c.sex_url ? " " : ""), c.sex_url ? A.link(c.sex_url, "Source") : null];

  function mappingView(f) {
    const order = Object.keys(A.GROUPS);
    const list = [...A.filtered(f)].sort((a, b) => order.indexOf(A.groupOf(a)) - order.indexOf(A.groupOf(b)) || a.name.localeCompare(b.name));
    const counts = el("div", { class: "cards" }, Object.entries(A.GROUPS).map(([id, g]) => {
      const n = A.data.conditions.filter((c) => A.groupOf(c) === id).length;
      return el("a", { class: "card g-card g-edge-" + id, href: `#/mapping?sex=${id}` },
        el("span", { class: "muted small", text: g.short }), el("b", { text: n }), el("span", { class: "muted small", text: g.label }));
    }));
    const noRatio = (c) => (c.sex_rule_basis === "burden_rate" ? "not available" : "not used");
    /* Female share of cases and near-cut-off marks come from the audit file, when the site has it. */
    const audit = A.data.audit;
    const entry = (c) => audit.get(c.id) || {};
    const unverified = (c) => ((entry(c).case_check || "").startsWith("page-reader") ? " (unverified)" : "");
    const share = (c) => (entry(c).female_case_share ? `${Math.round(100 * entry(c).female_case_share)}%${unverified(c)}` : "no figure");
    const near = (c) => (entry(c).sex_near_cutoff === "true" ? " Close to the cut-off." : "");
    /* Comparison only: the same cut-off on all-age totals. */
    const allAges = (c) => ({ female: "Female-predominant", male: "Male-predominant", both: "Shared" }[c.sex_all_ages] || "not used");
    const headers = ["Condition", "Group", "Decided by", "Female to male rate ratio", "Without age adjustment", ...(audit.size ? ["Female share of cases"] : []), "Evidence", "Cancer type"];
    const cells = (c) => [A.GROUPS[A.groupOf(c)].label, A.basisOf(c), ratioText(c) || noRatio(c), allAges(c), ...(audit.size ? [share(c)] : [])];
    const shownCells = (c) => {
      const out = cells(c), e = entry(c);
      if (audit.size && e.female_case_share && e.case_source_url) {
        out[out.length - 1] = el("span", null, share(c) + " ", A.link(e.case_source_url, [e.case_measure === "ratio_stated" ? "from a stated ratio" : e.case_measure || "cases", e.case_year === "not stated" ? "" : e.case_year].filter(Boolean).join(", ")));
      }
      return out;
    };
    const edit = `${A.REPO}/edit/main/config/sex_mapping.csv`;
    return [
      ...head("Which conditions are in which group", "Every condition sits in one of five groups. The table says how each was decided, so you can check it and correct it."),
      C.panel({
        title: "The rule, in order", sources: [],
        body: el("ol", { class: "rules" }, [
          "Anatomy first. A condition tied to female or male anatomy or pregnancy is female anatomy or male anatomy.",
          "Otherwise, for conditions the World Health Organization (WHO) estimates: female-predominant if the female rate of disability-adjusted life years (DALYs; one DALY is one year of healthy life lost) is at least 1.5 times the male rate, male-predominant if the reverse, shared otherwise. Rates use each sex's own population and the same age mix for both.",
          "The rest follow a cited public source. Rows without a figure in the source are marked.",
          "For comparison only, the table also gives the label from all-age DALY totals, without age adjustment. It does not change a condition's group.",
        ].map((t) => el("li", { text: t }))),
        foot: "A rate of DALYs is not a share of the people affected. The oldest age band is 70 and over, so age differences inside it remain.",
      }),
      counts,
      C.panel({
        title: "Condition by condition", file: "sex-mapping", sources: [],
        note: `${list.length} of ${A.data.conditions.length} conditions. A ratio above 1 means a higher rate in females; below 1, in males. The cut points are 1.50 and 0.67.`,
        body: el("div", null,
          el("p", { class: "small" }, "To change a row, ", A.link(edit, "edit the mapping file"), ": put female, male or both in your_category and a reason in your_reason."),
          el("div", { class: "table-wrap tall" }, C.table(headers, list.map((c) => [conditionLink(c), ...shownCells(c),
            el("span", null, ...ruleFor(c), near(c)), c.is_cancer ? "yes" : "no"]), "stackable words"))),
        table: { headers: headers.concat(["Source link"]), rows: list.map((c) => [c.name, ...cells(c), reasonOf(c) + near(c), c.is_cancer ? "yes" : "no", c.sex_url || ""]) },
        foot: "Ratios are computed by the atlas from WHO Global Health Estimates when the site is built; WHO figures keep WHO's terms. WHO has not endorsed this project.",
      }),
    ];
  }

  /* Distinct active ingredients behind a condition's products; all years, so not shown when filtered. */
  function ingredientNote(c, column, narrowed) {
    const row = !narrowed && A.data.summaryById && A.data.summaryById.get(c.id);
    const value = row && row[column];
    return value === "" || value === undefined || value === false ? "" : ` · ${Number(value).toLocaleString("en-US")} distinct active ingredients`;
  }

  /* ---------- female against male: fixed comparisons of one snapshot ---------- */
  function compareView() {
    const d = A.data.comparisons;
    const research = d && d.includes_research;
    const title = head("Female-linked and male-linked conditions",
      `${research ? "Publications, research funding" : "Research funding"} and drug approvals per unit of disease burden, compared by sex category under four definitions. Nothing here says why any number is what it is.`);
    if (!d) return [...title, el("p", { text: "These comparisons are not available for this build." })];
    const defs = Object.keys(d.definitions);
    const headers = ["Measure", ...defs.map((x) => `${x}. ${d.definitions[x]}`)];
    const fmt = (v) => (v === null ? "no upper limit" : v.toFixed(2));
    const find = (m, x, burden, estimator) => d.comparisons.find((c) => c.measure === m && c.definition === x && c.burden === burden && c.estimator === estimator);
    const rows = (burden, estimator) => d.measures.map((m) => [m.label, ...defs.map((x) => {
      const c = find(m.id, x, burden, estimator);
      const sides = `${c.n_female} and ${c.n_male} conditions`;
      return c.high === null || c.ratio === null ? `too uncertain to compare (${sides})` : `${fmt(c.ratio)} (${fmt(c.low)} to ${fmt(c.high)}); ${sides}`;
    })]);
    const amount = (v, unit) => (unit === "US dollars" ? `$${(v / 1e9).toFixed(2)} billion` : Math.round(v).toLocaleString("en-US"));
    const sizes = ["Conditions (female / male)", ...defs.map((x) => {
      const t = d.totals.find((r) => r.definition === x);
      return `${t.n_female} / ${t.n_male}`;
    })];
    const totals = d.measures.map((m) => [m.label, ...defs.map((x) => {
      const t = d.totals.find((r) => r.measure === m.id && r.definition === x);
      return `${amount(t.female, m.unit)} / ${amount(t.male, m.unit)}`;
    })]);
    const panel = (heading, file, note, body) => C.panel({
      title: heading, file, sources: [], note,
      body: el("div", { class: "table-wrap" }, C.table(headers, body, "stackable words")),
      table: { headers, rows: body },
    });
    const paper = `${A.REPO}/blob/main/paper/manuscript.md`;
    return [
      ...title,
      el("p", null, `Of ${d.tests} median and pooled comparisons with a limited interval, ${d.tests_below_5_percent} differ from random labelling at the 5% level; about ${Math.round(d.tests * 0.05)} would by chance alone. An interval that includes 1 means the two sides cannot be told apart; it does not show that they are equal.`),
      research ? null : el("p", { class: "small" }, "Research publications are not compared yet: their counts are due to be collected again with the current term lists."),
      panel("Female figure as a multiple of the male figure, per burden", "compare-median",
        `Snapshot ${d.snapshot}. Median condition of each side, with a 95% bootstrap interval. Below 1 means less on the female side. Burden is disability-adjusted life years (DALYs; one DALY is one year of healthy life lost) from the World Health Organization: US figures for NIH and FDA, EU figures for EU medicines${research ? ", global for papers" : ""}.`,
        rows("main", "median")),
      panel("The same, pooling each side", "compare-pooled", "Side total over side total DALYs, with a 95% bootstrap interval.", rows("main", "pooled")),
      panel("With the other burden region", "compare-other-burden", "Medians again, with global burden in place of US and EU burden (US in place of global for papers). Several results move.", rows("other", "median")),
      panel("Totals, before burden", "compare-totals", "Female side / male side.", [sizes, ...totals]),
      C.panel({
        title: "Limits", sources: [],
        body: el("ul", null, [
          "Records are matched to conditions by words, which misses some and includes passing mentions.",
          "A whole grant is credited to every condition it mentions. A check by an AI model, not a person, found that about 3 in 10 matched NIH grants only mention the condition in passing.",
          "Generics are not counted; biosimilars are.",
          "Conditions with good treatments have fewer DALYs, which raises their drugs per DALY.",
          "Some conditions, including endometriosis, fibroids and polycystic ovary syndrome, have no burden figure of their own. They count in the totals but not per burden.",
          "Menopause, contraception and infertility are not in the condition list.",
          "Definition A compares very few conditions, and so does B on the male side. With fewer than five on a side, read a multiple as a description of those conditions only.",
          "These comparisons are not recomputed by the monthly update; they stay as computed for the snapshot named above.",
        ].map((t) => el("li", { text: t }))),
      }),
      el("p", { class: "small" }, A.link(paper, "Definitions, methods and the full text are in the paper")),
      ...trialsSection(),
    ];
  }

  /* ---------- registered trials, ClinicalTrials.gov ---------- */
  const TRIALS_TERMS = "https://clinicaltrials.gov/about-site/terms-conditions";
  const count = (v) => Number(v).toLocaleString("en-US");

  function trialsCredit(t) {
    return el("p", { class: "small" }, "Source: ", A.link("https://clinicaltrials.gov/", "ClinicalTrials.gov"), `, data processed by the registry on ${t.processed}. This project matched each record to its own condition list and counted the matches, and claims no rights over the registry's data. `,
      A.link(TRIALS_TERMS, "Terms"), " · ", A.link(`${A.REPO}/tree/main/data/trials`, "counts and method"));
  }

  function trialCard(c) {
    const t = A.data.trials;
    const row = t && t.byId.get(c.id);
    if (!row) return null;
    return card("Registered trials", count(row.interventional),
      `ClinicalTrials.gov, processed ${t.processed}; all years. ${count(row.female_only)} open to women only, ${count(row.male_only)} to men only`,
      "#/compare");
  }

  function trialsSection() {
    const t = A.data.trials;
    if (!t) return [];
    const groups = [["female anatomy", "Female anatomy"], ["breast", "Breast cancer"], ["female-skewed", "Other female-predominant"], ["shared", "Shared by both sexes"],
      ["male-skewed", "Male-predominant"], ["male anatomy", "Male anatomy"], ["female-linked", "All female-linked"], ["male-linked", "All male-linked"]];
    const headers = ["Group", "Trials", "Open to women only", "Open to men only", "Open to all"];
    const rows = groups.filter(([id]) => t.totals.has(id)).map(([id, label]) => {
      const r = t.totals.get(id);
      return [label, count(r.trials), count(r.sex_FEMALE), count(r.sex_MALE), count(r.sex_ALL)];
    });
    const panel = (heading, file, note, head_, body) => C.panel({
      title: heading, file, sources: [], note,
      body: el("div", { class: "table-wrap" }, C.table(head_, body, "stackable words")),
      table: { headers: head_, rows: body },
    });
    const out = [
      el("h2", { text: "Registered clinical trials" }),
      el("p", { text: "A second measure of research: interventional studies (trials) registered on ClinicalTrials.gov, for all years. These counts are kept up to date separately from the monthly snapshot." }),
      panel("Trials by group of conditions", "trials-totals", "Each trial is counted once in a group, however many of its conditions it matched. A trial can appear in more than one group. Open to all does not say who took part.", headers, rows),
    ];
    const cmp = t.comparisons;
    if (cmp) {
      const columns = [["trials", "median", "Median, per global burden"], ["trials", "pooled", "Pooled, per global burden"],
        ["trials_us", "median", "Median, US-site trials per US burden"], ["trials_us", "pooled", "Pooled, US-site trials per US burden"]];
      const head_ = ["Comparison", ...columns.map((x) => x[2])];
      const body = Object.entries(cmp.definitions).map(([id, name]) => [`${id}. ${name}`, ...columns.map(([measure, estimator]) => {
        const r = cmp.comparisons.find((x) => x.measure === measure && x.estimator === estimator && x.definition === id);
        return r ? `${r.female_over_male.toFixed(2)} (${r.low95.toFixed(2)} to ${r.high95.toFixed(2)}); ${r.n_female} and ${r.n_male} conditions` : "not available";
      })]);
      const beyond = cmp.comparisons.filter((r) => r.p_shuffle < 0.05).length;
      out.push(panel("Trials: female figure as a multiple of the male figure, per burden", "trials-multiples",
        `Computed from the counts processed on ${t.day(cmp.data_processed_by_registry)}. Below 1 means fewer trials per DALY on the female side. 95% bootstrap intervals. ${beyond ? `${beyond} of ${cmp.comparisons.length} differ` : "None of these differs"} from random labelling at the 5% level.`, head_, body));
    }
    out.push(C.panel({
      title: "Limits of the trial counts", sources: [],
      body: el("ul", null, [
        "One registry, fuller for US and industry trials. Other national registries are not read.",
        "A trial count is not the number of people enrolled, the money spent or the quality of the research.",
        "Matching is by words in the sponsor's list of conditions. A check by an AI model, not a person, of one record per condition could judge 92, and found 89 about the condition. It says nothing about trials that were missed.",
        "The result for female against male anatomy depends on the burden used: below 1 on global burden, about level or above on US burden. Maternal conditions and cervical cancer account for much of the low global figure.",
        "Endometriosis, fibroids, polycystic ovary syndrome and other conditions without a burden figure are outside every per-burden number.",
        "These counts are left out of archived copies of the project, because the registry asks that its data be kept current.",
      ].map((x) => el("li", { text: x }))),
    }), trialsCredit(t));
    return out;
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

  /* The search behind one condition's numbers, where the snapshot records it. */
  function conditionQuery(ids, field) {
    const row = ids.length === 1 && A.data.summaryById && A.data.summaryById.get(ids[0]);
    return row && /^https?:/.test(row[field] || "") ? [[row[field], "search on the source"]] : [];
  }

  function approvalsPanels(ids, f) {
    const sides = [["US", "US approvals", "fda"], ["EU_EEA", "EU medicines (EU and EEA)", "ema"]].map(([jurisdiction, title, source]) => {
      const collected = A.data.state === "ok" && A.usable(source);
      const pairs = collected ? yearly("approvals_by_year", ids, (r) => r.jurisdiction === jurisdiction && A.inWindow(r.year, f) && (!f.record || r.record_sex_bucket === f.record), "count") : [];
      const span = collected ? A.span("approvals_by_year", (r) => r.jurisdiction === jurisdiction) : null;
      return C.panel({
        title, note: `By approval year${span ? `, ${span[0]} to ${span[1]}` : ""} · condition-product pairs`, file: "approvals-" + source, sources: [source],
        tables: ["approvals_by_year"], queries: conditionQuery(ids, source === "fda" ? "source_url_fda" : "source_url_ema"),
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
      note: "Grant-years: a multi-year grant counts in each year it is recorded. NIH records are placed by US federal fiscal year (October to September), so the axis can run one year past the calendar; other funders by the year of the award. The three charts share one scale.",
      tables: ["grants_by_year"],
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
    view.push(C.panel({ title: "Grant and approval sources", body: sourceTable(["fda", "ema", ...A.GRANT_SOURCES]), sources: [], tables: ["source_rows"] }));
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

    const span = A.data.state === "ok" ? A.span("papers_by_year") : null;
    const topics = A.data.topics.filter((t) => t.condition_id === c.id).sort((a, b) => b.count - a.count).slice(0, 10);
    return [
      el("p", { class: "small" }, el("a", { href: hashFor("conditions"), text: "All conditions" })),
      el("h1", { text: c.name }),
      el("p", { class: "lede" }, chip(c), `${A.GROUPS[A.groupOf(c)].label}. `, ...ruleFor(c), " ",
        el("span", null, c.sex_url ? " · " : "", el("a", { href: "#/mapping", text: "How conditions are grouped" }))),
      ratioText(c) === null ? null : el("p", { class: "small" }, `Female to male DALY rate ratio: ${ratioText(c)} (age-standardised, World Health Organization).`),
      el("p", { class: "ids" }, code("Mondo", c.mondo_id), code("MeSH", c.mesh_id), code("ICD-10", c.icd10), code("ICD-11", c.icd11)),
      A.data.terms && A.data.terms[c.id] ? el("p", { class: "muted small", text: "Words searched in approvals and grants: " + A.data.terms[c.id].join(", ") }) : null,
      sources,
      el("p", { class: "small" }, el("a", { href: `#/burden?condition=${c.id}`, text: "Government grant records by country" })),
      el("div", { class: "cards" },
        card("Papers", A.value(c, "papers", f), "matched in title or abstract"),
        card("US approvals", A.value(c, "fda", f), "applications" + ingredientNote(c, "fda_ingredients", narrowed)),
        card("EU medicines", A.value(c, "ema", f), "authorised, not generic" + ingredientNote(c, "ema_ingredients", narrowed)),
        card(narrowed ? "Grant-years" : "Grants", A.value(c, "grants", f), "from the sources collected" + strictNote([c.id], f, narrowed) + apartNote(s)),
        trialCard(c)),
      sexPanel([c], f),
      C.panel({
        title: "Papers by publication year and sex words mentioned", file: `papers-${c.id}`, sources: ["openalex"],
        tables: ["papers_by_year"], queries: conditionQuery(ids, "source_url_papers"),
        note: `${span ? `Publication years ${span[0]} to ${span[1]}; the latest year is incomplete. ` : ""}One chart per kind of mention, each with its own scale.`, body: paperBody,
        table: { headers: ["Year", "All", ...A.BUCKETS.map((b) => A.RECORD[b])], rows: years.map((y) => [y.year, y.all, ...A.BUCKETS.map((b) => y[b])]) },
      }),
      approvalsPanels(ids, { ...f, record: "" }),
      fundersPanel(ids, { ...f, record: "" }),
      A.mapPanel({ conditions: [c], state }),
      C.panel({
        title: "Most frequent research topics", file: `topics-${c.id}`, sources: ["openalex"], tables: ["topics"], note: "Topic labels assigned by OpenAlex.",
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
        title: `Top 15 countries: ${info.label.toLowerCase()}`, note: info.unit + (state.layer === "grant_recipient" ? ". UK Research and Innovation publishes no recipient country, so the United Kingdom figure leaves out its awards." : ""), file: "top-countries", sources: sourcesFor(info.sources), tables: ["country_counts"],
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
  /* National grant sources that feed the country table only; each has its own run record. */
  function countrySources() {
    const p = el("p", { class: "small" }, "Also read, for the ", el("a", { href: "#/burden", text: "Funding by country" }), " page only: ");
    Object.entries(A.SOURCES).filter(([, s]) => s.countryOnly).forEach(([id, s], i) => {
      if (i) p.append(", ");
      p.append(A.link(`${A.REPO}/blob/main/data/snapshots/${A.data.snapshot}/manifests/${id}.manifest.json`, s.name));
    });
    p.append(". Each link is the record of that source's run.");
    return p;
  }
  function coverageView() {
    const percent = A.data.coverage.map((r) => [r.dimension, (A.SOURCES[r.source] || {}).name || r.source, r.metric, r.numerator === "" ? "not collected" : A.fmt(r.numerator),
      r.denominator === "" ? "not collected" : A.fmt(r.denominator),
      el("div", null, el("span", { text: r.percent === "" ? "not collected" : r.percent + "%" }), r.percent === "" ? null : el("div", { class: "meterline" }, el("i", { style: `width:${Number(r.percent)}%` }))),
      A.link(r.source_url, "source")]);
    const measures = [["papers", "Papers"], ["fda", "US"], ["ema", "EU"], ["grants", "Grants"]];
    const availability = A.data.conditions.map((c) => [c, ...measures.map(([m]) => A.value(c, m, {}))]);
    const word = (v) => (v === null ? "not collected" : v > 0 ? "has records" : "zero records");
    const mark = (v) => el("span", { class: "avail " + (v === null ? "nc" : v > 0 ? "has" : ""), role: "img", "aria-label": word(v), "data-tip": word(v) });
    return [
      ...head("Coverage and missing data", "What was collected, what was not, and how complete the collected records are. Not collected is different from zero."),
      C.panel({ title: "Sources", note: "Collected, partial, failed or not collected.", body: el("div", null, sourceTable(Object.keys(A.SOURCES).filter((id) => !A.SOURCES[id].countryOnly)), countrySources()), sources: [], tables: ["source_rows"] }),
      C.panel({
        title: "Completeness of collected records", file: "coverage", tables: ["coverage"],
        body: percent.length ? el("div", { class: "table-wrap" }, C.table(["Dimension", "Source", "Measure", "Count", "Out of", "Percent", "Link"], percent, "stackable words")) : C.empty(),
        table: { headers: ["Dimension", "Source", "Measure", "Count", "Out of", "Percent"], rows: A.data.coverage.map((r) => [r.dimension, r.source, r.metric, r.numerator, r.denominator, r.percent]) },
        sources: [],
      }),
      C.panel({
        title: "Which conditions have records", file: "availability", sources: [], tables: ["condition_summary"],
        note: "Filled: records found. Outline: zero in the sources collected. Gray with a dashed edge: not collected.",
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
            "Some 360Giving publisher files could not be loaded, so charity grant counts are incomplete. The 360Giving query record names each failed file.",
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
      text("Downloads", el("div", null, files, el("p", null, A.link(A.REPO, "Code, configuration and paper")))),
      text("Condition groups (the main view)", el("div", null,
        el("p", { text: "Each condition has one fixed group. Anatomy means tied to female or male anatomy or pregnancy. Predominant means a documented imbalance: a female to male rate ratio of at least 1.5 either way, or a cited source. It is not a share of cases." }),
        el("p", null, el("a", { href: "#/mapping", text: "The group, rule and source for every condition" })))),
      text("Records that mention sex (secondary)", el("p", { text: "Words found in a paper's title or abstract, an approval's indication text or a grant's title and abstract. Female words: female, women, girls and their singulars. Male words: male, men, boys and their singulars. A word shows mention, not analysis by sex, and it does not say which sex a condition relates to. These groups do not separately represent intersex or transgender people." })),
      text("Names used here", list([
        "FDA: US Food and Drug Administration.",
        "EU and EEA: European Union and European Economic Area.",
        "EMA: European Medicines Agency.",
        "NIH: US National Institutes of Health.",
        "UKRI: UK Research and Innovation.",
        "CORDIS: Community Research and Development Information Service, the European Union's database of research projects.",
      ])),
      text("Counting rules", list([
        "A record can match several conditions and counts under each, so sums are condition-record pairs.",
        "Cancer types are listed one by one and are not added together.",
        "Maternal conditions overlap pre-eclampsia and postpartum haemorrhage; do not add them.",
        "Yearly grant figures are grant-years. NIH yearly awards and multi-year commitments are never added.",
        "COVID-19 grants from 360Giving publishers other than Wellcome are mostly relief and service funding: they are shown on the COVID-19 page only and are in no grant total.",
        "Country counts overlap and are not adjusted for population.",
        "The latest year may be incomplete.",
      ])),
      text("Terms of reuse", el("div", { class: "table-wrap" }, C.table(["Source", "Used for", "Terms", "Page"],
        Object.values(A.SOURCES).map((s) => [s.name, s.use, s.licence, A.link(s.terms, "terms")]), "stackable words"))),
      text("Credits and changes", el("div", null,
        list([
          "Contains data from UK Research and Innovation (UKRI) Gateway to Research, licensed under the Open Government Licence v3.0. Filtered, matched, converted to US dollars and totalled by this project.",
          "European Union, CORDIS, https://cordis.europa.eu, CC BY 4.0. Changed: filtered, matched, converted and totalled.",
          "Wellcome grants data via 360Giving, CC BY 4.0. Changed: filtered, matched, converted and totalled.",
          "Other 360Giving publishers are credited by name and licence in the publisher list below.",
          "Source: Department of Science and Technology, Government of India.",
          "Contains information licensed under the Open Government Licence - Canada (Canadian Institutes of Health Research). Contains data under NLOD distributed by the Research Council of Norway. Source: Austrian Science Fund (FWF). Each filtered, matched, converted and totalled by this project.",
          "Source: NIH RePORTER. Source: US Food and Drug Administration, openFDA. Source: European Medicines Agency. Source: ECB statistics.",
          "Data from OpenAlex (openalex.org), CC0.",
          A.data.trials ? `Registered trial counts: ClinicalTrials.gov (U.S. National Library of Medicine), processed ${A.data.trials.processed}. Modified by matching records to this project's conditions and counting them.` : "Registered trial counts: ClinicalTrials.gov.",
          "Mondo Disease Ontology, CC BY 4.0. Courtesy of the U.S. National Library of Medicine (MeSH, MedlinePlus). MeSH as read on 2026-12-30; it may not reflect the most current data.",
          "ICD-11, World Health Organization, CC BY-ND 3.0 IGO. ICD-10, World Health Organization. Codes are unchanged.",
          "ISO 3166; Debian iso-codes via pycountry. Made with Natural Earth.",
        ]),
        el("p", null, A.link(`${A.REPO}/blob/main/DATA_SOURCES.md`, "Terms and credits for every source"), " · ", A.link(`${A.REPO}/blob/main/licenses/360giving_publishers.md`, "360Giving publisher list")))),
      text("How well matching works", el("div", null,
        el("p", { text: "Samples of matches in the 2026-11 snapshot were checked by an artificial intelligence (AI) model, not by people. Ranges are 95% intervals." }),
        list([
          "Drug approvals: 98% of matched records relate to the condition (97 to 100), and 83% are approvals to treat it (78 to 88).",
          "NIH grants: in 71% the condition is a central or real part of the project (64 to 78), and in 56% the central subject (48 to 63). Most of the rest mention it in passing.",
          "Other grants, central or a real part: UK Research and Innovation 57% (47 to 67), Canada 72% (61 to 81), Wellcome 74% (64 to 83), European Union (CORDIS) 80% (69 to 88), Norway 100% (89 to 100), other 360Giving publishers 93% (83 to 97, COVID-19 left out).",
          "Found, out of true links: US approvals 85% (76 to 91), EU medicines 92% (85 to 96), NIH grants 97% (86 to 99).",
          "Stricter grant count (condition in the title, or in two or more sentences): right in 98% of an NIH sample (94 to 99) keeping 73% of on-topic grants, and in 97% across the six other sources checked (94 to 99) keeping 65%.",
          "Most COVID-19 grants from 360Giving publishers other than Wellcome paid for relief or running services, not work on the disease. They are shown apart and are in no grant total.",
          "Not checked: grants from Austria and India, and paper counts.",
        ]))),
      text("Not an assessment", el("p", { text: "This site reports what public records contain and where they are missing. It does not explain why counts differ, and it is not medical, legal or policy advice." })),
    ];
  }

  const burden = (f) => A.burdenView(f, (id) => { state.f.condition = id; go(); });
  const VIEWS = { overview, compare: compareView, mapping: mappingView, burden, conditions: conditionsView, condition: conditionView, map: mapView, records: recordsView, coverage: coverageView, data: dataView };

  /* ---------- filters ---------- */
  function setupFilters() {
    const options = (select, entries, first) => select.replaceChildren(el("option", { value: "", text: first }), ...entries.map(([value, text]) => el("option", { value, text })));
    options($("f-sex"), Object.entries(A.GROUPS).map(([id, g]) => [id, g.label]), "All five groups");
    options($("f-condition"), A.data.conditions.map((c) => [c.id, c.name]).sort((a, b) => a[1].localeCompare(b[1])), "All listed");
    options($("f-record"), Object.entries(A.RECORD), "Any");
    const papers = A.span("papers_by_year"), approvals = A.span("approvals_by_year"), grants = A.span("grants_by_year");
    const note = [papers && `Papers ${papers[0]} to ${papers[1]}`, approvals && `approvals ${approvals[0]} to ${approvals[1]}`,
      grants && `grants ${grants[0]} to ${grants[1]} (NIH by US fiscal year)`].filter(Boolean).join("; ");
    $("f-years-note").textContent = note ? note + "." : "";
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
      if (k === "sex" || k === "group") state.f.condition = "";
      if (k === "condition" && v) { state.f.sex = ""; state.f.group = ""; }
      if (k === "from" && state.f.to && v > state.f.to) state.f.to = v;
      if (k === "to" && state.f.from && v && v < state.f.from) state.f.from = v;
      go();
    });
    const close = () => { $("filters").classList.remove("open"); $("filters-toggle").setAttribute("aria-expanded", "false"); };
    $("filters-toggle").addEventListener("click", () => {
      $("filters").classList.add("open"); $("filters-toggle").setAttribute("aria-expanded", "true"); $("f-sex").focus();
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
    const reason = disabled ? REASON[state.view] || "" : A.data.state !== "ok" ? "Sex words and years can be filtered once data is collected." : "";
    $("f-reason").textContent = reason;
    $("f-reason").hidden = !reason;

    const f = active();
    const label = { sex: (v) => (A.GROUPS[v] || {}).label || v, group: (v) => (v === "cancer" ? "30 cancer types" : "70 other conditions"),
      condition: (v) => (A.data.byId.get(v) || {}).name || v, record: (v) => A.RECORD[v], from: (v) => "From " + v, to: (v) => "To " + v };
    const chips = FILTERS.filter((k) => f[k]).map((k) => el("button", { type: "button", text: label[k](f[k]) + " ✕", "aria-label": "Remove filter: " + label[k](f[k]),
      onclick: () => { state.f[k] = ""; go(); } }));
    $("chips").replaceChildren(...chips);
    $("chips").hidden = !chips.length;
    $("filters-toggle").textContent = chips.length ? `Filters (${chips.length})` : "Filters";
  }

  /* Publication counts read before the term lists were widened say so until they are collected again. */
  const TERMS_WIDENED = "2026-12-31T03:00:00Z";
  function oldPaperNotice() {
    const s = A.source("openalex");
    if (!["overview", "conditions", "condition", "map"].includes(state.view) || !s || !s.retrieved_at || s.retrieved_at >= TERMS_WIDENED) return null;
    return el("p", { class: "empty-note", text: "Publication counts were collected before the condition search words were narrowed and widened. Some include another meaning of a word (for example “lupus” in wolf research, or the French “goût” for gout), and neonatal sepsis shows almost none. They are due to be collected again." });
  }

  let lastRoute = "";
  function render() {
    readHash();
    syncFilters();
    for (const a of document.querySelectorAll('header.top nav a[href="#/compare"]')) a.hidden = !A.data.comparisons;
    for (const a of document.querySelectorAll("header.top nav a")) {
      const view = a.getAttribute("href").slice(2).split("?")[0];
      if (view === (state.view === "condition" ? "conditions" : state.view)) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    $("view").replaceChildren(...[oldPaperNotice(), ...VIEWS[state.view](active())].filter(Boolean));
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
      $("view").replaceChildren();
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
