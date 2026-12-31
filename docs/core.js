// Data loading and counting rules. A value is null when its source was not collected: never zero.
(function () {
  "use strict";
  const A = (window.Atlas = {});

  A.REPO = "https://github.com/pikulsomesh/sex-stratified-biomedical-activity-atlas";
  A.BUCKETS = ["female_predominant_or_specific", "male_predominant_or_specific", "shared_or_sex_neutral", "unassigned_or_missing"];
  A.CATEGORY = {
    female_predominant_or_specific: { chip: "F", label: "Female-specific or female-predominant" },
    male_predominant_or_specific: { chip: "M", label: "Male-specific or male-predominant" },
    shared_or_sex_neutral: { chip: "S", label: "Shared by both sexes" },
    unassigned_or_missing: { chip: "U", label: "Unassigned or missing" },
  };
  /* The main sex view: a fixed group for each condition, from anatomy or a documented imbalance. */
  A.GROUPS = {
    female_anatomical: { chip: "FA", short: "Female anatomy", label: "Female-specific anatomy or pregnancy" },
    female_predominant: { chip: "FP", short: "Female-predominant", label: "Female-predominant, both sexes affected" },
    shared: { chip: "S", short: "Shared", label: "Shared by both sexes" },
    male_predominant: { chip: "MP", short: "Male-predominant", label: "Male-predominant, both sexes affected" },
    male_anatomical: { chip: "MA", short: "Male anatomy", label: "Male-specific anatomy" },
  };
  A.groupOf = (c) => {
    const anatomy = c.sex_basis === "anatomical";
    if (c.sex_bucket === "female_predominant_or_specific") return anatomy ? "female_anatomical" : "female_predominant";
    if (c.sex_bucket === "male_predominant_or_specific") return anatomy ? "male_anatomical" : "male_predominant";
    return "shared";
  };
  /* Parts of a listed parent (pre-eclampsia and postpartum haemorrhage sit inside maternal
     conditions) are left out of group figures, so nothing is counted twice. */
  A.noParts = (list) => {
    const ids = new Set(list.map((c) => c.id));
    return list.filter((c) => !(c.parent_id && ids.has(c.parent_id)));
  };
  A.isAnatomical = (c) => A.groupOf(c).endsWith("_anatomical");
  A.RECORD = {
    female_predominant_or_specific: "Female terms only",
    male_predominant_or_specific: "Male terms only",
    shared_or_sex_neutral: "Both female and male terms",
    unassigned_or_missing: "No sex term",
  };
  A.SHORT = { female_predominant_or_specific: "female", male_predominant_or_specific: "male", shared_or_sex_neutral: "both", unassigned_or_missing: "none" };
  /* How each condition's sex category was decided. */
  A.BASIS = {
    anatomical: "anatomy or pregnancy", burden_rate: "WHO rate ratio",
    cited_ratio: "cited source with a figure", cited_statement: "cited source, no figure",
    user_correction: "author's correction", no_evidence: "no evidence found",
    prevalence_skew: "documented imbalance", none: "no restriction or imbalance",
  };
  A.basisOf = (c) => A.BASIS[c.sex_rule_basis] || A.BASIS[c.sex_basis] || c.sex_basis;
  A.FUNDERS = ["government", "private", "philanthropic"];
  A.GRANT_SOURCES = ["nih", "ukri", "cordis", "wellcome", "gates", "360giving"];
  A.SOURCES = {
    openalex: { name: "OpenAlex", use: "papers", licence: "CC0 1.0", terms: "https://openalex.org/about" },
    fda: { name: "openFDA / Drugs@FDA", use: "approvals", licence: "CC0 1.0 unless noted", terms: "https://open.fda.gov/license" },
    ema: { name: "European Medicines Agency", use: "approvals", licence: "Reuse with the agency acknowledged", terms: "https://www.ema.europa.eu/en/about-us/legal-notice" },
    nih: { name: "NIH RePORTER", use: "grants", licence: "Mostly US public domain", terms: "https://www.nih.gov/about-nih/frequently-asked-questions" },
    ukri: { name: "UKRI Gateway to Research", use: "grants", licence: "Open Government Licence", terms: "https://gtr.ukri.org/terms-of-use-for-gtr" },
    cordis: { name: "CORDIS (European Union)", use: "grants", licence: "CC BY 4.0", terms: "https://cordis.europa.eu/about/legal" },
    wellcome: { name: "Wellcome (360Giving)", use: "grants", licence: "Declared per dataset", terms: "https://registry.threesixtygiving.org/" },
    dst_india: { name: "Department of Science and Technology, Government of India", use: "grants", countryOnly: true, licence: "Free reproduction with the source acknowledged", terms: "https://dst.gov.in/policies/copyright-policy" },
    cihr: { name: "Canadian Institutes of Health Research", use: "grants", countryOnly: true, licence: "Open Government Licence - Canada", terms: "https://open.canada.ca/en/open-government-licence-canada" },
    rcn: { name: "Research Council of Norway", use: "grants", countryOnly: true, licence: "Norwegian Licence for Open Government Data 2.0", terms: "https://data.norge.no/en/datasets/d23bbbfa-fdad-4dab-b31b-4daadbfa3299" },
    fwf: { name: "Austrian Science Fund (FWF)", use: "grants", countryOnly: true, licence: "CC0 1.0", terms: "https://www.fwf.ac.at/en/discover/open-api" },
    gates: { name: "Gates Foundation", use: "grants", licence: "Not collected: terms bar redistribution", terms: "https://www.gatesfoundation.org/terms-of-use" },
    "360giving": { name: "Other 360Giving publishers", use: "grants", licence: "Declared per dataset", terms: "https://registry.threesixtygiving.org/" },
  };
  A.TABLES = ["condition_summary", "papers_by_year", "approvals_by_year", "grants_by_year", "country_counts", "topics", "coverage", "source_rows"];

  A.data = { conditions: [], byId: new Map(), snapshot: "", state: "none" };
  for (const t of A.TABLES) A.data[t] = [];

  A.fmt = (v) => (v === null || v === undefined || v === "" ? "not collected" : Number(v).toLocaleString("en-US"));
  A.compact = (v) => Number(v).toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 });
  A.num = (v) => (v === "" || v === null || v === undefined ? null : Number(v));
  const names = typeof Intl.DisplayNames === "function" ? new Intl.DisplayNames(["en"], { type: "region" }) : null;
  A.countryName = (code) => {
    if (code === "unknown") return "Unknown country";
    if (code === "EU") return "European Union (funder)";
    try { return (names && names.of(code)) || code; } catch { return code; }
  };

  function unpack(payload) {
    return payload.rows.map((values) => {
      const row = {};
      payload.columns.forEach((column, i) => {
        const value = values[i];
        row[column] = payload.url_columns.includes(column) && value !== "" ? payload.urls[value] : value;
      });
      return row;
    });
  }

  async function getJSON(path) {
    const response = await fetch(path);
    if (response.status === 404) return null;
    if (!response.ok) throw new Error(path);
    return response.json();
  }

  /* Registered trial counts from ClinicalTrials.gov. Refreshed on their own, not part of a snapshot. */
  async function loadTrials() {
    const csv = (name) => fetch(`data/trials/${name}`).then((r) => (r.ok ? r.text() : Promise.reject(new Error(name)))).then(parseCSV);
    const [manifest, comparisons, rows, totals] = await Promise.all([
      getJSON("data/trials/manifest.json"), getJSON("data/trials/comparisons.json").catch(() => null),
      csv("trials_by_condition.csv"), csv("distinct_totals.csv")]);
    if (!manifest) return null;
    const day = (stamp) => new Date(`${String(stamp).slice(0, 10)}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    return {
      manifest, comparisons, day,
      processed: day(manifest.data_processed_by_registry),
      byId: new Map(rows.filter((r) => r.method === "conditions").map((r) => [r.condition_id, r])),
      totals: new Map(totals.filter((r) => r.method === "conditions").map((r) => [r.group, r])),
    };
  }

  A.parseCSV = parseCSV;
  function parseCSV(text) {
    const rows = [];
    let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (quoted) {
        if (ch !== '"') cell += ch;
        else if (text[i + 1] === '"') { cell += '"'; i++; }
        else quoted = false;
      } else if (ch === '"') quoted = true;
      else if (ch === ",") { row.push(cell); cell = ""; }
      else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
      else if (ch !== "\r") cell += ch;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    const head = rows.shift() || [];
    return rows.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
  }
  A.load = async function () {
    const catalogue = await getJSON("conditions.json");
    if (!catalogue) throw new Error("conditions.json");
    const list = Array.isArray(catalogue) ? catalogue : catalogue.conditions;
    A.data.conditions = list.map((c) => ({ ...c, is_cancer: c.is_cancer === true || c.is_cancer === "true" }));
    A.data.byId = new Map(A.data.conditions.map((c) => [c.id, c]));
    /* Added when the site is built; never in the repository. */
    A.data.ratios = await getJSON("data/sex_ratios.json").catch(() => null);
    /* Optional: case shares and near-cut-off marks for the mapping table. */
    const audit = await fetch("sex_mapping_audit.csv").then((r) => (r.ok ? r.text() : "")).catch(() => "");
    A.data.audit = new Map(parseCSV(audit).map((r) => [r.condition_id, r]));
    /* The words searched per condition, written when the site is built. */
    A.data.terms = await getJSON("search_terms.json").catch(() => null);
    /* Group-level comparisons of three common statements, computed for one snapshot. */
    A.data.claims = await getJSON("data/claims.json").catch(() => null);
    A.data.trials = await loadTrials().catch(() => null);
    const summary = await getJSON("data/condition_summary.json");
    if (!summary) { A.data.state = "none"; return; }
    const rest = await Promise.all(A.TABLES.slice(1).map((t) => getJSON(`data/${t}.json`)));
    A.data.condition_summary = unpack(summary);
    A.TABLES.slice(1).forEach((t, i) => { A.data[t] = rest[i] ? unpack(rest[i]) : []; });
    A.data.snapshot = summary.snapshot_id;
    A.data.summaryById = new Map(A.data.condition_summary.map((r) => [r.condition_id, r]));
    A.data.state = "ok";
  };

  A.source = (id) => A.data.source_rows.find((s) => s.source === id);
  A.sourceStatus = (id) => (A.source(id) || {}).status || "not_collected";
  A.usable = (id) => ["collected", "partial"].includes(A.sourceStatus(id));
  A.collected = (dimension) => Object.keys(A.SOURCES).some((id) => A.SOURCES[id].use === dimension && A.usable(id));

  /* Years present in the yearly tables. */
  A.years = function () {
    const set = new Set();
    for (const t of ["papers_by_year", "approvals_by_year", "grants_by_year"]) {
      for (const r of A.data[t]) if (Number(r.year) > 1900) set.add(Number(r.year));
    }
    return [...set].sort((a, b) => a - b);
  };
  A.isNarrowed = (f) => {
    const y = A.years();
    return !!y.length && ((f.from && f.from > y[0]) || (f.to && f.to < y[y.length - 1]));
  };
  A.inWindow = (year, f) => {
    if (!year) return !A.isNarrowed(f);
    return (!f.from || Number(year) >= f.from) && (!f.to || Number(year) <= f.to);
  };

  A.filtered = function (f) {
    return A.data.conditions.filter((c) =>
      (!f.sex || A.groupOf(c) === f.sex) &&
      (!f.condition || c.id === f.condition) &&
      (!f.group || (f.group === "cancer") === c.is_cancer));
  };
  /* Cancer types are listed one by one and never added together. */
  A.pooledCancer = (f) => f.group === "cancer" && !f.condition;

  const index = new Map();
  function byCondition(table) {
    if (!index.has(table)) {
      const map = new Map();
      for (const r of A.data[table]) {
        if (!map.has(r.condition_id)) map.set(r.condition_id, []);
        map.get(r.condition_id).push(r);
      }
      index.set(table, map);
    }
    return index.get(table);
  }
  A.rowsFor = (table, id) => byCondition(table).get(id) || [];

  /* Papers per year and per record sex category, from the four title and abstract query variants. */
  A.paperYears = function (id) {
    const years = new Map();
    for (const r of A.rowsFor("papers_by_year", id)) {
      if (!years.has(r.year)) years.set(r.year, {});
      years.get(r.year)[r.query_variant] = Number(r.count);
    }
    return [...years].map(([year, v]) => ({ year: Number(year), all: v.condition_only || 0, ...split(v.condition_only, v.female_terms, v.male_terms, v.female_and_male_terms) }))
      .sort((a, b) => a.year - b.year);
  };
  function split(all, female, male, both) {
    all = all || 0; female = female || 0; male = male || 0; both = both || 0;
    return {
      female_predominant_or_specific: Math.max(female - both, 0),
      male_predominant_or_specific: Math.max(male - both, 0),
      shared_or_sex_neutral: both,
      unassigned_or_missing: Math.max(all - female - male + both, 0),
    };
  }

  /* One condition, one measure, under the current filters. */
  A.value = function (c, measure, f) {
    if (A.data.state !== "ok") return null;
    const s = A.data.summaryById.get(c.id);
    if (!s) return null;
    const narrowed = A.isNarrowed(f);
    if (measure === "papers") {
      if (s.papers_total === "" || s.papers_total === undefined) return null;
      if (narrowed) return A.paperYears(c.id).filter((y) => A.inWindow(y.year, f)).reduce((a, y) => a + (f.record ? y[f.record] : y.all), 0);
      if (!f.record) return Number(s.papers_total);
      if (s.papers_female_terms === "" || s.papers_male_terms === "") return null;
      return split(+s.papers_total, +s.papers_female_terms, +s.papers_male_terms, +s.papers_female_and_male_terms)[f.record];
    }
    if (measure === "fda" || measure === "ema") {
      const total = s[measure === "fda" ? "fda_applications" : "ema_medicines"];
      if (total === "" || total === undefined) return null;
      if (!narrowed) return Number(f.record ? s[`${measure}_${A.SHORT[f.record]}`] : total);
      const jurisdiction = measure === "fda" ? "US" : "EU_EEA";
      return A.rowsFor("approvals_by_year", c.id).filter((r) => r.jurisdiction === jurisdiction && A.inWindow(r.year, f) && (!f.record || r.record_sex_bucket === f.record))
        .reduce((a, r) => a + Number(r.count), 0);
    }
    if (measure === "grants") {
      if (s.grants_count === "" || s.grants_count === undefined) return null;
      if (!narrowed) return Number(f.record ? s[`grants_${A.SHORT[f.record]}`] : s.grants_count);
      return A.rowsFor("grants_by_year", c.id).filter((r) => A.inWindow(r.year, f) && (!f.record || r.record_sex_bucket === f.record))
        .reduce((a, r) => a + Number(r.grant_count), 0);
    }
    if (measure === "nih") return narrowed || f.record ? null : A.num(s.nih_awarded_usd);
    if (measure === "commitment") return narrowed || f.record ? null : A.num(s.commitment_usd);
    return null;
  };

  /* Sum over conditions: counts condition-record pairs. null when nothing was collected. */
  A.sum = function (conditions, measure, f) {
    let total = null;
    for (const c of conditions) {
      const v = A.value(c, measure, f);
      if (v !== null) total = (total || 0) + v;
    }
    return total;
  };

  /* The middle value across conditions that have one, so groups of different sizes compare. */
  A.median = function (conditions, measure, f) {
    const values = conditions.map((c) => A.value(c, measure, f)).filter((v) => v !== null).sort((a, b) => a - b);
    if (!values.length) return { n: 0, median: null };
    const mid = values.length >> 1;
    return { n: values.length, median: values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2 };
  };

  /* First and last year present in one yearly table, for axis and filter labels. */
  A.span = function (table, keep) {
    const years = A.data[table].filter((r) => Number(r.year) > 1900 && (!keep || keep(r))).map((r) => Number(r.year));
    return years.length ? [years.reduce((a, b) => Math.min(a, b)), years.reduce((a, b) => Math.max(a, b))] : null;
  };

  /* Search text without accents, possessives or apostrophes: "Parkinson's" finds "Parkinson". */
  A.fold = (s) => String(s).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[\u2019']s\b/g, "").replace(/[\u2019']/g, "").replace(/[-\s]+/g, " ").trim();

  /* Record sex split for one kind of record over a set of conditions. */
  A.sexSplit = function (conditions, measure, f) {
    const out = {};
    for (const bucket of A.BUCKETS) {
      const v = A.sum(conditions, measure, { ...f, record: bucket });
      if (v === null) return null;
      out[bucket] = v;
    }
    return out;
  };
  A.MEASURES = [
    { id: "papers", label: "Papers", note: "sex terms in title or abstract", unit: "condition-paper pairs", sources: ["openalex"] },
    { id: "fda", label: "US approvals", note: "indication text", unit: "condition-product pairs", sources: ["fda"] },
    { id: "ema", label: "EU medicines", note: "indication text", unit: "condition-product pairs", sources: ["ema"] },
    { id: "grants", label: "Grants", note: "title, and abstract where read", unit: "condition-grant pairs", sources: A.GRANT_SOURCES },
  ];
})();
