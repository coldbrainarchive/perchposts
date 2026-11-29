# builds flight.html: top-down birds split into body + wings, flapping / gliding / folding over moving map ground
import json, io, base64, sys
from PIL import Image
S = sys.argv[1]; CATS = sys.argv[2].split("|")
SP = json.load(open("species/raw/gen_refs/wings/split.json")); B = {b["cat"]: b for b in json.load(open("species/raw/gen_refs/birds.json"))}
import re; slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
names = {slug(k): v["name"] for k, v in B.items()}
def png(im):
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
birds = []
for c in CATS:
    o = SP[c]; W, H = o["size"]; k = 300 / max(W, H)   # the whole bird fits 300 px
    bd = {"name": names.get(c, c), "w": W * k, "h": H * k}
    for part in ("body", "wingL", "wingR"):
        if part not in o: continue
        im = Image.open(f"species/raw/gen_refs/wings/{c}/{part}.png"); im = im.resize((max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k))), Image.LANCZOS)
        p = {"src": png(im), "x": o[part]["x"] * k, "y": o[part]["y"] * k}
        if "pivot" in o[part]: p["pivot"] = [o[part]["pivot"][0] * k, o[part]["pivot"][1] * k]; p["tip"] = [o[part]["tip"][0] * k, o[part]["tip"][1] * k]
        bd[part] = p
    RT = json.load(open("species/raw/gen_refs/wing_roots.json"))[c]
    full = Image.open(f"species/raw/gen_refs/cut/{c}__top.png").convert("RGBA"); FW, FH = full.size
    import numpy as np
    A = np.asarray(full)[..., 3] > 40; ys, xs = np.nonzero(A); m = {}
    for sd, f, bk in ((-1, "left_front", "left_back"), (1, "right_front", "right_back")):
        fx, fy = RT[f]["x"] * FW, RT[f]["y"] * FH; bx_, by_ = RT[bk]["x"] * FW, RT[bk]["y"] * FH; cx_ = (xs.min() + xs.max()) / 2
        ty_ = RT.get("tail_tip", {}).get("y", 1) * FH   # wing tip = furthest WING pixel: out past the armpit, not back on the tail
        sel = ((xs - fx) * sd > 0) & (ys <= by_ + (ty_ - by_) * .15); d2 = (xs[sel] - fx) ** 2 + (ys[sel] - fy) ** 2; i = int(np.argmax(d2))
        m[f] = [fx, fy]; m[bk] = [RT[bk]["x"] * FW, RT[bk]["y"] * FH]; m["tip" + ("L" if sd < 0 else "R")] = [float(xs[sel][i]), float(ys[sel][i])]
    # tail fan: half-width of the tail near its end (the run of bird pixels through the centre line), and the centre line itself
    cxm = (xs.min() + xs.max()) / 2; ty = RT.get("tail_tip", {}).get("y", 1) * FH; by = (m["left_back"][1] + m["right_back"][1]) / 2; th = []
    for yy in range(int(by + (ty - by) * .6), int(ty)):
        r = A[min(yy, FH - 1)]; x = int(cxm)
        if not r[x]: continue
        l = x; g = x
        while l > 0 and r[l - 1]: l -= 1
        while g < FW - 1 and r[g + 1]: g += 1
        th.append((g - l) / 2)
    # tail spread = the furthest bird pixel from the centre line in the back part of the tail rows (ALL pixels, so separate
    # streamers of a forked tail, like a swallow's, count as tail too)
    rows = (ys >= by + (ty - by) * .6) & (ys <= ty + 4)
    m["cx"] = float(cxm); m["tailHalf"] = float(max(max(th) if th else 0, np.abs(xs[rows] - cxm).max() if rows.any() else 0))
    tk = 600 / max(FW, FH); fim = full.resize((round(FW * tk), round(FH * tk)), Image.LANCZOS)
    bd["morph"] = {"src": png(fim), "W": FW, "H": FH, "tailY": RT.get("tail_tip", {}).get("y", 1) * FH, **m}
    birds.append(bd)
