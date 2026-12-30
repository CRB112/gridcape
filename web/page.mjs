import { capeCin, parcelPath } from "./cape.mjs";

// The map: a point every 0.25 degrees, north to south, then west to east.
const ROWS = 101, COLS = 241, LEVELS = 22, POINTS = ROWS * COLS;
const NORTH = 50, WEST = -125, STEP = 0.25;
const STEPS = [100, 500, 1000, 2500, 4000]; // CAPE where the color changes
const START = 37 * COLS + 168; // 40.75°N, 83°W, in Ohio

const $ = (id) => document.getElementById(id);
const map = $("map"), canvas = $("field"), tip = $("tip");
const warmer = $("warmer"), wetter = $("wetter");
const whole = (x) => Math.round(x).toLocaleString("en-US").replace("-", "−");
const signed = (x) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(1) + " °C";

const cape = new Float64Array(POINTS), cin = new Float64Array(POINTS);
let pressure, temperature, dewpoint, borders;
let selected = START;
let run = 0; // goes up with every recalculation, so an outdated one can stop

async function load() {
  const get = async (name) => {
    const reply = await fetch(name);
    if (!reply.ok) throw new Error(`${name}: ${reply.status}`);
    return reply;
  };
  const [packed, lines] = await Promise.all([get("storm.bin"), get("borders.json")]);
  borders = await lines.json();
  const raw = await new Response(
    packed.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const values = Float64Array.from(new Float32Array(raw));
  [pressure, temperature, dewpoint] = [0, 1, 2].map((i) =>
    values.subarray(i * POINTS * LEVELS, (i + 1) * POINTS * LEVELS));
}

// Pressure, temperature and dewpoint for some points, with the sliders applied at the ground.
function columns(first, last) {
  const [p, t, td] = [pressure, temperature, dewpoint].map((v) =>
    v.slice(first * LEVELS, last * LEVELS));
  for (let i = 0; i < p.length; i += LEVELS) {
    t[i] += +warmer.value;
    td[i] = Math.min(td[i] + +wetter.value, t[i]); // air can't be more than saturated
  }
  return [p, t, td];
}

async function calculateMap() {
  const mine = ++run;
  let ms = 0;
  $("status").textContent = "Calculating…";
  for (let first = 0; first < POINTS; first += 10 * COLS) {
    await new Promise((done) => setTimeout(done)); // let the page stay responsive
    if (mine !== run) return;
    const last = Math.min(first + 10 * COLS, POINTS);
    const start = performance.now();
    const part = capeCin(...columns(first, last), LEVELS);
    ms += performance.now() - start;
    cape.set(part.cape, first);
    cin.set(part.cin, first);
  }
  drawMap();
  $("status").textContent =
    `Your browser calculated ${whole(POINTS)} points in ${(ms / 1000).toFixed(2)} seconds.`;
}

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

function drawMap() {
  const scale = window.devicePixelRatio || 1;
  const w = canvas.width = Math.round(map.clientWidth * scale);
  const h = canvas.height = Math.round(map.clientHeight * scale);
  const g = canvas.getContext("2d");
  const colors = ["--land", "--c1", "--c2", "--c3", "--c4", "--c5"].map((c) => rgb(css(c)));
  const image = g.createImageData(w, h);
  for (let y = 0, at = 0; y < h; y++) {
    const r = y / (h - 1) * (ROWS - 1), r0 = Math.min(Math.floor(r), ROWS - 2), fr = r - r0;
    for (let x = 0; x < w; x++, at += 4) {
      const c = x / (w - 1) * (COLS - 1), c0 = Math.min(Math.floor(c), COLS - 2), fc = c - c0;
      const i = r0 * COLS + c0;
      const value = (cape[i] * (1 - fc) + cape[i + 1] * fc) * (1 - fr)
        + (cape[i + COLS] * (1 - fc) + cape[i + COLS + 1] * fc) * fr;
      let band = 0;
      while (value >= STEPS[band]) band++;
      image.data.set(colors[band], at);
      image.data[at + 3] = 255;
    }
  }
  g.putImageData(image, 0, 0);
  g.strokeStyle = css("--border");
  g.lineWidth = 0.9 * scale;
  g.lineJoin = "round";
  g.beginPath();
  for (const line of borders) {
    line.forEach(([lon, lat], i) => {
      const x = (lon - WEST) / STEP / (COLS - 1) * w, y = (NORTH - lat) / STEP / (ROWS - 1) * h;
      i ? g.lineTo(x, y) : g.moveTo(x, y);
    });
  }
  g.stroke();
}

const place = (i) => `${(NORTH - Math.floor(i / COLS) * STEP).toFixed(2)}°N, `
  + `${(-WEST - (i % COLS) * STEP).toFixed(2)}°W`;

const capeNote = (x) => x < 100 ? "Little or no storm energy" : x < 1000 ? "Weak"
  : x < 2500 ? "Moderate" : x < 4000 ? "Strong" : "Extreme";
const cinNote = (energy, x) => energy < 1 ? "No rising air to hold back"
  : x > -1 ? "Nothing holding air down" : x > -50 ? "A weak lid"
  : x > -200 ? "A lid that needs a push to break" : "A strong lid";

function showPoint() {
  const [p, t, td] = columns(selected, selected + 1);
  const answer = capeCin(p, t, td, LEVELS);
  const energy = answer.cape[0], lid = answer.cin[0];
  $("place").textContent = place(selected);
  $("cape").textContent = whole(energy);
  $("cape-note").textContent = capeNote(energy);
  $("cin").textContent = whole(lid);
  $("cin-note").textContent = cinNote(energy, lid);
  const row = Math.floor(selected / COLS), col = selected % COLS;
  $("marker").style.left = `${col / (COLS - 1) * 100}%`;
  $("marker").style.top = `${row / (ROWS - 1) * 100}%`;
  $("warmer-out").textContent = signed(+warmer.value);
  $("wetter-out").textContent = signed(+wetter.value);

  // Levels below the ground are missing.
  const levels = [...p.keys()].filter((i) => !Number.isNaN(p[i]))
    .map((i) => ({ p: p[i], t: t[i], td: td[i] }));
  const lifted = parcelPath(levels.map((l) => l.p), t[0], td[0]).path;
  $("rows").replaceChildren(...levels.map((l, i) => {
    const tr = document.createElement("tr");
    tr.append(...[l.p / 100, ...[l.t, l.td, lifted[i]].map((k) => k - 273.15)].map((x) => {
      const cell = document.createElement("td");
      cell.textContent = x.toFixed(1).replace("-", "−");
      return cell;
    }));
    return tr;
  }));
  drawChart(levels);
}

// A skew-T chart, from 1050 to 100 hPa.
function drawChart(levels) {
  const W = 440, H = 440, LEFT = 40, RIGHT = 8, TOP = 26, BOTTOM = 40;
  const LOW = 105000, HIGH = 10000, COLD = -40, HOT = 50, SKEW = 85;
  const up = (p) => Math.log(LOW / p) / Math.log(LOW / HIGH); // 0 at the bottom, 1 at the top
  const y = (p) => H - BOTTOM - up(p) * (H - TOP - BOTTOM);
  const x = (celsius, p) =>
    LEFT + (celsius + SKEW * up(p) - COLD) / (HOT - COLD) * (W - LEFT - RIGHT);
  const line = (points) => points.map(([k, p], i) =>
    `${i ? "L" : "M"}${x(k - 273.15, p).toFixed(1)} ${y(p).toFixed(1)}`).join("");

  // The same levels every 5 hPa, so the curves and the shading are smooth.
  const fine = [];
  for (let p = levels[0].p, k = 0; p >= HIGH; p -= 500) {
    while (k < levels.length - 2 && levels[k + 1].p > p) k++;
    const f = Math.log(levels[k].p / p) / Math.log(levels[k].p / levels[k + 1].p);
    fine.push({ p, air: levels[k].t + f * (levels[k + 1].t - levels[k].t) });
  }
  const { path, lcl } = parcelPath(fine.map((l) => l.p), levels[0].t, levels[0].td);
  const warm = fine.map((l, i) => i && path[i] > l.air && path[i - 1] > fine[i - 1].air
    ? line([[fine[i - 1].air, fine[i - 1].p], [path[i - 1], fine[i - 1].p],
      [path[i], l.p], [l.air, l.p]]) + "Z" : "").join("");

  let grid = "", labels = "";
  for (let c = -120; c <= HOT; c += 20) {
    grid += `M${x(c, LOW)} ${y(LOW)}L${x(c, HIGH)} ${y(HIGH)}`;
    if (c >= COLD) labels += `<text x="${x(c, LOW)}" y="${H - 24}" text-anchor="middle">${
      String(c).replace("-", "−")}</text>`;
  }
  for (const hpa of [1000, 850, 700, 500, 300, 200, 100]) {
    grid += `M${LEFT} ${y(hpa * 100)}H${W - RIGHT}`;
    labels += `<text x="${LEFT - 6}" y="${y(hpa * 100) + 4}" text-anchor="end">${hpa}</text>`;
  }
  const cloud = y(lcl.pressure);
  $("chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Temperature of the
      surrounding air, its dewpoint, and air lifted from the ground, by height. The numbers are in
      the table below.">
    <clipPath id="plot"><rect x="${LEFT}" y="${TOP}" width="${W - LEFT - RIGHT}"
      height="${H - TOP - BOTTOM}"/></clipPath>
    <g clip-path="url(#plot)">
      <path class="grid" d="${grid}"/>
      <path d="${warm}" fill="var(--parcel)" opacity="0.3"/>
      <path class="cloud" d="M${LEFT} ${cloud}H${W - RIGHT}"/>
      <path class="curve" stroke="var(--dew)" d="${line(levels.map((l) => [l.td, l.p]))}"/>
      <path class="curve" stroke="var(--ink)" d="${line(levels.map((l) => [l.t, l.p]))}"/>
      <path class="curve" stroke="var(--parcel)" d="${line(fine.map((l, i) => [path[i], l.p]))}"/>
    </g>
    ${labels}
    <text class="halo" x="${LEFT + 6}" y="${cloud - 6}">Cloud forms here</text>
    <text x="${(W + LEFT) / 2}" y="${H - 5}" text-anchor="middle">Temperature (°C)</text>
    <text x="0" y="12">Pressure (hPa), lower as you go up</text>
  </svg>`;
}

function pointAt(event) {
  const box = map.getBoundingClientRect();
  const to = (at, size, count) =>
    Math.max(0, Math.min(count - 1, Math.round(at / size * (count - 1))));
  return to(event.clientY - box.top, box.height, ROWS) * COLS
    + to(event.clientX - box.left, box.width, COLS);
}

function listen() {
  map.addEventListener("click", (event) => {
    selected = pointAt(event);
    showPoint();
  });
  map.addEventListener("pointermove", (event) => {
    if (event.pointerType === "touch") return;
    const i = pointAt(event), box = map.getBoundingClientRect();
    const x = event.clientX - box.left, y = event.clientY - box.top;
    tip.hidden = false;
    tip.textContent = `CAPE ${whole(cape[i])} J/kg`;
    tip.style.left = `${Math.min(x + 14, box.width - tip.offsetWidth)}px`;
    tip.style.top = `${y > 44 ? y - 40 : y + 18}px`;
  });
  map.addEventListener("pointerleave", () => { tip.hidden = true; });
  map.addEventListener("keydown", (event) => {
    const row = Math.floor(selected / COLS), col = selected % COLS;
    const [dr, dc] = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1],
      ArrowRight: [0, 1] }[event.key] ?? [];
    if (dr === undefined) return;
    event.preventDefault();
    selected = Math.max(0, Math.min(ROWS - 1, row + dr)) * COLS
      + Math.max(0, Math.min(COLS - 1, col + dc));
    showPoint();
    $("status").textContent = `${place(selected)}: CAPE ${whole(cape[selected])} J/kg`;
  });
  // The chart follows the slider. The whole map waits until it is let go.
  for (const slider of [warmer, wetter]) {
    slider.addEventListener("input", showPoint);
    slider.addEventListener("change", calculateMap);
  }
  $("reset").addEventListener("click", () => {
    warmer.value = wetter.value = 0;
    showPoint();
    calculateMap();
  });
  new ResizeObserver(drawMap).observe(map);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawMap);
}

$("legend").innerHTML = ["Under 100", "100", "500", "1,000", "2,500", "4,000+"].map((text, i) =>
  `<li><i style="background:var(--${i ? `c${i}` : "land"})"></i>${text}</li>`).join("");

try {
  await load();
  warmer.value = wetter.value = 0; // some browsers keep old slider positions on reload
  showPoint();
  await calculateMap();
  $("controls").disabled = false;
  listen();
} catch (error) {
  console.error(error);
  $("status").textContent = "The map could not load. Try refreshing the page.";
}
