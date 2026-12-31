// Government grant records by country, beside WHO disease burden where the built site has it
// (added at deploy time, never committed). The two are never divided into one another.
(function () {
  "use strict";
  const A = window.Atlas;
  const C = A.charts;
  const { el } = A;

  const STATUS = {
    records_found: { label: "records found", meaning: "A government grant record mentions the condition.", cls: "g-found" },
    no_match_in_collected_source: { label: "no match in collected source", meaning: "The source was read; no record mentions the condition.", cls: "g-nomatch" },
    published_not_collected: { label: "published, not collected", meaning: "A list or portal is published, but no open list was read by this pipeline.", cls: "g-published" },
    no_open_record_found: { label: "no open record found", meaning: "One search found no project-level public list.", cls: "g-noopen" },
    not_searched: { label: "not searched", meaning: "Nobody has looked.", cls: "g-unsearched" },
    collection_failed: { label: "collection failed", meaning: "A pipeline problem this month.", cls: "g-missed" },
    not_collected_this_run: { label: "not collected this run", meaning: "This source was not read for this snapshot.", cls: "g-missed" },
    collected: { label: "read by this pipeline", meaning: "Government grant records are read by this pipeline; no snapshot yet.", cls: "g-reads" },
  };
  const MEASURES = {
    dalys_per_100k: { label: "DALYs per 100,000 people (calculated by the atlas)", short: "Per 100,000", cuts: [10, 100, 500, 1000, 5000],
      classes: ["under 10", "10 to 99", "100 to 499", "500 to 999", "1,000 to 4,999", "5,000 or more"] },
    dalys_thousands: { label: "DALYs, thousands", short: "Total", cuts: [1, 10, 100, 1000, 10000],
      classes: ["under 1", "1 to 9", "10 to 99", "100 to 999", "1,000 to 9,999", "10,000 or more"] },
  };
  const state = { measure: "dalys_per_100k", country: "IN" };
  let loading = null;

  const parseCSV = A.parseCSV;
  async function optional(path, parse) {
    try {
      const response = await fetch(path);
      return response.ok ? parse(await response.text()) : null;
    } catch { return null; }
  }
  /* Loaded only when this view is first opened: the country tables are large. */
  function load() {
    if (!loading) {
      loading = Promise.all([
        optional("data/country_condition.csv", parseCSV),
        optional("data/country_condition_funders.csv", parseCSV),
        optional("government_funders.json", JSON.parse),
        optional("data/burden_accessed.json", JSON.parse),
      ]).then(([table, funders, registry, who]) => ({ accessed: (who && who.accessed) || "", year: (who && who.year) || 2023, table: table || [], funders: funders || [], registry: (registry && registry.countries) || {}, checked: (registry && registry.checked_on) || "" }));
    }
    return loading;
  }

  const num = (v) => (v === "" || v === undefined ? null : Number(v));
  const show = (v, digits) => (v === null ? "no value" : v.toLocaleString("en-US", { maximumFractionDigits: digits ?? 0 }));
  const statusOf = (code) => STATUS[code] || { label: String(code).replace(/_/g, " "), meaning: "", cls: "g-unsearched" };

  function statusLegend(codes) {
    return el("ul", { class: "map-legend" }, codes.map((c) => el("li", { title: STATUS[c].meaning }, el("i", { class: STATUS[c].cls }), STATUS[c].label)));
  }

  /* How much of one condition's burden sits in countries of each record status. */
  function statusShares(rows) {
    const known = rows.filter((r) => num(r.dalys_thousands) !== null);
    const total = known.reduce((a, r) => a + num(r.dalys_thousands), 0);
    return Object.keys(STATUS).map((code) => {
      const list = known.filter((r) => r.gov_record_status === code).sort((a, b) => num(b.dalys_thousands) - num(a.dalys_thousands));
      const part = list.reduce((a, r) => a + num(r.dalys_thousands), 0);
      return { code, countries: list.length, share: total ? (100 * part) / total : 0, largest: list.slice(0, 3).map((r) => r.country) };
    }).filter((s) => s.countries);
  }

  function sharePanel(condition, rows) {
    const shares = statusShares(rows);
    const headers = ["Government grant records", "Countries", "Share of DALYs (%)", "Largest burdens in this group"];
    const cells = shares.map((s) => [STATUS[s.code].label, s.countries, show(s.share, 1), s.largest.join("; ")]);
    return C.panel({
      title: "Where the burden is, and whether records were read", file: `burden-by-record-status-${condition.id}`, sources: [], tables: ["country_condition"],
      note: `${condition.name} · share of the DALYs of all countries with a WHO estimate`,
      foot: "Only the first group has been read. No list found is not no funding: a country in any other group may well fund research on this condition.",
      body: el("div", { class: "table-wrap" }, C.table(headers, cells, "stackable words")),
      table: { headers, rows: cells },
    });
  }

  /* Ranks inside one country: burden beside grants found. Ranks, never a ratio. */
  function countryRanks(table, iso2) {
    const rows = table.filter((r) => r.iso2 === iso2 && num(r.dalys_thousands) !== null);
    const rankBy = (value) => {
      const sorted = rows.map(value).sort((a, b) => b - a);
      return (r) => sorted.indexOf(value(r)) + 1;
    };
    const burden = rankBy((r) => num(r.dalys_thousands));
    const grants = rankBy((r) => num(r.gov_grant_count) || 0);
    return rows.map((r) => ({ row: r, burden: burden(r), grants: num(r.gov_grant_count) ? grants(r) : null, of: rows.length }))
      .sort((a, b) => a.burden - b.burden);
  }

  function countryPanel(host, conditionId, data) {
    const names = new Map(data.table.filter((r) => r.gov_record_status === "records_found").map((r) => [r.iso2, r.country]));
    if (!names.size) return "";
    const code = names.has(state.country) ? state.country : [...names.keys()][0];
    const ranks = countryRanks(data.table, code);
    const picked = ranks.filter((x) => x.burden <= 20 || x.row.condition_id === conditionId);
    const headers = ["Condition", "Burden rank", "DALYs, thousands", "Government grants", "Rank by grants", "Government grant records"];
    const cells = picked.map((x) => [x.row.condition_name, x.burden, show(num(x.row.dalys_thousands), 1),
      num(x.row.gov_grant_count) === null ? "none" : show(num(x.row.gov_grant_count)), x.grants === null ? "none" : x.grants, statusOf(x.row.gov_record_status).label]);
    const select = el("select", { "aria-label": "Country", onchange: (e) => { state.country = e.target.value; draw(host, conditionId, data); } },
      [...names].sort((a, b) => a[1].localeCompare(b[1])).map(([c, name]) => el("option", { value: c, text: name, selected: c === code ? "" : null })));
    const note = data.registry[code] && data.registry[code].note;
    return C.panel({
      title: "Within one country: burden beside grants found", file: `burden-and-grant-ranks-${code}`, tables: ["country_condition"],
      sources: [...new Set(data.table.filter((r) => r.iso2 === code).flatMap((r) => (r.gov_sources ? r.gov_sources.split(";") : [])))].filter((s) => A.SOURCES[s]),
      note: `${names.get(code)} · its 20 largest burdens of ${ranks.length ? ranks[0].of : 0} conditions with an estimate, and the condition selected above`,
      foot: `A grant counts when its collected text names the condition, so general words such as "stroke" or "heart disease" alone may be missed. "None" means no match was found, not that nothing was funded.${note ? " " + note : ""}`,
      body: el("div", null, el("label", { class: "pick" }, "Country ", select), el("div", { class: "table-wrap tall" }, C.table(headers, cells, "stackable words"))),
      table: { headers, rows: cells },
    });
  }

  function draw(host, conditionId, data) {
    const condition = A.data.byId.get(conditionId);
    const rows = data.table.filter((r) => r.condition_id === conditionId);
    const byCode = new Map(rows.map((r) => [r.iso2, r]));
    const measure = MEASURES[state.measure];
    const value = (code) => { const r = byCode.get(code); return r ? num(r[state.measure]) : null; };
    const govStatus = (code) => {
      const r = byCode.get(code);
      if (r) return r.gov_record_status || "not_searched";
      return (data.registry[code] && data.registry[code].status) || "not_searched";
    };
    const hasData = rows.length > 0;
    // Burden figures are added when the site is built; without them only grants show.
    const hasBurden = rows.some((r) => num(r.dalys_thousands) !== null);

    const readout = el("div", { class: "readout", "aria-live": "polite" },
      hasData ? "Select a country on the map, or a name in the table." : "No grant values yet. The map shows where government grant records were looked for.");
    function describe(code, name) {
      const r = byCode.get(code);
      const status = statusOf(govStatus(code));
      readout.replaceChildren(el("h3", { text: name }),
        hasBurden ? el("p", { text: `Burden: ${r && num(r.dalys_thousands) !== null ? `${show(num(r.dalys_thousands), 1)} thousand DALYs (${r.burden_year}), ${show(num(r.dalys_per_100k), 1)} per 100,000 (atlas calculation)` : "no estimate"}.` }) : "",
        el("p", null, "Government grant records: ", el("strong", { text: status.label }), `. ${status.meaning}`));
      if (r && r.gov_record_status === "records_found") {
        readout.append(el("p", { text: `${show(num(r.gov_grant_count))} grants, record years ${r.gov_record_years || "not stated"}. Annual awards, all record years added: USD ${show(num(r.gov_annual_award_usd))}. Multi-year commitments USD ${show(num(r.gov_total_commitment_usd))}.` }));
      }
      const entry = data.registry[code] || {};
      if (entry.note) readout.append(el("p", { class: "muted small", text: entry.note }));
      if (status.cls === "g-published" && /^https:/.test(entry.url || "")) readout.append(el("p", { class: "small" }, A.link(entry.url, "The published source")));
      const iso3 = r && r.iso3;
      const list = data.funders.filter((f) => f.iso3 === iso3 && f.condition_id === conditionId).sort((a, b) => b.grant_count - a.grant_count);
      if (list.length) {
        readout.append(el("div", { class: "table-wrap tall" }, C.table(["Funder", "Relation", "Type", "Grants", "Annual awards, record years added (USD)", "Commitments (USD)", "Record years", "Source"],
          list.map((f) => [f.funder_name, f.relation === "domestic_government" ? "domestic government" : "international", f.funder_type,
            show(num(f.grant_count)), show(num(f.annual_award_usd)), show(num(f.total_commitment_usd)), f.record_years || "not stated", A.link(f.source_url, f.source)]), "stackable words")));
      }
    }

    const order = [...rows].filter((r) => num(r[state.measure]) !== null).sort((a, b) => b[state.measure] - a[state.measure]).map((r) => r.iso2);
    // Six burden steps spread over the map's eight colors.
    const STEPS = [1, 3, 4, 6, 7, 8];
    const classOf = (v) => STEPS[measure.cuts.filter((c) => v >= c).length];
    const burdenMap = A.worldMap({
      label: `World map of ${measure.label} for ${condition.name}`, order,
      classFor: (code) => (value(code) === null ? "knc" : "k" + classOf(value(code))),
      tipFor: (code, name) => `${name}\n${value(code) === null ? "no estimate" : `${show(value(code), 1)} ${measure.label}`}`,
      onPick: describe,
    });
    const govMap = A.worldMap({
      label: `World map of government grant record status for ${condition.name}`, order: Object.keys(data.registry).sort(),
      classFor: (code) => statusOf(govStatus(code)).cls,
      tipFor: (code, name) => `${name}\n${statusOf(govStatus(code)).label}`,
      onPick: describe,
    });
    // Only the statuses that some country on the map has.
    const present = new Set(window.ATLAS_WORLD.countries.map((c) => govStatus(c.c)));
    const used = ["records_found", "collected", "no_match_in_collected_source", "published_not_collected", "no_open_record_found", "not_searched", "collection_failed", "not_collected_this_run"].filter((s) => present.has(s));

    const toggle = el("div", { class: "seg", role: "group", "aria-label": "Burden measure" }, Object.entries(MEASURES).map(([id, m]) =>
      el("button", { type: "button", "aria-pressed": String(id === state.measure), text: m.short, title: m.label,
        onclick: () => { state.measure = id; draw(host, conditionId, data); } })));

    const headers = ["Country", ...(hasBurden ? ["DALYs per 100,000 (atlas calculation)", "DALYs, thousands"] : []), "Government grant records", "Government grants", "Annual awards, record years added (USD)", "Commitments (USD)", "Record years", "International grants", "International funders"];
    const cells = (r) => [...(hasBurden ? [num(r.dalys_per_100k), num(r.dalys_thousands)] : []), statusOf(r.gov_record_status).label, num(r.gov_grant_count),
      num(r.gov_annual_award_usd), num(r.gov_total_commitment_usd), r.gov_record_years || null, num(r.intl_grant_count), num(r.intl_funder_count)];
    const rank = hasBurden ? "dalys_per_100k" : "gov_grant_count";
    const sorted = [...rows].sort((a, b) => (num(b[rank]) ?? -1) - (num(a[rank]) ?? -1) || a.country.localeCompare(b.country));
    const tableRows = sorted.map((r) => [el("button", { type: "button", class: "link", text: r.country, onclick: () => { describe(r.iso2, r.country); readout.scrollIntoView({ behavior: "smooth", block: "nearest" }); } }),
      ...cells(r).map((v) => (v === null ? "none" : typeof v === "number" ? show(v, 1) : v))]);

    const sources = data.table.length ? [...new Set(rows.flatMap((r) => (r.gov_sources ? r.gov_sources.split(";") : [])))].filter((s) => A.SOURCES[s]) : [];
    host.replaceChildren(
      el("div", { class: hasBurden ? "grid2 maps" : "maps" },
        !hasBurden ? "" : C.panel({
          title: "Disease burden", note: `${condition.name} · ${measure.label} · the legend runs from low to high`, sources: [], tables: ["country_condition"],
          foot: `Source: World Health Organization, Global Health Estimates ${data.year}, disability-adjusted life years by cause and country${data.accessed ? `, accessed ${data.accessed}` : ""}; data from WHO Member States. Rates per 100,000 are calculated by the atlas from WHO figures. WHO figures keep WHO's terms, not CC BY 4.0. WHO has not endorsed this project. Gray with a dashed edge: no estimate.`,
          body: el("div", null, el("div", { class: "map-bar" }, toggle, burdenMap.regions), burdenMap.node,
            el("ul", { class: "map-legend" }, measure.classes.map((label, k) => el("li", null, el("i", { class: "k" + STEPS[k] }), label)), el("li", null, el("i", { class: "knc" }), "No estimate"))),
        }),
        C.panel({
          title: "Government grant records", note: `${condition.name} · what was found, not what exists`, sources, tables: ["country_condition", "country_condition_funders"],
          foot: `No record found does not mean not funded: institute budgets, in-house research and health programmes are not grant records.${data.checked ? ` Sources searched on ${data.checked}.` : ""}`,
          body: el("div", null, el("div", { class: "map-bar" }, govMap.regions), govMap.node, statusLegend(used)),
        })),
      el("figure", { class: "panel" }, readout),
      !hasBurden ? "" : sharePanel(condition, rows),
      !hasBurden ? "" : countryPanel(host, conditionId, data),
      C.panel({
        title: "Country by country", file: `burden-and-grants-${conditionId}`, sources: [], tables: ["country_condition", "country_condition_funders"],
        note: (hasBurden ? "Sorted by DALYs per 100,000." : "Sorted by government grants found.") + " Grant years differ between sources, so amounts are not comparable across countries.",
        body: hasData ? el("div", { class: "table-wrap tall" }, C.table(headers, tableRows, "stackable words")) : C.empty("Not collected yet."),
        table: { headers: headers.concat(["ISO3"]), rows: sorted.map((r) => [r.country, ...cells(r).map((v) => v ?? ""), r.iso3]) },
      }));
  }

  A.burdenView = function (f, pickCondition) {
    const id = f.condition || "tuberculosis";
    const select = el("select", { "aria-label": "Condition", onchange: (e) => pickCondition(e.target.value) },
      [...A.data.conditions].sort((a, b) => a.name.localeCompare(b.name)).map((c) => el("option", { value: c.id, text: c.name, selected: c.id === id ? "" : null })));
    const host = el("div", null, C.empty("Loading country values."));
    load().then((data) => draw(host, A.data.byId.has(id) ? id : "tuberculosis", data));
    return [
      el("h1", { text: "Government grant records by country" }),
      el("p", { class: "lede" }, "The government grant records found for each condition, by country, beside disease burden from ",
        A.link("https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/global-health-estimates-leading-causes-of-dalys", "WHO Global Health Estimates"), "."),
      el("label", { class: "pick" }, "Condition ", select),
      host,
    ];
  };
})();
