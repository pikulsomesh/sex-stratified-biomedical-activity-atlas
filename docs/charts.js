// Small chart helpers drawn as inline SVG. Colours come from style.css.
(function () {
  "use strict";
  const A = window.Atlas;
  const C = (A.charts = {});

  const el = (A.el = function (tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value);
    }
    for (const child of children.flat()) if (child !== null && child !== undefined && child !== false) node.append(child);
    return node;
  });
  const svg = (A.svg = function (tag, attrs, ...children) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined) continue;
      if (key === "text") node.textContent = value;
      else node.setAttribute(key, value);
    }
    for (const child of children.flat()) if (child) node.append(child);
    return node;
  });
  A.link = (url, text) => (/^https?:\/\//.test(url || "") ? el("a", { href: url, rel: "noopener", text }) : el("span", { text }));

  /* ---------- tooltip ---------- */
  const tip = document.getElementById("tip");
  function place(x, y) {
    tip.style.left = Math.min(x + 12, window.innerWidth - tip.offsetWidth - 8) + "px";
    tip.style.top = Math.min(y + 14, window.innerHeight - tip.offsetHeight - 8) + "px";
  }
  function show(target, x, y) { tip.textContent = target.getAttribute("data-tip"); tip.hidden = false; place(x, y); }
  document.addEventListener("pointermove", (e) => {
    const t = e.target.closest && e.target.closest("[data-tip]");
    if (t) show(t, e.clientX, e.clientY); else tip.hidden = true;
  });
  document.addEventListener("focusin", (e) => {
    if (e.target.hasAttribute && e.target.hasAttribute("data-tip")) {
      const r = e.target.getBoundingClientRect(); show(e.target, r.left, r.bottom - 8);
    }
  });
  document.addEventListener("focusout", () => { tip.hidden = true; });
  window.addEventListener("scroll", () => { tip.hidden = true; }, { passive: true });

  /* ---------- panel: title, chart, table view, download, source line ---------- */
  function csv(table) {
    const quote = (v) => `"${String(v ?? "").replace(/"/g, '""').replace(/^([=+\-@])/, "'$1")}"`;
    return [table.headers, ...table.rows].map((r) => r.map(quote).join(",")).join("\n") + "\n";
  }
  C.table = function (headers, rows, cls) {
    return el("table", { class: cls },
      el("thead", null, el("tr", null, headers.map((h) => el("th", { scope: "col", text: h })))),
      el("tbody", null, rows.map((r) => el("tr", null, r.map((v, i) => el("td", { "data-label": headers[i] }, v instanceof Node ? v : String(v)))))));
  };
  C.panel = function ({ title, note, body, table, file, sources, foot, level, tables, queries }) {
    const chart = el("div", { class: "panel-body" }, body);
    const tools = el("div", { class: "panel-tools" });
    let view = null;
    if (table && table.rows.length) {
      const toggle = el("button", { type: "button", "aria-pressed": "false", text: "Table", title: "Show the same values as a table" });
      toggle.addEventListener("click", () => {
        const on = toggle.getAttribute("aria-pressed") !== "true";
        toggle.setAttribute("aria-pressed", String(on));
        toggle.textContent = on ? "Chart" : "Table";
        if (on && !view) { view = el("div", { class: "table-wrap tall" }, C.table(table.headers, table.rows)); chart.after(view); }
        chart.hidden = on;
        if (view) view.hidden = !on;
      });
      const download = el("button", { type: "button", text: "CSV", title: "Download these values" });
      download.addEventListener("click", () => {
        const a = el("a", { href: URL.createObjectURL(new Blob([csv(table)], { type: "text/csv" })), download: `${file || "atlas"}-${A.data.snapshot || "no-snapshot"}.csv` });
        a.click(); URL.revokeObjectURL(a.href);
      });
      tools.append(toggle, download);
    }
    const caption = el("figcaption", null, foot ? el("span", { text: foot + " " }) : null, C.sourceLine(sources, tables, queries));
    return el("figure", { class: "panel" },
      el("div", { class: "panel-head" }, el("div", null, el(level || "h2", { text: title }), note ? el("p", { class: "muted small", text: note }) : null), tools),
      chart, caption);
  };
  /* Where the numbers come from: each source's terms, the snapshot files and the query records. */
  C.sourceLine = function (sources, tables, queries) {
    const box = el("span");
    const list = (label, links) => {
      box.append(label);
      links.forEach((link, i) => { if (i) box.append(", "); box.append(link); });
      box.append(". ");
    };
    const ids = sources || [];
    const folder = (kind) => `${A.REPO}/${kind}/main/data/snapshots/${A.data.snapshot}`;
    if (ids.length) list(ids.length > 1 ? "Sources: " : "Source: ", ids.map((id) => A.link(A.SOURCES[id].terms, A.SOURCES[id].name)));
    if (!A.data.snapshot) {
      if (ids.length) box.append("No snapshot yet.");
      return box;
    }
    if (tables && tables.length) list("Numbers: ", tables.map((t) => A.link(`${folder("blob")}/${t}.csv`, `${t}.csv`)));
    const records = ids.filter((id) => A.usable(id)).map((id) => A.link(`${folder("blob")}/manifests/${id}.manifest.json`, A.SOURCES[id].name));
    // With many sources, one link to the folder keeps the caption short.
    if (records.length) list("Query records: ", records.length > 2 ? [A.link(`${folder("tree")}/manifests`, "one file per source")] : records);
    if (queries && queries.length) list("This condition: ", queries.map(([url, text]) => A.link(url, text)));
    if (ids.length || (tables && tables.length)) box.append(`Snapshot ${A.data.snapshot}.`);
    return box;
  };
  C.empty = (text) => el("p", { class: "empty-note", text: text || "Not collected yet." });

  /* ---------- sex terms: one 100% bar per kind of record ---------- */
  function swatch(cls) { return svg("svg", { width: 14, height: 14, "aria-hidden": "true" }, svg("rect", { class: cls, x: 1, y: 1, width: 12, height: 12, rx: 2 })); }
  C.sexLegend = function (extra) {
    return el("ul", { class: "legend" },
      A.BUCKETS.map((b) => el("li", null, swatch("seg-" + b), A.RECORD[b])),
      extra === false ? null : el("li", null, swatch("seg-nc"), "Not collected"));
  };
  C.sexBar = function (name, note, split, unit) {
    const holder = el("div", { class: "sexrow" }, el("div", { class: "name" }, name, el("small", { text: note })));
    const total = split ? A.BUCKETS.reduce((a, b) => a + split[b], 0) : 0;
    const bar = svg("svg", { class: "stack", width: "100%", height: 26, preserveAspectRatio: "none", viewBox: "0 0 1000 26", role: "img" });
    if (!total) {
      bar.setAttribute("aria-label", `${name}: ${split ? "no records" : "not collected"}`);
      bar.append(svg("rect", { class: "seg-nc", x: 1, y: 3, width: 998, height: 20, "vector-effect": "non-scaling-stroke", "data-tip": split ? "0 records" : "Not collected" }));
      holder.append(bar, el("div", { class: "nums", text: split ? "0 records in the sources collected" : "Not collected yet" }));
      return holder;
    }
    const pct = (v) => (v / total >= 0.001 || !v ? (100 * v / total).toFixed(1) : "<0.1") + "%";
    bar.setAttribute("aria-label", `${name}: ` + A.BUCKETS.map((b) => `${A.RECORD[b]} ${pct(split[b])}`).join(", "));
    let x = 0;
    for (const b of A.BUCKETS) {
      const w = 1000 * split[b] / total;
      if (!w) continue;
      bar.append(svg("rect", { class: "seg-" + b, x: x + 2, y: 3, width: Math.max(w - 4, 1), height: 20, "data-tip": `${name}\n${A.RECORD[b]}: ${A.fmt(split[b])} (${pct(split[b])})` }));
      x += w;
    }
    holder.append(bar, el("div", { class: "nums", text: A.BUCKETS.map((b) => `${A.SHORT[b] === "none" ? "no term" : A.SHORT[b]} ${pct(split[b])}`).join(" · ") + ` · ${A.fmt(total)} ${unit}` }));
    return holder;
  };

  /* ---------- yearly columns ---------- */
  C.columns = function (pairs, { label, width = 420, height = 150, max } = {}) {
    if (!pairs.length) return C.empty("No records with a year in this window.");
    const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", role: "img", "aria-label": `${label}, by year` });
    const peak = max || Math.max(...pairs.map((p) => p[1]), 1);
    const left = 44, bottom = height - 20, top = 10, step = (width - left - 6) / pairs.length;
    for (const f of [0, 0.5, 1]) {
      const y = bottom - (bottom - top) * f;
      root.append(svg("line", { class: f ? "grid-line" : "axis-line", x1: left, x2: width - 6, y1: y, y2: y }),
        svg("text", { class: "muted", x: left - 6, y: y + 4, "text-anchor": "end", text: A.compact(peak * f) }));
    }
    const every = Math.ceil(pairs.length / 7);
    pairs.forEach(([year, value], i) => {
      const h = value ? Math.max((bottom - top) * value / peak, 1.5) : 0;
      const x = left + i * step;
      root.append(svg("rect", { class: "bar", x: x + 1, y: bottom - h, width: Math.max(step - 2, 1), height: h, rx: Math.min(2, step / 4) }),
        svg("rect", { class: "hit", x, y: top, width: step, height: bottom - top, "data-tip": `${label}\n${year}: ${A.fmt(value)}` }));
      if ((pairs.length - 1 - i) % every === 0) root.append(svg("text", { class: "muted", x: x + step / 2, y: height - 5, "text-anchor": "middle", text: year }));
    });
    return root;
  };

  /* ---------- yearly line, one panel per sex-term group so lines do not cross ---------- */
  C.lines = function (rows, bucket, label) {
    const width = 300, height = 130, left = 44, bottom = height - 20, top = 8;
    const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", role: "img", "aria-label": `${label}, papers by year` });
    const peak = Math.max(...rows.map((r) => r[bucket]), 1);
    const step = rows.length > 1 ? (width - left - 10) / (rows.length - 1) : 0;
    for (const f of [0, 1]) {
      const y = bottom - (bottom - top) * f;
      root.append(svg("line", { class: f ? "grid-line" : "axis-line", x1: left, x2: width - 4, y1: y, y2: y }),
        svg("text", { class: "muted", x: left - 6, y: y + 4, "text-anchor": "end", text: A.compact(peak * f) }));
    }
    const pts = rows.map((r, i) => [left + 4 + i * step, bottom - (bottom - top) * r[bucket] / peak]);
    root.append(svg("path", { class: "line " + bucket, d: "M" + pts.map((p) => p.map((v) => v.toFixed(1)).join(",")).join("L") }));
    rows.forEach((r, i) => root.append(svg("rect", { class: "hit", x: pts[i][0] - step / 2, y: top, width: Math.max(step, 6), height: bottom - top, "data-tip": `${label}\n${r.year}: ${A.fmt(r[bucket])}` })));
    root.append(svg("text", { class: "muted", x: left, y: height - 5, text: rows[0].year }),
      svg("text", { class: "muted", x: width - 4, y: height - 5, "text-anchor": "end", text: rows[rows.length - 1].year + " (latest may be incomplete)" }));
    return root;
  };

  /* ---------- horizontal ranked bars ---------- */
  C.ranked = function (items) {
    const peak = Math.max(...items.map((i) => i.value), 1);
    return el("table", null, el("tbody", null, items.map((item) => el("tr", null,
      el("td", { class: "l" }, item.label),
      el("td", { class: "meter", style: "width:45%" }, el("i", { style: `width:${(100 * item.value / peak).toFixed(1)}%;margin-left:0` })),
      el("td", { text: A.fmt(item.value) })))));
  };
})();
