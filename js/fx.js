/* Motion layer: GSAP for entrances, Lenis for smooth scrolling inside the sheets.
   Loaded after the page works on its own; if it fails, nothing is hidden and nothing breaks. */
import { gsap } from "gsap";
import { SplitText } from "gsap/SplitText.js";
import Lenis from "lenis";

gsap.registerPlugin(SplitText);
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const fine = matchMedia("(hover:hover) and (pointer:fine)").matches;
const ease = "expo.out";
const done = () => document.documentElement.classList.remove("pre");

/* ---------- smooth scroll, one Lenis per scrolling sheet ---------- */
const lenises = new Map();
gsap.ticker.add(t => lenises.forEach(l => l.raf(t * 1000)));
gsap.ticker.lagSmoothing(0);
export function smooth(wrapper, content) {
  if (reduce || !fine || lenises.has(wrapper)) return;
  lenises.set(wrapper, new Lenis({ wrapper, content, lerp: .12, wheelMultiplier: .95, smoothWheel: true }));
}
export function resetScroll(wrapper) { const l = lenises.get(wrapper); if (l) l.scrollTo(0, { immediate: true, force: true }); }

/* ---------- first screen: one choreographed entrance ---------- */
export function heroIn() {
  if (reduce) return done();
  const h1 = document.querySelector("#wTitle");
  const split = new SplitText(h1, { type: "words", mask: "words", wordsClass: "w" });
  const tl = gsap.timeline({ defaults: { ease } });
  const all = [".kicker", "#welcome .lead", "#welcome .board", "#welcome .quick", "#welcome .fast", ".marquee", "#welcome .pad"];
  gsap.set(all, { autoAlpha: 0 });
  done();
  tl.fromTo(".kicker", { autoAlpha: 0, x: -16 }, { autoAlpha: 1, x: 0, duration: .8 }, .1)
    .from(split.words, { yPercent: 115, duration: 1.1, stagger: .07 }, .15)
    .fromTo("#welcome .lead", { autoAlpha: 0, y: 18 }, { autoAlpha: 1, y: 0, duration: .9 }, .55)
    .fromTo(["#welcome .board", "#welcome .quick", "#welcome .fast"], { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: .8, stagger: .08 }, .7)
    .fromTo("#hero3d", { autoAlpha: 0, scale: .82, y: 60 }, { autoAlpha: 1, scale: 1, y: 0, duration: 1.6, ease: "elastic.out(1,.7)", clearProps: "transform,opacity,visibility" }, .35)
    .fromTo("#welcome .pad", { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: 1 }, .8)
    .fromTo(".marquee", { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: .9 }, 1)
    .add(() => gsap.set(all, { clearProps: "all" }));
}

/* ---------- sheets: the title rises word by word, the rest follows in reading order ---------- */
let px = innerWidth / 2, py = 40;
addEventListener("pointerdown", e => { px = e.clientX; py = e.clientY; }, { passive: true, capture: true });
export function revealSheet(body, scroller) {
  if (reduce) return;
  const r = scroller.getBoundingClientRect(), x = px - r.left, y = py - r.top;
  gsap.fromTo(scroller, { clipPath: `circle(0px at ${x}px ${y}px)` }, { clipPath: `circle(${Math.hypot(Math.max(x, r.width - x), Math.max(y, r.height - y)) + 20}px at ${x}px ${y}px)`, duration: .9, ease: "expo.inOut", clearProps: "clipPath" });
  const h2 = body.querySelector("h2");
  if (h2) { const s = new SplitText(h2, { type: "words", mask: "words" }); gsap.from(s.words, { yPercent: 110, duration: .95, ease, stagger: .05 }); }
  const eb = body.querySelector(".eyebrow"); if (eb) gsap.from(eb, { autoAlpha: 0, x: -12, duration: .6, ease });
  const sel = ".sub, .grid2 > *, .blist li, .role-box, .three > *, .triad-wrap, .pipeline > li, .helm-grid > *, .matrix > *, .stat, .roadmap, .charts > *, .contact-head > *, .contact-grid > *, .sec-h, .xpi, .side-row > *, .pfilter, .pcard";
  const items = [...body.querySelectorAll(sel)];
  const fold = scroller.getBoundingClientRect().bottom;
  const above = items.filter(e => e.getBoundingClientRect().top < fold), below = items.filter(e => !above.includes(e));
  gsap.from(above, { autoAlpha: 0, y: 26, duration: .8, ease, stagger: .05, delay: .2, clearProps: "transform,opacity,visibility" });
  if (!below.length || !("IntersectionObserver" in window)) return;
  gsap.set(below, { autoAlpha: 0, y: 30 });
  const io = new IntersectionObserver(es => {
    const vis = es.filter(e => e.isIntersecting).map(e => e.target);
    if (!vis.length) return;
    vis.forEach(v => io.unobserve(v));
    gsap.to(vis, { autoAlpha: 1, y: 0, duration: .8, ease, stagger: .06, clearProps: "transform,opacity,visibility" });
  }, { root: scroller, threshold: .12 });
  below.forEach(e => io.observe(e));
}

/* ---------- magnetic calls to action ---------- */
export function magnetic(selector) {
  if (reduce || !fine) return;
  document.addEventListener("pointerover", e => {
    const el = e.target.closest(selector); if (!el || el.dataset.mag) return; el.dataset.mag = 1;
    const k = .22;
    const xTo = gsap.quickTo(el, "x", { duration: .5, ease: "power3.out" }), yTo = gsap.quickTo(el, "y", { duration: .5, ease: "power3.out" });
    el.addEventListener("pointermove", ev => { const r = el.getBoundingClientRect(); xTo((ev.clientX - r.left - r.width / 2) * k); yTo((ev.clientY - r.top - r.height / 2) * k); });
    el.addEventListener("pointerleave", () => { gsap.to(el, { x: 0, y: 0, duration: .9, ease: "elastic.out(1,.45)" }); });
  });
}
