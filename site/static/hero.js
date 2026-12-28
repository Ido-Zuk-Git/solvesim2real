// The home page hero, "the shared grasp": a sampled robot gripper and its solid twin reach for the same brass cube.
// Data: the inline #hero-data JSON ({benchmarks: [{name, n, sent, merged}]}, written by build.py with the same counting as
// the Benchmarks table: a PR once per URL; closed without merging = sent).  Sent PRs bring the sampled hand closer and gild
// its fingertips; merges spread solid metal toward the wrist.  Runs only while the figure is on screen and the tab is
// visible, with a still pose under prefers-reduced-motion. Visitors steer both hands and pass the cube between them with the
// corresponding mouse button or a tap on that half of the panel (see "Play" below). The hint fades after interaction.
(() => {
  const byId = (id) => document.getElementById(id);
  const panel = byId("grasp");
  const svg = panel.querySelector(".scene");
  const data = JSON.parse(byId("hero-data").textContent).benchmarks;
  const total = data.reduce((sum, b) => sum + b.n, 0);
  const format = (n) => n.toLocaleString("en-US");
  const count = (n, word) => format(n) + " " + word + (n === 1 ? "" : "s");
  const tau = 2 * Math.PI;
  const fix = (n) => Number(n.toFixed(2));
  let seed = 4917;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  // One set of machined faces supplies both the solid casting and its sampled twin.
  const stock = [];
  const samples = [];
  const cutEdges = [];
  const swatches = ["#789e8e", "#9dbfae", "#bad9bf", "#e0e7c6"];
  // Tile the scanner returns so the renderer can reuse them across every face.
  const returns = swatches.map(() => []);
  for (let row = 0; row < 16; row++) {
    for (let col = 0; col < 16; col++) {
      if (random() < 0.15) continue;
      const x = ((col + 0.2 + random() * 0.4) * 54) / 16,
        y = ((row + 0.2 + random() * 0.35) * 51) / 16;
      const band = Math.min(3, Math.floor(random() * random() * 5));
      returns[band].push("M" + fix(x) + " " + fix(y) + "h.22");
    }
  }
  byId("g-returns").innerHTML = returns.map((d, i) => stipple(d.join(""), swatches[i], 1 + i * 0.17, 1)).join("");
  const face = (points, finish) => {
    const outline = points.map((p) => p.join(",")).join(" ");
    cutEdges.push('<polygon points="' + outline + '"/>');
    stock.push(
      '<polygon points="' +
        outline +
        '" fill="url(#g-' +
        finish +
        ')" stroke="#2d3b32" stroke-width=".85" stroke-linejoin="round"/>',
    );
    samples.push(
      '<polygon points="' +
        outline +
        '" fill="#1c3029" fill-opacity=".85" stroke="#98b9a4" stroke-opacity=".58" stroke-width=".65"/>',
    );
    const opacity = { rubber: 0.54, bright: 1, metal: 0.84, edge: 0.72 }[finish];
    samples.push('<polygon points="' + outline + '" fill="url(#g-returns)" opacity="' + opacity + '"/>');
  };

  // The near face is drawn last so it naturally occludes the return walls.
  function casting(points, depth = 10, finish = "metal") {
    const back = points.map(([x, y]) => [x - depth * 0.65, y - depth]);
    face(back, "edge");
    for (let i = 0; i < points.length; i++) {
      const j = (i + 1) % points.length;
      const [ax, ay] = points[i],
        [bx, by] = points[j];
      if ((bx - ax) * depth - (by - ay) * depth * 0.65 > 0) {
        face([back[i], back[j], points[j], points[i]], by - ay > 14 ? "edge" : "bright");
      }
    }
    face(points, finish);
  }
  function stroke(d, ink, width, sampled = false) {
    stock.push(
      '<path d="' +
        d +
        '" fill="none" stroke="' +
        ink +
        '" stroke-width="' +
        width +
        '" stroke-linecap="round" stroke-linejoin="round"/>',
    );
    if (sampled) samples.push('<path d="' + d + '" fill="none" stroke="#b4d4b9" stroke-width=".8" opacity=".64"/>');
  }
  function disc(x, y, r, fill, edge = "#485c50") {
    stock.push(
      '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + fill + '" stroke="' + edge + '" stroke-width=".9"/>',
    );
    if (r > 4)
      samples.push('<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="#21362d" stroke="#91b39e" stroke-width=".9"/>');
  }
  function bolt(x, y, r = 3) {
    disc(x, y, r, "#53665c", "#d5ddcb");
    stroke("M" + (x - r * 0.37) + " " + (y + r * 0.37) + "l" + r * 0.74 + " " + -r * 0.74, "#1b2b24", 1.2);
  }
  function pivot(x, y, r) {
    disc(x, y, r, "url(#g-rubber)");
    disc(x - 1, y - 1, r * 0.84, "url(#g-bearing)", "#dbe1cc");
    disc(x - 1, y - 1, r * 0.61, "none", "#819283");
    disc(x - 1, y - 1, r * 0.33, "url(#g-edge)");
    for (let i = 0; i < 6; i++) {
      const a = (i * tau) / 6 + 0.2;
      bolt(x - 1 + Math.cos(a) * r * 0.69, y - 1 + Math.sin(a) * r * 0.69, 1.8);
    }
  }

  // From proximal link to replaceable jaw pads, in painter's order.
  function startPart(name) {
    stock.push('<g id="g-' + name + '">');
    samples.push('<g id="g-cloud-' + name + '">');
    cutEdges.push('<g id="g-cut-' + name + '">');
  }
  function endPart() {
    for (const layer of [stock, samples, cutEdges]) layer.push("</g>");
  }
  startPart("arm");
  casting(
    [
      [-900, -88],
      [-650, -106],
      [-420, -24],
      [-376, 15],
      [-392, 55],
      [-453, 53],
      [-661, -15],
      [-900, -8],
    ],
    19,
  );
  stroke("M-885 -58 Q-685 -94 -583 -44 L-440 9", "#586d60", 7, true);
  casting(
    [
      [-463, 10],
      [-432, -7],
      [-248, -47],
      [-221, -33],
      [-222, 11],
      [-407, 74],
      [-447, 66],
      [-465, 44],
    ],
    18,
  );
  casting(
    [
      [-413, 9],
      [-270, -25],
      [-256, -21],
      [-260, -13],
      [-408, 31],
      [-423, 26],
    ],
    4,
    "rubber",
  );
  stroke("M-401 14 -276 -17", "#96a99b", 2, true);
  stroke("M-410 48 -261 1", "#738779", 2, true);
  pivot(-430, 32, 39);
  pivot(-249, -8, 32);
  casting(
    [
      [-240, -33],
      [-211, -35],
      [-196, -22],
      [-196, 21],
      [-216, 31],
      [-239, 23],
    ],
    8,
    "rubber",
  );
  for (let i = 0; i < 5; i++) {
    const x = -231 + i * 5.2;
    stroke("M" + x + " -31 q-6 24 0 55", "#798b7f", 2.2, true);
  }
  casting(
    [
      [-209, -48],
      [-194, -62],
      [-135, -62],
      [-116, -49],
      [-114, 44],
      [-128, 60],
      [-190, 60],
      [-207, 43],
    ],
    15,
  );
  casting(
    [
      [-142, -52],
      [-125, -52],
      [-117, -44],
      [-117, 43],
      [-124, 50],
      [-142, 50],
    ],
    4,
    "rubber",
  );
  stroke("M-135 -46v88", "#819287", 2, true);
  for (let i = 0; i < 5; i++) {
    const y = -16 + i * 6.2;
    stroke("M-194 " + y + "h27", "#6c7e73", 2.7, true);
  }
  for (const x of [-192, -152]) for (const y of [-45, 42]) bolt(x, y, 3.4);
  endPart();
  // Parallel jaws share the same section, including the inset rail and pad screws.
  for (const side of [-1, 1]) {
    startPart(side < 0 ? "jaw-upper" : "jaw-lower");
    const mirror = (pts) => {
      const p = pts.map(([x, y]) => [x, side * y]);
      return side < 0 ? p.reverse() : p;
    };
    casting(
      mirror([
        [-132, 28],
        [-108, 28],
        [-103, 35],
        [-103, 57],
        [-132, 57],
      ]),
      7,
      "edge",
    );
    casting(
      mirror([
        [-116, 37],
        [-81, 37],
        [-52, 28],
        [-17, 25],
        [-11, 28],
        [-22, 36],
        [-49, 40],
        [-78, 56],
        [-112, 56],
        [-119, 50],
      ]),
      9,
    );
    stroke("M-106 " + side * 47 + "h22l30 " + -side * 14 + " 24 " + -side * 4, "#75887c", 2, true);
    casting(
      mirror([
        [-35, 18],
        [-8, 18],
        [-4, 21],
        [-6, 27],
        [-29, 30],
        [-36, 27],
      ]),
      4,
      "rubber",
    );
    for (let i = 0; i < 5; i++) {
      const x = -29 + i * 4;
      stroke("M" + x + " " + side * (22 - i * 0.48) + "l1 " + side * 4, "#89948a", 1.2);
    }
    bolt(-106, side * 46, 2.4);
    endPart();
  }
  byId("g-stock").innerHTML = stock.join("");
  byId("g-cloud").innerHTML = samples.join("");
  byId("g-cut").innerHTML = cutEdges.join("");

  // Light grain and airborne samples are generated once. Only groups move per frame.
  function dots(count, point) {
    const d = [];
    for (let i = 0; i < count; i++) {
      const [x, y] = point(i);
      d.push("M" + fix(x) + " " + fix(y) + "h.12");
    }
    return d.join("");
  }
  function stipple(d, color, width, opacity) {
    return (
      '<path d="' +
      d +
      '" fill="none" stroke="' +
      color +
      '" stroke-width="' +
      width +
      '" stroke-linecap="round" opacity="' +
      opacity +
      '"/>'
    );
  }
  byId("g-grain").innerHTML =
    stipple(
      dots(445, () => [random() * 117, random() * 107]),
      "#bed0c0",
      0.68,
      0.43,
    ) +
    stipple(
      dots(440, () => [random() * 117, random() * 107]),
      "#06100a",
      0.85,
      0.72,
    );
  const dust = [];
  for (let k = 0; k < 4; k++) {
    dust.push(
      stipple(
        dots(Math.min(850, Math.ceil(total / 4)), () => [(random() - 0.52) * 1440, (random() - 0.5) * 600]),
        k === 3 ? "#d1c49d" : "#bfd4c6",
        0.64 + k * 0.29,
        0.15 + k * 0.035,
      ),
    );
  }
  byId("g-dust").innerHTML = dust.join("");
  const tracks = [],
    arrivals = [];
  for (let i = 0; i < 16; i++) {
    const spread = (i - 7.5) / 7.5;
    const x = -535 - random() * 126,
      y = spread * (128 + random() * 42) + 26;
    const d =
      "M" +
      x +
      " " +
      y +
      " C-396 " +
      (y + spread * 80) +
      " -235 " +
      (-spread * 101 + 55) +
      " -138 " +
      (spread * 44 + 31) +
      " S-52 " +
      (spread * 22 + 8) +
      " -13 " +
      spread * 11;
    tracks.push(
      '<path d="' +
        d +
        '" stroke="' +
        (i % 4 === 0 ? "#e6c66f" : "#aacbb5") +
        '" stroke-width=".9" stroke-dasharray=".7 ' +
        (3 + random() * 5) +
        '" opacity="' +
        (0.12 + random() * 0.24) +
        '"/>',
    );
    arrivals.push(
      '<path d="' +
        d +
        '" pathLength="100" stroke="' +
        (i % 4 === 0 ? "#ffda75" : "#d6e4c8") +
        '" stroke-width="' +
        (1 + random() * 0.65) +
        '" stroke-dasharray=".26 99.74" stroke-dashoffset="' +
        -random() * 100 +
        '"/>',
    );
  }
  const trailGroup = byId("g-trails"),
    incoming = byId("g-arrivals");
  [trailGroup, incoming].forEach((g) => {
    g.setAttribute("fill", "none");
    g.setAttribute("stroke-linecap", "round");
  });
  trailGroup.innerHTML = tracks.join("");
  incoming.innerHTML = arrivals.join("");
  const travelers = Array.from(incoming.children, (el, i) => ({
    el,
    phase: Number(el.getAttribute("stroke-dashoffset")),
    speed: 3.3 + (i % 6) * 0.45,
  }));

  // A chamfered calibration weight. Affine face coordinates keep the tooling marks
  // and the three recessed bores in the same perspective as the metal.
  const cube = byId("g-cube");
  const outline = [
    [-25, -15],
    [-2, -28],
    [26, -16],
    [27, -12],
    [26, 15],
    [3, 29],
    [-1, 29],
    [-25, 17],
    [-27, 13],
    [-27, -12],
  ];
  cube.innerHTML =
    '<path d="M' +
    outline.map((p) => p.join(" ")).join(" ") +
    'Z" fill="#c79d42" stroke="#ffe194" stroke-width="1.1"/>' +
    '<g transform="matrix(.94 .43 0 1 -25 -12)"><rect width="28" height="28" rx="1.4" fill="url(#g-brass)"/><circle cx="14" cy="14" r="5.2" fill="#ad8131" stroke="#ffe9a0"/><circle cx="14" cy="14" r="3.6" fill="#795d2b"/><path d="M3 23h7m-7 2h4" stroke="#b48a32" stroke-width=".7"/></g>' +
    '<g transform="matrix(.84 -.48 0 1 2 1)"><rect width="28" height="26" rx="1.3" fill="url(#g-cube-side)"/><circle cx="14" cy="13" r="4.7" fill="#6d5029" stroke="#cfaa50"/></g>' +
    '<g transform="matrix(.9 .415 -.82 .465 -2 -26)"><rect width="28" height="27" rx="1.5" fill="url(#g-cube-top)"/><circle cx="14" cy="13" r="4.8" fill="#ae8634" stroke="#fff1b2"/><path d="M10 14q4-5 8 .2" fill="none" stroke="#7d6534"/></g>' +
    '<path d="m-25 -12 26 12 24-14M1 0v26" fill="none" stroke="#fff1b6" stroke-width="1.25"/>';

  const left = byId("g-left"),
    right = byId("g-right"),
    world = byId("g-world");
  const front = byId("g-front"),
    weld = byId("g-weld");
  // Mask regions follow each part's bounding box. The gradients stay in hand coordinates.
  // Padded x extents include the rear faces and gold strokes. Jaws move only along y.
  function layers(id, min, max) {
    const part = byId(id);
    return { min, max, metal: part.querySelector(".solid"), gold: part.querySelector(".contact") };
  }
  const finishes = [layers("g-sim-arm", -915, -111), layers("g-sim-upper", -140, -1), layers("g-sim-lower", -140, -1)];
  const dustLayer = byId("g-dust"),
    glow = byId("g-glow");
  const hint = panel.querySelector(".hint");
  let previousEdge = null,
    previousGold = false;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const review = byId("grasp-review");
  let time = 0,
    previous = null,
    frame = 0,
    visible = false;
  let wantedSent = 0,
    wantedMerged = 0,
    sent = 0,
    merged = 0;
  let px = 0,
    py = 0,
    aimX = 0,
    aimY = 0,
    approach = 1;
  let width = 0,
    height = 0,
    scale = 1;
  // Play: each mouse button (or tap on that side) toggles one hand. A close can miss, pick up a
  // floating cube or join the other grip. Only opening releases a grip. Both hands reach along
  // the same moving axis, with the twin's loose spring fading out as its pads seat on the brass.
  const real = { x: 0, y: 0, vx: 0, vy: 0 },
    twin = { x: 0, y: 0, vx: 0, vy: 0 };
  const weight = { x: 0, y: 0, angle: -11 };
  let center = { x: 0, y: 0, angle: -14 },
    pickup = null;
  const cubeScale = 0.85,
    openHalf = 44,
    emptyHalf = 0.5,
    reachMs = 200,
    reachRadius = 120;
  // The tips stop four units short of the centre on each side. The innermost corners of
  // the flat lips are at (-8,-18) on the upper front and (-10.6,14) on the lower back.
  // Intersect each lip with its own sloping brass edge, allowing for both outline strokes.
  function jawStop(x, a, b) {
    const [ax, ay] = outline[a],
      [bx, by] = outline[b];
    const slope = (by - ay) / (bx - ax);
    return Math.abs(ay * cubeScale + (x - ax * cubeScale) * slope) + (0.55 * cubeScale + 0.425) * Math.hypot(1, slope);
  }
  function hand(group, id, top, bottom) {
    return {
      group,
      upper: byId(id + "-upper"),
      lower: byId(id + "-lower"),
      top,
      bottom,
      closed: false,
      holding: false,
      grip: 0,
      empty: 0,
      motion: null,
    };
  }
  const sim = hand(left, "g-sim", jawStop(-8, 0, 1), jawStop(-10.6, 6, 7));
  const solid = hand(right, "g-real", jawStop(8, 1, 2), jawStop(10.6, 4, 5));
  const held = () => sim.holding || solid.holding;
  let goalX = 0,
    goalY = 0,
    steering = false,
    lastInput = 0,
    holdFor = 0,
    limitX = 0,
    limitUp = 0,
    limitDown = 0,
    moved = 0,
    lastX = null,
    lastY = null;
  let touchStart = null,
    suppressClick = false;
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  // Skip DOM writes whose value did not change (most transforms while the scene is idle).
  const put = (el, name, value) => {
    const key = "_g_" + name;
    if (el[key] !== value) {
      el[key] = value;
      el.setAttribute(name, value);
    }
  };
  function select(later) {
    let s = 0,
      m = 0;
    for (const benchmark of data) {
      s += later ? Math.round(benchmark.n * 0.12) : benchmark.sent;
      m += later ? Math.round(benchmark.n * 0.064) : benchmark.merged;
    }
    wantedSent = Math.sqrt(Math.min(1, s / Math.max(1, total)));
    wantedMerged = Math.sqrt(Math.min(1, m / Math.max(1, total)));
    const status = format(s) + (s === 1 ? " fix" : " fixes") + " sent upstream";
    byId("g-sent").textContent = status;
    byId("g-scope").textContent = count(total, "case") + " · " + count(data.length, "benchmark");
    panel.setAttribute(
      "aria-label",
      "A sampled robot gripper and its solid twin reach for the same brass cube. " +
        (later ? "Later preview. " : "") +
        status +
        ", " +
        format(m) +
        " merged across " +
        count(total, "case") +
        " in " +
        count(data.length, "benchmark") +
        ".",
    );
    review?.querySelectorAll("[data-state]").forEach((b) => {
      b.setAttribute("aria-pressed", String((b.dataset.state === "later") === later));
    });
    if (reduced.matches || !visible || document.hidden) settle();
    draw();
  }
  function settle() {
    sent = wantedSent;
    merged = wantedMerged;
    approach = 1;
    px = 0;
    py = 0;
    Object.assign(real, { x: 0, y: 0, vx: 0, vy: 0 });
    Object.assign(twin, real);
    pickup = null;
    for (const h of [sim, solid]) {
      h.motion = null;
      h.grip = Number(h.holding);
      h.empty = Number(h.closed && !h.holding);
    }
  }
  function resize() {
    const rect = svg.getBoundingClientRect();
    width = rect.width;
    height = rect.height;
    if (!width || !height) return;
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    for (const id of ["g-backdrop", "g-film", "g-bottom"]) {
      byId(id).setAttribute("width", width);
      byId(id).setAttribute("height", height);
    }
    // Keep the fingers and cube large enough to read. Wider frames reveal the elbows.
    scale = Math.max(width / 1290, Math.min(height / 405, 0.61 + width / 2850));
    // At -19 degrees the arm ends project 853 units left and 822 right. At most
    // 654 and 636 units of that span the panel, leaving room for travel and parallax.
    limitX = Math.min((width * 0.25) / scale, 170);
    limitUp = (height * 0.13) / scale;
    limitDown = (height * 0.2) / scale;
    goalX = clamp(goalX, -limitX, limitX);
    goalY = clamp(goalY, -limitUp, limitDown);
    weight.x = clamp(weight.x, -limitX, limitX);
    weight.y = clamp(weight.y, -limitUp, limitDown);
    draw();
  }
  function smooth(t) {
    const u = clamp(t, 0, 1);
    return u * u * (3 - 2 * u);
  }
  const mix = (a, b, u) => a + (b - a) * u;
  function blend(a, b, u) {
    return { x: mix(a.x, b.x, u), y: mix(a.y, b.y, u), angle: mix(a.angle, b.angle, u) };
  }
  function pose(home, now) {
    center = home;
    if (pickup) {
      // Reach the floating cube first, then carry it back to the steering point.
      // Joining or leaving an existing grip never restarts this movement.
      const elapsed = now - pickup.start;
      if (elapsed < reachMs) center = blend(pickup.from, pickup.at, smooth(elapsed / reachMs));
      else {
        const carry = smooth((elapsed - reachMs) / 150);
        center = blend(pickup.at, home, carry);
        if (carry === 1) pickup = null;
      }
    }
    center.x = clamp(center.x, -limitX, limitX);
    center.y = clamp(center.y, -limitUp, limitDown);
    if (held() && (!pickup || now - pickup.start >= reachMs)) Object.assign(weight, center);
  }
  function drawHand(h, back, lag, now) {
    if (h.motion) {
      const u = smooth((now - h.motion.start) / h.motion.duration);
      h.grip = mix(h.motion.grip, Number(h.holding), u);
      h.empty = mix(h.motion.empty, Number(h.closed && !h.holding), u);
      if (u === 1) h.motion = null;
    }
    // All offsets are in the cube's frame. With both hands seated the only difference
    // between their transforms is the reflection, regardless of pointer velocity.
    // A miss advances just a little, leaving room for the other hand to bring the cube in.
    const x = back * (1 - h.grip) - 6 * h.empty,
      y = lag * (1 - h.grip);
    put(
      h.group,
      "transform",
      "translate(" +
        fix(center.x) +
        " " +
        fix(center.y) +
        ") rotate(" +
        fix(center.angle) +
        ")" +
        (h === solid ? " scale(-1 1)" : "") +
        " translate(" +
        fix(-x) +
        " " +
        fix(y) +
        ")",
    );
    const gap = (stop) => openHalf + (stop - openHalf) * h.grip + (emptyHalf - openHalf) * h.empty;
    put(h.upper, "transform", "translate(0 " + fix(18 - gap(h.top)) + ")");
    put(h.lower, "transform", "translate(0 " + fix(gap(h.bottom) - 14) + ")");
    if (h === sim) {
      const a = (center.angle * tau) / 360,
        c = Math.cos(a),
        s = Math.sin(a);
      const stream = "translate(" + fix(center.x - x * c - y * s) + " " + fix(center.y - x * s + y * c) + ")";
      put(trailGroup, "transform", stream);
      put(incoming, "transform", stream);
    }
  }
  function draw(now = performance.now()) {
    if (!width || !height) return;
    const still = reduced.matches,
      t = still ? 2 : time;
    const breath = Math.sin(t * 0.61),
      sway = Math.sin(t * 0.29 + 0.8);
    const alignment = 0.55 * sent + 0.45 * merged;
    put(
      world,
      "transform",
      "translate(" + fix(width * 0.507 + px * 2.7) + " " + fix(height * 0.433 + py * 2.4) + ") scale(" + scale + ")",
    );
    pose({ x: real.x + breath * 1.15, y: real.y + sway * 1.5, angle: -14 + breath * 1.2 - clamp(real.y * 0.035, -3, 3) }, now);
    const gap = (1 - alignment) * (24 + breath * 4) + (1 - approach) * 54;
    const lead = clamp(twin.x - real.x, -45, gap),
      lag = clamp(twin.y - real.y, -20, 20);
    drawHand(sim, 26 + gap - lead, lag, now);
    drawHand(solid, 28, 0, now);
    put(glow, "transform", "translate(" + fix(weight.x) + " " + fix(weight.y) + ")");
    put(
      cube,
      "transform",
      "translate(" + fix(weight.x) + " " + fix(weight.y) + ") rotate(" + fix(weight.angle) + ") scale(" + cubeScale + ")",
    );
    // Submitted fixes reveal the contact surface. Merges carry it up the wrist.
    const firstFix = Math.min(1, sent * Math.sqrt(Math.max(1, total)));
    const edge = fix(-28 + firstFix * 36 + sent * 225 + merged * 560);
    const showGold = sent > 0;
    if (edge !== previousEdge || showGold !== previousGold) {
      const start = -edge - 16,
        end = -edge + 22,
        goldStart = -edge - 17,
        goldEnd = -edge + 13;
      front.setAttribute("x1", start);
      front.setAttribute("x2", end);
      weld.setAttribute("x1", goldStart);
      weld.setAttribute("x2", goldEnd);
      for (const { min, max, metal, gold } of finishes) {
        put(metal, "display", start < max ? "inline" : "none");
        put(metal, "mask", end <= min ? "none" : "url(#g-solid-mask)");
        put(gold, "display", showGold && goldStart < max && goldEnd > min ? "inline" : "none");
      }
      previousEdge = edge;
      previousGold = showGold;
    }
    put(
      dustLayer,
      "transform",
      "translate(" + fix(4 * Math.sin(t * 0.17) - px * 4) + " " + fix(3 * Math.cos(t * 0.19) - py * 3) + ")",
    );
    travelers.forEach(({ el, phase, speed }) => {
      const position = ((t * speed - phase) % 100) / 100;
      put(el, "stroke-dashoffset", fix(-position * 100));
      const endFade = Math.min(1, position * 12, (1 - position) * 12);
      put(el, "opacity", fix(endFade * endFade * (3 - 2 * endFade)));
    });
  }
  function spring(body, x, y, stiffness, damping, h) {
    body.vx += (stiffness * stiffness * (x - body.x) - 2 * damping * stiffness * body.vx) * h;
    body.vy += (stiffness * stiffness * (y - body.y) - 2 * damping * stiffness * body.vy) * h;
    body.x += body.vx * h;
    body.y += body.vy * h;
  }
  function tick(now) {
    frame = 0;
    if (!visible || document.hidden || reduced.matches) return;
    const dt = previous === null ? 0 : Math.min((now - previous) / 1000, 0.064);
    previous = now;
    time += dt;
    const ease = 1 - Math.exp(-4 * dt);
    sent += (wantedSent - sent) * ease;
    merged += (wantedMerged - merged) * ease;
    approach += (1 - approach) * (1 - Math.exp(-1.45 * dt));
    // A few idle seconds, or the pointer leaving, returns the real hand to its resting place.
    if (steering && now - lastInput > holdFor) {
      steering = false;
      aimX = 0;
      aimY = 0;
    }
    px += (aimX - px) * ease;
    py += (aimY - py) * ease;
    const alignment = Math.min(1, 0.55 * sent + 0.45 * merged);
    const gx = steering ? goalX : 0,
      gy = steering ? goalY : 0;
    for (let rest = dt; rest > 0; rest -= 1 / 120) {
      const h = Math.min(1 / 120, rest);
      spring(real, gx, gy, 11, 1, h);
      spring(twin, real.x, real.y, 11 * (0.3 + 0.7 * alignment), 0.32 + 0.68 * alignment, h);
    }
    if (!held()) {
      // Drift from the release point. Keep the idle orbit within reach of a pointer near the middle.
      const drift = 1 - Math.exp(-0.8 * dt),
        bob = Math.sin(time * 0.47);
      weight.x += (32 * Math.sin(time * 0.29) - weight.x) * drift;
      weight.y += ((bob < 0 ? limitUp : limitDown) * 0.42 * bob - weight.y) * drift;
      weight.angle += (-11 + Math.sin(time * 0.52) * 3 - weight.angle) * ease;
    }
    draw(now);
    frame = requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);
    frame = 0;
    previous = null;
    panel.classList.toggle("live", !reduced.matches);
    if (hint) hint.hidden = reduced.matches;
    if (reduced.matches) {
      steering = false;
      aimX = 0;
      aimY = 0;
      settle();
      draw();
    } else if (visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  review?.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    if (button.id === "g-replay") {
      time = 0;
      approach = reduced.matches ? 1 : 0;
      previous = null;
      draw();
    } else select(button.dataset.state === "later");
  });
  function found() {
    hint?.classList.add("gone");
  }
  function follow(e) {
    const r = svg.getBoundingClientRect();
    aimX = ((e.clientX - r.left) / r.width) * 2 - 1;
    aimY = ((e.clientY - r.top) / r.height) * 2 - 1;
    // Soft limits: the hand tracks the pointer near the middle and eases to a stop toward the edges.
    const soft = (v, l) => (l > 0 ? l * Math.tanh(v / l) : 0);
    goalX = soft((e.clientX - r.left - width * 0.507) / scale, limitX);
    const dy = (e.clientY - r.top - height * 0.433) / scale;
    goalY = soft(dy, dy < 0 ? limitUp : limitDown);
    if (lastX !== null) moved += Math.hypot(e.clientX - lastX, e.clientY - lastY);
    lastX = e.clientX;
    lastY = e.clientY;
    if (moved > 40) found();
    steering = true;
    lastInput = performance.now();
  }
  function toggle(h) {
    if (reduced.matches) return;
    const now = performance.now();
    // Retarget from the last drawn pose, even if the previous click is still animating.
    const carrying = held();
    h.closed = !h.closed;
    h.holding = h.closed && (carrying || Math.hypot(weight.x - center.x, weight.y - center.y) <= reachRadius);
    const pickingUp = h.holding && !carrying;
    if (pickingUp) pickup = { start: now, from: center, at: { ...weight } };
    h.motion = { start: now, grip: h.grip, empty: h.empty, duration: pickingUp ? reachMs : 280 };
    panel.dataset.left = sim.closed ? "closed" : "open";
    panel.dataset.right = solid.closed ? "closed" : "open";
    panel.dataset.held = sim.holding ? (solid.holding ? "both" : "left") : solid.holding ? "right" : "none";
    draw(now);
    found();
  }
  // Mouse and pen hover to steer. Handle taps on release and ignore the ensuing synthetic click.
  // Vertical swipes scroll the page via touch-action: pan-y, which cancels the pointer.
  panel.addEventListener("pointermove", (e) => {
    if (reduced.matches) return;
    if (e.pointerType === "touch") {
      if (!touchStart || !e.isPrimary) return;
      if (!touchStart.on) {
        const dx = Math.abs(e.clientX - touchStart.x),
          dy = Math.abs(e.clientY - touchStart.y);
        if (Math.max(dx, dy) >= 8) suppressClick = true;
        if (dx < 8 || dx < dy) return;
        touchStart.on = true;
        lastX = null;
        holdFor = Infinity;
      }
    } else holdFor = 3500;
    follow(e);
  });
  panel.addEventListener("pointerdown", (e) => {
    if (e.button === 1) e.preventDefault();
    if (!e.isPrimary) {
      suppressClick = true;
      return;
    }
    suppressClick = false;
    if (e.pointerType === "touch") touchStart = { x: e.clientX, y: e.clientY, start: performance.now(), on: false };
  });
  function letGo(e) {
    if (e.pointerType !== "touch" || !e.isPrimary) return;
    if (
      touchStart &&
      !suppressClick &&
      e.type === "pointerup" &&
      performance.now() - touchStart.start < 450 &&
      Math.max(Math.abs(e.clientX - touchStart.x), Math.abs(e.clientY - touchStart.y)) < 8
    ) {
      const r = panel.getBoundingClientRect();
      toggle(touchStart.x < r.left + r.width / 2 ? sim : solid);
    }
    touchStart = null;
    suppressClick = true;
    if (steering) {
      holdFor = 1200;
      lastInput = performance.now();
    }
  }
  panel.addEventListener("pointerup", letGo);
  panel.addEventListener("pointercancel", letGo);
  panel.addEventListener("pointerleave", (e) => {
    if (e.pointerType !== "touch") {
      steering = false;
      aimX = 0;
      aimY = 0;
      lastX = null;
    }
  });
  panel.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    if (touchStart) suppressClick = true;
  });
  panel.addEventListener("click", (e) => {
    if (!suppressClick && e.button === 0) toggle(sim);
  });
  panel.addEventListener("auxclick", (e) => {
    if (!suppressClick && e.button === 2) toggle(solid);
  });
  reduced.addEventListener("change", sync);
  document.addEventListener("visibilitychange", sync);
  if (hint)
    hint.textContent = matchMedia("(pointer: coarse)").matches
      ? "tap left or right · drag to steer"
      : "left click: left hand · right click: right hand";
  select(false);
  resize();
  // select() settles the pose while the figure is not yet visible; start from the open approach instead, so the
  // first view plays it (Replay's starting point).  Reduced motion keeps the settled still pose.
  if (!reduced.matches) {
    approach = 0;
    sent = 0;
    merged = 0;
    draw();
  }
  panel.classList.toggle("live", !reduced.matches);
  if (hint) hint.hidden = reduced.matches;
  new ResizeObserver(resize).observe(svg);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) hint?.classList.add("on");
    sync();
  }).observe(panel);
})();
