// Shared by the big screen, the phones and the evidence page.
const $ = id => document.getElementById(id);
const pct = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1) + "%";
const fell = v => Math.abs(v).toFixed(1) + "%";
const set = (id, text) => { if ($(id).textContent !== String(text)) $(id).textContent = text; };

function el(tag, props = {}, ...kids) {            // text is always added as text, so names can't inject code
  const e = document.createElement(tag);
  for (const p in props) p === "style" ? e.style.cssText = props[p] : p in e ? e[p] = props[p] : e.setAttribute(p, props[p]);
  e.append(...kids);
  return e;
}
function sv(tag, attrs, text) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const a in attrs) e.setAttribute(a, attrs[a]);
  if (text != null) e.textContent = text;
  return e;
}
const key = (color, text) => el("span", { className: "key" }, el("i", { style: `--c:var(${color})` }), text);

async function api(path, body) {
  const r = await fetch(path, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!r.ok) throw Object.assign(Error(d.error), { status: r.status });
  return d;
}

// Price lines. series: [{p: prices, c: colour, n: label, mark: second the news arrived}]
function lines(svg, series, W, H, seconds, length, room = 96) {
  const all = series.flatMap(s => s.p), lo = Math.min(88, ...all) - 2, hi = Math.max(106, ...all) + 2;
  const x = i => 48 + i / length * (W - 48 - room), y = v => 14 + (hi - v) / (hi - lo) * (H - 52);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.replaceChildren();
  for (let v = Math.ceil(lo / 10) * 10; v <= hi; v += 10)
    svg.append(sv("line", { x1: 48, x2: W - room, y1: y(v), y2: y(v), stroke: "var(--line)" }), sv("text", { x: 40, y: y(v) + 5, "text-anchor": "end" }, v));
  svg.append(sv("text", { x: 48, y: H - 10 }, "Start"), sv("text", { x: W - room, y: H - 10, "text-anchor": "end" }, seconds + " seconds"));
  const ends = series.map(s => y(s.p.at(-1)));
  if (ends.length > 1 && Math.abs(ends[0] - ends[1]) < 22) {
    const up = ends[0] <= ends[1] ? 0 : 1, mid = (ends[0] + ends[1]) / 2;
    ends[up] = mid - 11; ends[1 - up] = mid + 11;
  }
  series.forEach((s, j) => {
    const last = s.p.length - 1;
    if (s.mark != null && last > s.mark)
      svg.append(sv("line", { x1: x(s.mark), x2: x(s.mark), y1: 14, y2: H - 38, stroke: "var(--soft)", "stroke-width": 1.5, "stroke-dasharray": "6 4" }), sv("text", { x: x(s.mark) + 8, y: 28 }, "Bad news"));
    svg.append(sv("polyline", { points: s.p.map((v, i) => x(i) + "," + y(v)).join(" "), fill: "none", stroke: s.c, "stroke-width": 4, "stroke-linejoin": "round", "stroke-linecap": "round" }),
      sv("circle", { cx: x(last), cy: y(s.p[last]), r: 7, fill: s.c, stroke: "#fff", "stroke-width": 2 }));
    if (s.n) svg.append(sv("text", { x: x(last) + 14, y: ends[j] + 5 }, s.n));
  });
}
