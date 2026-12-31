"""One page with all films that can be stopped and stepped clock by clock: clock-by-clock.html."""
from html import escape

FILMS = [                                # file, group, name
    ("film-01-processor-in-3d", "A signal in radix 2⁴", "Processor in 3D"),
    ("film-13-five-bits", "A signal in radix 2⁴", "Five control bits"),
    ("film-14-slow-motion", "A signal in radix 2⁴", "One clock in slow motion"),
    ("film-15-pipeline-in-3d", "A signal in radix 2⁴", "Pipeline in 3D"),
    ("film-02-fft", "Radix 16", "The FFT itself"),
    ("film-03-r16sdf", "Radix 16", "R16SDF pipeline"),
    ("film-04-r16mdc", "Radix 16", "R16MDC pipeline"),
    ("film-05-belt-and-shelf", "From pipeline to memory", "Belt and shelf"),
    ("film-06-stored-and-recalled", "From pipeline to memory", "Stored and recalled"),
    ("film-07-memory-radix-16", "From pipeline to memory", "Memory-based, radix 16"),
    ("film-08-butterfly-opens", "From radix 16 to radix 2⁴", "The butterfly opens"),
    ("film-09-r2-4sdf", "From radix 16 to radix 2⁴", "R2⁴SDF pipeline"),
    ("film-10-same-clock", "From radix 16 to radix 2⁴", "Both on the same clock"),
    ("film-11-memory-radix-2-4", "Radix 2⁴ in memory", "16 words per clock"),
    ("film-12-one-word", "Radix 2⁴ in memory", "1 word per clock"),
]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FFT processors, clock by clock</title>
<style>
:root { color-scheme: light; --ink: #172033; --soft: #525d73; --line: #dde4ef; --busy: #4f5b75; }
* { box-sizing: border-box; }
body { margin: 0; background: #f3f6fb; color: var(--ink); font: 16px/1.5 "IBM Plex Sans", system-ui, sans-serif; }
main { max-width: 1120px; margin: 0 auto; padding: 28px 16px 40px; }
h1 { font-size: 26px; margin: 0 0 4px; font-weight: 600; }
p { margin: 0 0 16px; color: var(--soft); max-width: 72ch; }
nav { display: flex; flex-wrap: wrap; gap: 6px 22px; margin-bottom: 14px; }
.group { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.group > span { font-size: 14px; color: var(--soft); margin-right: 2px; }
button, select { font: inherit; font-size: 15px; color: var(--ink); background: #fff; border: 1px solid var(--line); border-radius: 9px; padding: 7px 13px; cursor: pointer; }
button:hover, select:hover { border-color: #a9b4c7; }
button:focus-visible, select:focus-visible, input:focus-visible { outline: 2px solid var(--busy); outline-offset: 2px; }
nav button b { font-weight: 600; color: #7685a3; margin-right: 2px; }
nav button[aria-pressed="true"] b { color: #c9d3e6; }
nav button[aria-pressed="true"] { background: var(--busy); border-color: var(--busy); color: #fff; }
#film { background: #fbfcfe; border-radius: 16px; min-height: 200px; }
#film svg { display: block; width: 100%; height: auto; }
.bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 14px; }
.bar input[type=range] { flex: 1 1 220px; accent-color: var(--busy); }
#now { min-width: 6.2em; font-variant-numeric: tabular-nums; font-weight: 600; text-align: right; }
#play { min-width: 5.2em; }
</style>
</head>
<body>
<main>
<h1>FFT processors, clock by clock</h1>
<p>Fifteen films of a 256-point FFT. The numbers are those of the README. Stop a film, then go one clock forward or back. The keys are space, left and right.</p>
<nav id="tabs">@TABS@</nav>
<div id="film"></div>
<div class="bar">
<button id="back" aria-label="one clock back">◀ clock</button>
<button id="play">Stop</button>
<button id="next" aria-label="one clock forward">clock ▶</button>
<input id="seek" type="range" min="0" value="0" step="0.05" aria-label="clock">
<span id="now"></span>
<label>speed <select id="speed"><option value="0.25">¼</option><option value="0.5">½</option><option value="1" selected>1</option><option value="2">2</option><option value="4">4</option></select></label>
</div>
</main>
@FILMS@
<script>
const $ = id => document.getElementById(id), box = $("film");
let anims = [], clocks = 1, sec = 1, start = 0, early = 0, active = 1, unit = "clock", playing = true, stopAt = null;
const time = () => anims[0].currentTime / 1000 / sec;                    // film time in clocks, 0 at the first picture
const wrap = v => ((v % clocks) + clocks) % clocks;
const set = t => anims.forEach(a => { a.currentTime = t * sec * 1000; });
const run = on => { playing = on; anims.forEach(a => on ? a.play() : a.pause()); $("play").textContent = on ? "Stop" : "Play"; };
const rate = () => { const r = +$("speed").value; anims.forEach(a => { a.playbackRate = r; }); };
function load(name) {
  box.innerHTML = $(name).textContent;
  const svg = box.querySelector("svg");
  clocks = +svg.dataset.clocks; sec = +svg.dataset.seconds; start = +svg.dataset.start;
  early = +svg.dataset.early; active = +svg.dataset.active; unit = svg.dataset.unit;
  anims = svg.getAnimations({ subtree: true });
  $("seek").min = -early; $("seek").max = clocks - early; stopAt = null;
  anims.forEach(a => a.pause()); set(0); rate(); run(true);
  document.querySelectorAll("#tabs button").forEach(b => b.setAttribute("aria-pressed", b.dataset.film === name));
}
function show() {
  let t = time();
  if (stopAt !== null && t >= stopAt) { run(false); set(stopAt); t = stopAt; stopAt = null; }
  const w = wrap(t + start + 1e-6), c = w >= clocks - early ? w - clocks : w;
  if (document.activeElement !== $("seek") || playing) $("seek").value = c;
  $("now").textContent = c < active ? (unit + " " + Math.floor(c)).replace("-", "−") : "new data";
  requestAnimationFrame(show);
}
function step(d) {
  const t = time(), c = t + start;
  if (d > 0) { stopAt = Math.floor(c + 1e-3) + 1 - start; run(true); }   // play exactly one clock
  else { run(false); stopAt = null; let v = Math.ceil(c - 1e-3) - 1 - start; while (v < 0) v += clocks; set(v); }
}
$("play").onclick = () => { stopAt = null; run(!playing); };
$("next").onclick = () => step(1);
$("back").onclick = () => step(-1);
$("speed").onchange = rate;
$("seek").oninput = e => { stopAt = null; run(false); set(wrap(+e.target.value - start)); };
$("tabs").onclick = e => { const b = e.target.closest("button"); if (b) load(b.dataset.film); };
addEventListener("keydown", e => {
  if (e.target.matches("select, input")) return;
  if (e.key === " ") { e.preventDefault(); $("play").click(); }
  if (e.key === "ArrowRight") step(1);
  if (e.key === "ArrowLeft") step(-1);
});
load("@FIRST@"); show();
</script>
</body>
</html>
"""


def page(svgs):
    """svgs: file name -> text of the film."""
    tabs, group = "", None
    for name, g, title in FILMS:
        if g != group:
            tabs += ("</div>" if group else "") + f'<div class="group"><span>{g}</span>'
            group = g
        tabs += f'<button data-film="{name}"><b>{int(name[5:7])}</b> {escape(title)}</button>'
    films = "\n".join(f'<script type="text/plain" id="{n}">{svgs[n].strip()}</script>' for n, _, _ in FILMS)
    return PAGE.replace("@TABS@", tabs + "</div>").replace("@FILMS@", films).replace("@FIRST@", FILMS[0][0])