tiles = []
for t in ("forest", "farm", "city", "sea", "desert", "snow"):
    b = io.BytesIO(); Image.open(f"{S}/tiles/{t}.jpg").convert("RGB").save(b, "JPEG", quality=82); tiles.append("data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode())
page = '''<meta charset="utf-8"><title>Flying Birds Test</title>
<style>
:root { --bg:#f3f4f1; --card:#fff; --fg:#1c2220; --mut:#5d6964; --line:#dfe3de; --acc:#14805f }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#121614; --card:#1b201d; --fg:#e6ece8; --mut:#9aa8a0; --line:#2c3430; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#121614; --card:#1b201d; --fg:#e6ece8; --mut:#9aa8a0; --line:#2c3430; color-scheme:dark }
body { background:var(--bg); color:var(--fg); font:14px/1.45 -apple-system,system-ui,sans-serif; margin:0; padding:22px 16px 48px }
.wrap { max-width:1100px; margin:0 auto; display:flex; flex-direction:column; gap:12px } h1 { font:700 26px Georgia,serif; margin:0 } .intro { color:var(--mut); max-width:85ch; margin:6px 0 0 }
.ctl { display:flex; gap:8px; flex-wrap:wrap; align-items:center; position:sticky; top:0; background:var(--bg); padding:8px 0; z-index:2 }
.ctl button { font:600 14px -apple-system,system-ui,sans-serif; padding:9px 16px; border-radius:9px; border:1px solid var(--line); background:var(--card); color:var(--fg); cursor:pointer }
.ctl button.on { background:var(--acc); color:#fff; border-color:var(--acc) } .ctl label { font-size:13px; color:var(--mut); display:flex; gap:6px; align-items:center }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr)); gap:10px }
.c { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:8px } .c canvas { width:100%; aspect-ratio:1; border-radius:8px; display:block } .c div { font-size:13px; font-weight:600; margin:6px 2px 0 }
</style>
<div class="wrap"><div><h1>Flying birds test</h1><p class="intro"><b>Morph</b> (new): each bird stays one picture, laid on a stretchy grid. The body never moves; the wings bend from the shoulder out, more toward the tips, so there are no cuts, seams or gaps. <b>Land</b> folds the wings like a closing fan: they swing back along the body and narrow, no extra picture. <b>Cut pieces</b> is the old version, to compare. The pigeon is the new level-wing picture.</p></div>
<div class="ctl"><button id="flap" class="on">Flap</button><button id="glide">Glide</button><button id="land">Land</button><span style="width:14px"></span><button id="vMorph" class="on">Morph</button><button id="vCut">Cut pieces</button><label>Speed <input id="spd" type="range" min="1" max="8" step=".5" value="4"></label></div>
<div class="grid" id="g"></div></div>
<script>
const BIRDS = ''' + json.dumps(birds) + ''', TILES = ''' + json.dumps(tiles) + ''';
let mode = "flap", fold = 0, foldTo = 0, view = "morph";
const btn = id => document.getElementById(id);
const setMode = m => { mode = m; ["flap", "glide"].forEach(b => btn(b).classList.toggle("on", b === m)); };
btn("flap").onclick = () => { setMode("flap"); foldTo = 0; btn("land").textContent = "Land"; };
btn("glide").onclick = () => { setMode("glide"); foldTo = 0; btn("land").textContent = "Land"; };
btn("vMorph").onclick = () => { view = "morph"; btn("vMorph").classList.add("on"); btn("vCut").classList.remove("on"); };
btn("vCut").onclick = () => { view = "cut"; btn("vCut").classList.add("on"); btn("vMorph").classList.remove("on"); };
btn("land").onclick = () => { foldTo = foldTo ? 0 : 1; btn("land").textContent = foldTo ? "Take off" : "Land"; if (!foldTo && mode === "glide") setMode("flap"); };
// ---- morph: one WebGL canvas shared by all cards; each bird = its whole picture on a grid mesh ----
const glc = document.createElement("canvas"); glc.width = glc.height = 640;
const gl = glc.getContext("webgl", { premultipliedAlpha: true, preserveDrawingBuffer: true, alpha: true });
const sh_ = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); return o; };
const prog = gl.createProgram();
gl.attachShader(prog, sh_(gl.VERTEX_SHADER, "attribute vec2 p; attribute vec2 uv; attribute float al; varying vec2 v; varying float a; void main(){ v = uv; a = al; gl_Position = vec4(p.x / 320. - 1., 1. - p.y / 320., 0., 1.); }"));
gl.attachShader(prog, sh_(gl.FRAGMENT_SHADER, "precision mediump float; varying vec2 v; varying float a; uniform sampler2D t; void main(){ gl_FragColor = texture2D(t, v) * a; }"));
gl.linkProgram(prog); gl.useProgram(prog); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
const aP = gl.getAttribLocation(prog, "p"), aUV = gl.getAttribLocation(prog, "uv"), aAl = gl.getAttribLocation(prog, "al"); gl.enableVertexAttribArray(aP); gl.enableVertexAttribArray(aUV); gl.enableVertexAttribArray(aAl);
const aBuf = gl.createBuffer(), pBuf = gl.createBuffer(), uvBuf = gl.createBuffer(), iBuf = gl.createBuffer();
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function makeMesh(m, img) {
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const { W, H } = m, NX = 64, NY = Math.max(8, Math.round(64 * H / W)), n = (NX + 1) * (NY + 1);
  const pos = new Float32Array(n * 2), uv = new Float32Array(n * 2), wt = new Float32Array(n), wf = new Float32Array(n), side = new Int8Array(n);
  // each wing: shoulder F (front root), its root line to B (back root), outward normal, along-axis toward its tip
  const wings = [-1, 1].map(sd => { const F = m[sd < 0 ? "left_front" : "right_front"], B = m[sd < 0 ? "left_back" : "right_back"], T = m[sd < 0 ? "tipL" : "tipR"];
    let nx = B[1] - F[1], ny = -(B[0] - F[0]); const nl = Math.hypot(nx, ny); nx /= nl; ny /= nl; if (nx * sd < 0) { nx = -nx; ny = -ny; }
    const el = Math.hypot(T[0] - F[0], T[1] - F[1]); return { sd, F, B, nx, ny, ex: (T[0] - F[0]) / el, ey: (T[1] - F[1]) / el, len: el }; });
  const R = W * .06, D = H * .07;
  for (let j = 0, v = 0; j <= NY; j++) for (let i = 0; i <= NX; i++, v++) {
    const x = i / NX * W, y = j / NY * H; pos[2 * v] = x; pos[2 * v + 1] = y; uv[2 * v] = i / NX; uv[2 * v + 1] = j / NY;
    for (const g of wings) { const u = (x - g.F[0]) * g.nx + (y - g.F[1]) * g.ny; if (u <= -R * .3) continue;
      // tail = a fan behind the armpits: half-width grows from the armpit's distance to the tail's own spread at its end
      // the body tapers out behind the armpits to take in the whole tail (reaches the tail's full spread a third of the way back)
      const f = Math.min(1, Math.max(0, (y - g.B[1]) / Math.max(1, m.tailY - g.B[1]))), base = Math.abs(g.B[0] - m.cx), half = base + (Math.max(m.tailHalf * 1.12 + R * .2, base) - base) * sstep(0, .35, f);
      const inTail = sstep(0, D * .5, y - g.B[1]) * (1 - sstep(half - R * .2, half + R * .4, Math.abs(x - m.cx)));
      const w = sstep(-R * .3, R, u) * (1 - inTail);
      // folding uses a sharp edge instead (a soft one would smear as it turns); the thin in-between strip fades out
      const inTailF = sstep(0, D * .15, y - g.B[1]) * (1 - sstep(half - R * .05, half + R * .1, Math.abs(x - m.cx)));
      const f2 = sstep(0, R * .25, u) * (1 - inTailF);
      if (w > wt[v] || f2 > wf[v]) { wt[v] = Math.max(wt[v], w); wf[v] = Math.max(wf[v], f2); side[v] = g.sd; } }
  }
  // triangles, drawn body first then wings (so folded wings lie over the back)
  const tris = []; for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { const a = j * (NX + 1) + i, b = a + 1, c = a + NX + 1, d = c + 1; tris.push([a, b, c], [b, d, c]); }
  tris.sort((p, q) => (wt[p[0]] + wt[p[1]] + wt[p[2]] + wf[p[0]] + wf[p[1]] + wf[p[2]]) - (wt[q[0]] + wt[q[1]] + wt[q[2]] + wf[q[0]] + wf[q[1]] + wf[q[2]]));
  const idx = new Uint16Array(tris.flat());
  const bodyLen = m.tailY - Math.min(m.left_front[1], m.right_front[1]);   // shoulder to tail tip
  return { tex, pos, uv, wt, wf, side, alpha: new Float32Array(n), idx, wings, bodyLen, out: new Float32Array(n * 2), n };
}
function drawMesh(M, ox, oy, k, P, fold) {   // P(sd) -> {th, sA, sB}: rotation, scale along the wing, scale across it
  const pr = { "-1": P(-1), "1": P(1) }, g = { "-1": M.wings[0], "1": M.wings[1] };
  for (let v = 0; v < M.n; v++) { let x = M.pos[2 * v], y = M.pos[2 * v + 1]; const wf = M.wf[v], w = M.wt[v] + (wf - M.wt[v]) * fold;
    M.alpha[v] = 1 - fold * sstep(0, .1, wf) * (1 - sstep(.75, .98, wf));   // the in-between strip fades out as the wing folds
    if (w > 0) { const s = M.side[v], q = pr[s], G = g[s];
      const dx = x - G.F[0], dy = y - G.F[1], a = (dx * G.ex + dy * G.ey) * (1 + (q.sA - 1) * w), b = (-dx * G.ey + dy * G.ex) * (1 + (q.sB - 1) * w);
      const th = q.th * w, c = Math.cos(th), sn = Math.sin(th), ex = G.ex * c - G.ey * sn, ey = G.ex * sn + G.ey * c;   // rotated along-axis
      x = G.F[0] + a * ex - b * ey; y = G.F[1] + a * ey + b * ex; }
    M.out[2 * v] = ox + x * k; M.out[2 * v + 1] = oy + y * k; }
  gl.viewport(0, 0, 640, 640); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindTexture(gl.TEXTURE_2D, M.tex);
  gl.bindBuffer(gl.ARRAY_BUFFER, pBuf); gl.bufferData(gl.ARRAY_BUFFER, M.out, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, aBuf); gl.bufferData(gl.ARRAY_BUFFER, M.alpha, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(aAl, 1, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf); gl.bufferData(gl.ARRAY_BUFFER, M.uv, gl.STATIC_DRAW); gl.vertexAttribPointer(aUV, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, iBuf); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, M.idx, gl.STATIC_DRAW); gl.drawElements(gl.TRIANGLES, M.idx.length, gl.UNSIGNED_SHORT, 0);
}
const load = s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = s; });
(async () => {
  const tiles = await Promise.all(TILES.map(load)), cards = [];
  for (const [i, b] of BIRDS.entries()) {
    const el = document.createElement("section"); el.className = "c"; el.innerHTML = `<canvas width="640" height="640"></canvas><div></div>`; el.querySelector("div").textContent = b.name;
    document.getElementById("g").append(el);
    const parts = {}; for (const k of ["body", "wingL", "wingR"]) if (b[k]) parts[k] = { ...b[k], img: await load(b[k].src) };
    const mesh = makeMesh(b.morph, await load(b.morph.src));
    cards.push({ ctx: el.querySelector("canvas").getContext("2d"), b, parts, mesh, tile: tiles[i % tiles.length], phase: i * .7 });
  }
  let last = performance.now();
  const frame = now => {
    const dt = Math.min(.05, (now - last) / 1000); last = now; const spd = +btn("spd").value;
    fold += Math.sign(foldTo - fold) * Math.min(Math.abs(foldTo - fold), dt / .7);   // 0.7 s to fold or open
    for (const c of cards) {
      const { ctx, b, parts } = c, Wc = 640, k = 1.6, t = now / 1000;
      // ground scrolls under the bird (slower when landing), 2x2 tiles
      const scroll = (t * 60 * (1 - fold * .95)) % 256;
      ctx.fillStyle = "#223"; ctx.fillRect(0, 0, Wc, Wc);
      for (let yy = -1; yy < 3; yy++) for (let xx = 0; xx < 3; xx++) ctx.drawImage(c.tile, xx * 256 * 1.25 - 40, (yy * 256 + scroll) * 1.25, 320, 320);
      const ph = t * spd * Math.PI + c.phase, beat = mode === "flap" && fold < .99 ? Math.cos(ph) : 0, glideSway = mode === "glide" ? Math.sin(t * 1.3 + c.phase) * .04 : 0;
      const sx = 1 - (mode === "flap" ? .55 * (1 - beat) / 2 : 0);   // wing width: 1 (down) .. .45 (up)
      const sweep = (mode === "flap" ? -.12 * Math.sin(ph) : 0) + glideSway;   // forward on the downstroke
      const ox = Wc / 2 - b.w * k / 2, bob = mode === "flap" ? Math.sin(ph) * 3 : 0, oy = Wc / 2 - b.h * k / 2 + bob;
      const alt = 1 - fold * .7;   // shadow distance: high in flight, close when landed
      const drawBirdOn = (ctx) => {
        const wing = (w, side) => { if (!w) return; const [px, py] = w.pivot, a0 = Math.atan2(w.tip[1] - py, w.tip[0] - px);
          let target = Math.atan2(1, side * .22); let d = target - a0; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;   // folded: the tip points back along the body
          ctx.save(); ctx.translate(px, py); ctx.rotate(sweep * side * -1 + d * fold);
          ctx.rotate(a0); ctx.scale((1 - fold * .42) * (fold > .01 ? 1 : 1), (1 - fold * .45)); ctx.rotate(-a0);   // shorter along its length and slimmer across when folded
          ctx.scale(1 + (sx - 1) * (1 - fold), 1);   // flap: narrower / wider (fades out as it folds)
          ctx.translate(-px, -py); ctx.drawImage(w.img, w.x, w.y); ctx.restore(); };
        const under = fold < .55;   // in flight the wings come out from under the body; folded they lie over the back
        if (under) { wing(parts.wingL, -1); wing(parts.wingR, 1); }
        ctx.drawImage(parts.body.img, parts.body.x, parts.body.y);
        if (!under) { wing(parts.wingL, -1); wing(parts.wingR, 1); }
      };
      // shadow (works in every browser, no canvas filter): the bird drawn once into a spare canvas, turned into a black silhouette,
      // then stamped onto the map with the canvas's own soft shadow (drawn off-screen so only its blurred shadow lands on the map)
      if (view === "morph") {
        const M = b.morph, km = Math.min(b.w, b.h) && (b.w * k) / M.W, mox = Wc / 2 - M.W * km / 2, moy = Wc / 2 - M.H * km / 2 + bob;
        drawMesh(c.mesh, mox, moy, km, sd => { const G = c.mesh.wings[sd < 0 ? 0 : 1], a0 = Math.atan2(G.ey, G.ex);
          let d = Math.atan2(1, sd * .04) - a0; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;   // folded: tip points back along the body, a little outward
          return { th: -sweep * sd * (1 - fold) + d * fold, sA: 1 + (sx - 1) * (1 - fold), sB: 1 - .5 * fold }; }, fold);   // folded: full length, swung back
        const sh = c.sh || (c.sh = document.createElement("canvas")); sh.width = Wc; sh.height = Wc; const sc = sh.getContext("2d");
        sc.drawImage(glc, 0, 0); sc.globalCompositeOperation = "source-in"; sc.fillStyle = "#000"; sc.fillRect(0, 0, Wc, Wc); sc.globalCompositeOperation = "source-over";
        ctx.save(); ctx.shadowColor = "rgba(0,0,0," + (.38 - .1 * alt) + ")"; ctx.shadowBlur = 6 + 10 * alt; ctx.shadowOffsetX = 10000 + 26 * alt; ctx.shadowOffsetY = 34 * alt; ctx.drawImage(sh, -10000, 0); ctx.restore();
        ctx.drawImage(glc, 0, 0); continue;
      }
      const sh = c.sh || (c.sh = document.createElement("canvas")); sh.width = Wc; sh.height = Wc; const sc = sh.getContext("2d");
      const real = ctx; let ctxSave = ctx;
      { const ctx = sc; ctx.save(); ctx.translate(ox, oy); ctx.scale(k, k); drawBirdOn(ctx); ctx.restore(); ctx.globalCompositeOperation = "source-in"; ctx.fillStyle = "#000"; ctx.fillRect(0, 0, Wc, Wc); ctx.globalCompositeOperation = "source-over"; }
      real.save(); real.shadowColor = `rgba(0,0,0,${.38 - .1 * alt})`; real.shadowBlur = 6 + 10 * alt; real.shadowOffsetX = 10000 + 26 * alt; real.shadowOffsetY = 34 * alt;
      real.drawImage(sh, -10000, 0); real.restore();
      real.save(); real.translate(ox, oy); real.scale(k, k); drawBirdOn(real); real.restore();
    }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
})();
</script>'''
open(S + "/flight.html", "w").write(page); print(len(page))
