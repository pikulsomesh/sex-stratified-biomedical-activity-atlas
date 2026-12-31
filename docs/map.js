// World map: record counts by country. Zero and "not collected" are drawn differently.
(function () {
  "use strict";
  const A = window.Atlas;
  const { el, svg } = A;
  const WORLD = window.ATLAS_WORLD;

  // The top of the scale is split further: most large countries are past 100,000 papers.
  const CLASSES = ["0", "1 to 9", "10 to 99", "100 to 999", "1,000 to 9,999", "10,000 to 99,999", "100,000 to 299,999", "300,000 to 999,999", "1,000,000 or more"];
  const CUTS = [1, 10, 100, 1000, 10000, 100000, 300000, 1000000];
  const classOf = (v) => CUTS.filter((c) => v >= c).length;
  A.MAP_LAYERS = {
    paper_affiliation: { label: "Paper author affiliations", short: "Authors", unit: "condition-paper pairs", sources: ["openalex"],
      note: "A paper with authors in several countries counts once in each." },
    grant_recipient: { label: "Grant recipients", short: "Recipients", unit: "condition-grant pairs", sources: A.GRANT_SOURCES,
      note: "Only the funders collected here. UK Research and Innovation (UKRI) publishes no recipient country, so its awards count as no country recorded and are not in the United Kingdom figure." },
    grant_funder: { label: "Grant funders", short: "Funders", unit: "condition-grant pairs", sources: A.GRANT_SOURCES,
      note: "Countries with no collected funder source are shown in gray with a dashed edge: that is not zero." },
  };
  // Viewbox of each region, as x, y, width, height in the projected map.
  const W = WORLD.width, H = WORLD.height;
  const REGIONS = { World: [0, 0, W, H], Europe: [430, 35, 170, 100], Africa: [405, 140, 230, 230], Asia: [560, 60, 330, 220],
    "North America": [60, 30, 300, 210], "South America": [230, 210, 200, 230], Oceania: [760, 250, 200, 160] };

  A.countryTotals = function (dimension, ids) {
    const totals = new Map();
    const covered = new Set();
    let unknown = 0, eu = 0;
    for (const r of A.data.country_counts) {
      if (r.dimension !== dimension) continue;
      covered.add(r.country);
      if (!ids.has(r.condition_id)) continue;
      const n = Number(r.count);
      if (r.country === "unknown") unknown += n;
      else if (r.country === "EU") eu += n;
      else totals.set(r.country, (totals.get(r.country) || 0) + n);
    }
    const collected = A.data.state === "ok" && A.collected(dimension === "paper_affiliation" ? "papers" : "grants");
    // Funder countries exist only where a funder source was collected; elsewhere nothing is known.
    const known = (code) => collected && !!code && (dimension !== "grant_funder" || covered.has(code));
    return { totals, unknown, eu, hasEu: covered.has("EU"), collected, known };
  };

  /* The map itself, with regions, zoom, drag and arrow-key movement. Callers choose the fills. */
  A.worldMap = function ({ label, classFor, tipFor, onPick, order }) {
    const map = svg("svg", { class: "map", viewBox: REGIONS.World.join(" "), role: "application", tabindex: "0", "aria-label": label });
    map.append(svg("path", { class: "sea", d: WORLD.sphere }));
    const shapes = new Map();
    const markers = [];
    let marked = [];
    function pick(code, name) {
      marked.forEach((p) => p.classList.remove("on"));
      marked = (shapes.get(code) || { parts: [] }).parts;
      marked.forEach((p) => { p.classList.add("on"); p.parentNode.append(p); });
      onPick(code, name || A.countryName(code));
    }
    for (const c of WORLD.countries) {
      const cls = "c " + classFor(c.c);
      const tipText = tipFor(c.c, c.n);
      const parts = [svg("path", { class: cls, d: c.d, "data-tip": tipText })];
      if (c.s && c.c) {
        const dot = svg("circle", { class: cls, cx: c.x, cy: c.y, r: 2.2, "data-tip": tipText });
        markers.push(dot); parts.push(dot);
      }
      for (const p of parts) { p.addEventListener("click", () => pick(c.c, c.n)); map.append(p); }
      if (c.c) shapes.set(c.c, { parts, name: c.n });
    }
    let current = -1;
    map.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!step || !order.length) return;
      e.preventDefault();
      current = (current + step + order.length) % order.length;
      pick(order[current], (shapes.get(order[current]) || {}).name);
    });

    let box = [...REGIONS.World];
    function setBox(next) {
      const w = Math.min(Math.max(next[2], W / 12), W), h = w * H / W;
      const x = Math.min(Math.max(next[0] + (next[2] - w) / 2, 0), W - w);
      const y = Math.min(Math.max(next[1] + (next[3] - h) / 2, 0), H - h);
      box = [x, y, w, h];
      map.setAttribute("viewBox", box.join(" "));
      map.classList.toggle("zoomed", w < W - 1);
      markers.forEach((m) => m.setAttribute("r", 2.2 * Math.sqrt(w / W)));
    }
    const scale = (f) => setBox([box[0] + box[2] * (1 - f) / 2, box[1] + box[3] * (1 - f) / 2, box[2] * f, box[3] * f]);
    let drag = null;
    map.addEventListener("pointerdown", (e) => { if (box[2] < W - 1) drag = [e.clientX, e.clientY, box[0], box[1]]; });
    map.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const k = box[2] / map.getBoundingClientRect().width;
      setBox([drag[2] - (e.clientX - drag[0]) * k, drag[3] - (e.clientY - drag[1]) * k, box[2], box[3]]);
    });
    for (const end of ["pointerup", "pointercancel", "pointerleave"]) map.addEventListener(end, () => { drag = null; });

    const regions = el("select", { "aria-label": "Region", onchange: (e) => setBox([...REGIONS[e.target.value]]) },
      Object.keys(REGIONS).map((r) => el("option", { value: r, text: r })));
    const node = el("div", { class: "map-wrap" }, el("div", { class: "zoom" },
      el("button", { type: "button", "aria-label": "Zoom in", text: "+", onclick: () => scale(0.65) }),
      el("button", { type: "button", "aria-label": "Zoom out", text: "−", onclick: () => scale(1.55) }),
      el("button", { type: "button", "aria-label": "Show the whole world", text: "↺", onclick: () => { regions.value = "World"; setBox([...REGIONS.World]); } })), map);
    return { node, regions, pick };
  };

  A.mapPanel = function ({ conditions, state, level, compact }) {
    const ids = new Set(conditions.map((c) => c.id));
    let layer = state.layer || "paper_affiliation";
    const host = el("div");
    let panel;

    function build() {
      const info = A.MAP_LAYERS[layer];
      const data = A.countryTotals(layer, ids);
      const value = (code) => (data.known(code) ? data.totals.get(code) || 0 : null);
      const statusText = (code) => {
        const v = value(code);
        return v === null ? "not collected" : `${A.fmt(v)} ${info.unit}`;
      };
      const rows = [...data.totals].sort((a, b) => b[1] - a[1]);

      const readout = el("p", { class: "readout", "aria-live": "polite",
        text: data.collected ? "Select or point at a country for its count." : "Not collected yet: every country is gray." });
      const world = A.worldMap({
        label: `World map of ${info.label.toLowerCase()}. Arrow keys move through countries from the largest count.`,
        classFor: (code) => { const v = value(code); return v === null ? "knc" : "k" + classOf(v); },
        tipFor: (code, name) => `${name}\n${code ? statusText(code) : "not collected"}`,
        order: rows.map((r) => r[0]),
        onPick: (code, name) => {
          readout.replaceChildren(el("strong", { text: name }), `: ${code ? statusText(code) : "not collected"}.`);
          if (code && data.totals.get(code) && ids.size > 1) {
            const top = A.data.country_counts.filter((r) => r.dimension === layer && r.country === code && ids.has(r.condition_id))
              .sort((a, b) => b.count - a.count).slice(0, 5);
            readout.append(" Largest by condition: ");
            top.forEach((r, i) => {
              const c = A.data.byId.get(r.condition_id);
              readout.append(i ? ", " : "", el("a", { href: `#/condition/${r.condition_id}`, text: c ? c.name : r.condition_id }), ` ${A.fmt(r.count)}`);
            });
            readout.append(".");
          }
        },
      });

      const tabs = el("div", { class: "seg", role: "group", "aria-label": "Map layer" }, Object.entries(A.MAP_LAYERS).map(([id, l]) =>
        el("button", { type: "button", "aria-pressed": String(id === layer), text: l.short, title: l.label,
          onclick: () => { layer = id; state.layer = id; replace(); } })));
      const legend = el("ul", { class: "map-legend", "aria-label": `Legend: number of ${info.unit}` },
        CLASSES.map((label, k) => el("li", null, el("i", { class: "k" + k }), label)),
        el("li", null, el("i", { class: "knc" }), "Not collected"));

      const side = el("div", { class: "side-counts" });
      if (data.collected) {
        side.append(el("div", { text: `Unknown country: ${A.fmt(data.unknown)}` }));
        if (data.hasEu) side.append(el("div", { text: `European Union as funder (not a country, not shaded): ${A.fmt(data.eu)}` }));
      }

      const body = el("div", null,
        el("div", { class: "map-bar" }, tabs, compact ? null : world.regions),
        world.node, legend, readout, side);

      return A.charts.panel({
        title: info.label, level, file: `countries-${layer}`, sources: info.sources.filter((id) => A.data.state !== "ok" || A.usable(id)), tables: ["country_counts"],
        note: `${conditions.length === 1 ? conditions[0].name : conditions.length + " conditions"} · ${info.unit} · all years, all records`,
        foot: `${info.note} Counts are not adjusted for population. Boundaries imply no position on status. Map: Natural Earth.`,
        body,
        table: { headers: ["Country", "Code", "Count"], rows: rows.map(([code, n]) => [A.countryName(code), code, n]) },
      });
    }
    function replace() { const next = build(); panel.replaceWith(next); panel = next; }
    panel = build();
    host.append(panel);
    return host;
  };
})();
