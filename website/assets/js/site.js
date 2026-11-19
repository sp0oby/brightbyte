/* Brightbyte Books: the scroll-told story of the series. Works without JavaScript (everything simply
   shows); with motion turned off in the OS, the story stays still and readable. */
(function () {
  "use strict";
  var root = document.documentElement;
  var cfg = window.BRIGHTBYTE || {};
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };

  /* ---------- things that work with or without GSAP ---------- */
  var top = $(".top");
  if (top) {
    var onScroll = function () { top.classList.toggle("is-scrolled", window.scrollY > 8); };
    window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  }

  // Amazon buttons: the live link once the owner adds it, otherwise "coming soon" -> the mail club
  $$("[data-amazon]").forEach(function (a) {
    var url = (cfg.amazon || {})[a.getAttribute("data-amazon")];
    if (url) {
      a.href = url; a.textContent = "Buy on Amazon"; a.target = "_blank"; a.rel = "noopener";
    } else {
      a.setAttribute("aria-disabled", "true");
      a.title = "Not on Amazon yet. Join Pip's Mail Club to hear the day it is.";
    }
  });

  // Sign-up: our own /api/subscribe (Resend behind it). It emails a "tap to say yes" link.
  var SAY = {
    sent: "Check your email: Pip just sent you a note. Tap the button inside to say yes. (Peek in spam if it's shy.)",
    already: "You're already on Pip's list. The next letter is on its way at the start of the month.",
    not_open: "Pip's Mail Club opens very soon. Nothing was sent or saved yet, so please come back in a few days.",
    email: "That email address doesn't look quite right. Could you check it?",
    grown_up: "Please tick the box to say you're a grown-up. Pip's letters are for parents and teachers.",
    later: "Pip's mailbag is stuck for a moment. Please try again in a few minutes."
  };
  $$("[data-signup]").forEach(function (form) {
    var msg = $(".signup__msg", form);
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (form.classList.contains("is-sending")) return;
      var data = {
        email: (form.elements.email || {}).value || "",
        grown_up: !!(form.elements.grown_up && form.elements.grown_up.checked),
        website: (form.elements.website || {}).value || ""
      };
      form.classList.add("is-sending");
      msg.hidden = false; msg.textContent = "Sending…";
      // trailing slash on purpose: vercel.json adds one to every path, so this skips a redirect
      fetch("/api/subscribe/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) })
        .then(function (r) { return r.json().catch(function () { return { code: r.status === 503 ? "not_open" : "later" }; }); })
        .then(function (d) {
          msg.textContent = SAY[d.code] || SAY.later;
          if (d.ok) form.reset();
        })
        .catch(function () { msg.textContent = SAY.later; })
        .then(function () { form.classList.remove("is-sending"); });
    });
  });

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !window.gsap || !window.ScrollTrigger) { root.classList.remove("js"); root.classList.add("no-motion"); return; }

  var gsap = window.gsap;
  gsap.registerPlugin(window.ScrollTrigger);
  var ST = window.ScrollTrigger;
  var topH = function () { return top ? top.offsetHeight : 0; };

  /* ---------- little lives: blinking, glowing, bobbing ---------- */
  $$("[data-blink]").forEach(function (who) {
    var lids = $$(".lid", who);
    if (!lids.length) return;
    (function blink() {
      var twice = Math.random() < 0.25;
      var tl = gsap.timeline({ onComplete: function () { gsap.delayedCall(2.2 + Math.random() * 3.8, blink); } });
      tl.to(lids, { scaleY: 1, duration: 0.07, ease: "power1.in" })
        .to(lids, { scaleY: 0, duration: 0.09, ease: "power1.out" });
      if (twice) tl.to(lids, { scaleY: 1, duration: 0.07, delay: 0.12 }).to(lids, { scaleY: 0, duration: 0.09 });
    })();
  });
  gsap.to(".glow", { opacity: 0.95, scale: 1.3, duration: 1.3, ease: "sine.inOut", yoyo: true, repeat: -1, stagger: { each: 0.4, from: "random" } });
  $$(".bob").forEach(function (el, i) {
    gsap.to(el, { y: -10, rotation: i % 2 ? -0.8 : 0.8, duration: 2.1 + (i % 3) * 0.3, ease: "sine.inOut", yoyo: true, repeat: -1, delay: el.classList.contains("bob--late") ? 0.9 : 0 });
  });

  /* ---------- the cover ---------- */
  gsap.set(".cover .ink path, .cover .note path", { strokeDashoffset: 1 });
  gsap.timeline({ defaults: { ease: "power3.out" } })
    .from(".cover__words > *", { y: 28, opacity: 0, duration: 0.8, stagger: 0.09 })
    .from(".sticker", { rotation: -14, scale: 0.6, duration: 0.7, ease: "back.out(2.4)" }, 0.05)
    .from(".cover__art .char", { y: 60, scale: 0.92, opacity: 0, duration: 1, ease: "back.out(1.6)" }, 0.15)
    .to(".ink--circle path", { strokeDashoffset: 0, duration: 0.75, ease: "power2.inOut" }, 0.75)
    .to(".ink--wave path", { strokeDashoffset: 0, duration: 0.7, ease: "power2.inOut" }, 1.15)
    .from(".note", { opacity: 0, y: 10, duration: 0.5, stagger: 0.35 }, 1.4)
    .to(".note path", { strokeDashoffset: 0, duration: 0.45, stagger: 0.15, ease: "power1.inOut" }, 1.55)
    .from(".turn", { opacity: 0, duration: 0.6 }, 1.2);
  gsap.to(".turn", { rotation: -2, transformOrigin: "100% 100%", duration: 1.2, yoyo: true, repeat: -1, ease: "sine.inOut" });

  /* ---------- helpers for the pinned pages ---------- */
  function beatsOf(scene) { return $$(".beat", scene); }
  function turnBeat(tl, beats, from, to, at) {
    tl.to(beats[from], { opacity: 0, y: -18, duration: 0.35 }, at)
      .fromTo(beats[to], { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: 0.45 }, ">-0.1");
  }
  function pinned(scene, length) {
    // no invalidateOnRefresh here: it makes .from() tweens re-read their hidden start state as the end state
    return { trigger: scene, start: function () { return "top top+=" + topH(); }, end: "+=" + length, pin: $(".scene__pin", scene), scrub: 0.6 };
  }

  var mm = gsap.matchMedia();
  mm.add({ wide: "(min-width: 861px)", narrow: "(max-width: 860px)" }, function (ctx) {
    var wide = ctx.conditions.wide;

    /* PAGE 1: meet Remi (all questions) and Pip (doesn't know everything) */
    var meet = $(".scene--meet");
    if (meet) {
      var mb = beatsOf(meet);
      var remi = $(".meet-remi", meet), pip = $(".meet-pip", meet), qs = $$(".q", meet), say = $(".bubble--meet", meet);
      gsap.set(mb, { opacity: 0 }); gsap.set(mb[0], { opacity: 1 });
      gsap.set(qs, { scale: 0, transformOrigin: "50% 100%" });
      gsap.set(say, { scale: 0, transformOrigin: "0% 100%" });
      var t1 = gsap.timeline({ defaults: { ease: "power2.out" }, scrollTrigger: pinned(meet, wide ? 2000 : 1700) });
      t1.from(remi, { xPercent: -30, opacity: 0, duration: 0.8 }, 0)
        .to(qs, { scale: 1, duration: 0.4, ease: "back.out(2.4)", stagger: 0.35 }, 0.6)
        .to(qs, { y: -6, duration: 0.3, yoyo: true, repeat: 1, stagger: 0.1 }, 1.8);
      turnBeat(t1, mb, 0, 1, 2.0);
      t1.from(pip, { xPercent: 40, opacity: 0, duration: 0.8 }, 2.1)
        .to($(".glow", pip), { scale: 2, opacity: 1, duration: 0.25, yoyo: true, repeat: 1 }, 2.8);
      turnBeat(t1, mb, 1, 2, 3.4);
      t1.to(pip, { rotation: 5, transformOrigin: "50% 100%", duration: 0.4, yoyo: true, repeat: 1 }, 3.6);
      turnBeat(t1, mb, 2, 3, 4.6);
      t1.to(qs, { scale: 0.8, opacity: 0.35, duration: 0.4 }, 4.7)
        .to(say, { scale: 1, duration: 0.45, ease: "back.out(2.4)" }, 4.8)
        .to([remi, pip], { y: -22, duration: 0.22, yoyo: true, repeat: 1, stagger: 0.12, ease: "power1.out" }, 5.0)
        .to({}, { duration: 0.8 });
    }

    /* PAGE 2: a walk through Remi's house, zooming into each clever machine */
    var house = $(".scene--house");
    if (house) {
      var hb = beatsOf(house);
      var canvas = $(".house__canvas", house), spots = $$(".spot", house), hpip = $(".house-pip", house);
      var Z = wide ? 2.3 : 2.6;
      var clamp = function (v, lo, hi) { return Math.max(lo, Math.min(hi, v)); };
      var view = function (px, py, s) {
        return { scale: s, xPercent: clamp(100 * (0.5 - s * px), 100 * (1 - s), 0), yPercent: clamp(100 * (0.5 - s * py), 100 * (1 - s), 0) };
      };
      gsap.set(hb, { opacity: 0 }); gsap.set(hb[0], { opacity: 1 });
      gsap.set(canvas, { scale: 1, xPercent: 0, yPercent: 0, transformOrigin: "0 0" });
      gsap.set(spots, { opacity: 0, scale: 0.4 });
      var t3 = gsap.timeline({ defaults: { ease: "power2.inOut" }, scrollTrigger: pinned(house, wide ? 3600 : 3000) });
      t3.from(hpip, { y: 80, opacity: 0, duration: 0.6, ease: "back.out(1.6)" }, 0.2)
        .to({}, { duration: 0.6 });
      var last = 1.2 + spots.length * 1.5;
      spots.forEach(function (spot, i) {
        var at = 1.2 + i * 1.5;
        var px = parseFloat(spot.getAttribute("data-x")) / 100, py = parseFloat(spot.getAttribute("data-y")) / 100;
        turnBeat(t3, hb, i, i + 1, at);
        t3.to(canvas, Object.assign(view(px, py, Z), { duration: 0.9 }), at)
          .to(spot, { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2)" }, at + 0.75)
          .to(hpip, { y: -18, duration: 0.18, yoyo: true, repeat: 1, ease: "power1.out" }, at + 0.8)
          .to(spot, { opacity: 0, scale: 1.3, duration: 0.3 }, at + 1.35);
      });
      turnBeat(t3, hb, spots.length, spots.length + 1, last);
      t3.to(canvas, { scale: 1, xPercent: 0, yPercent: 0, duration: 1 }, last)
        .to(spots, { opacity: 0.9, scale: 0.8, duration: 0.4, stagger: 0.08, ease: "back.out(2)" }, last + 0.8)
        .to({}, { duration: 0.8 });
    }

    /* PAGE 3: one book, one big idea */
    gsap.from(".refrain h2 .w", { y: 70, opacity: 0, rotation: function (i) { return i % 2 ? 4 : -4; }, duration: 0.9, ease: "back.out(1.7)", stagger: 0.12,
      scrollTrigger: { trigger: ".refrain h2", start: "top 80%", toggleActions: "play none none reverse" } });
    gsap.from([".refrain__pip", ".refrain__remi"], { y: 80, opacity: 0, duration: 0.9, stagger: 0.2, ease: "back.out(1.5)",
      scrollTrigger: { trigger: ".refrain__line", start: "top 75%", toggleActions: "play none none reverse" } });
    gsap.from(".refrain__note > *, .contents li", { y: 24, opacity: 0, duration: 0.6, stagger: 0.08,
      scrollTrigger: { trigger: ".refrain__note", start: "top 80%", toggleActions: "play none none reverse" } });

    /* PAGE 4: the shelf, and a look inside */
    gsap.from(".book3d img", { rotationY: -55, x: -40, opacity: 0, duration: 1.2, ease: "power3.out",
      scrollTrigger: { trigger: ".shelf__book", start: "top 70%", toggleActions: "play none none reverse" } });
    gsap.from(".shelf__words > *", { y: 24, opacity: 0, duration: 0.6, stagger: 0.08,
      scrollTrigger: { trigger: ".shelf__book", start: "top 65%", toggleActions: "play none none reverse" } });
    var inside = $(".inside"), track = $(".inside__track");
    if (wide && inside && track) {
      inside.classList.add("pinned");
      ctx.add(function () { return function () { inside.classList.remove("pinned"); }; });
      gsap.to(track, {
        x: function () { return -(track.scrollWidth - window.innerWidth); }, ease: "none",
        scrollTrigger: { trigger: inside, start: "center center", end: function () { return "+=" + (track.scrollWidth - window.innerWidth); }, pin: true, scrub: 0.5, invalidateOnRefresh: true }
      });
    }
    gsap.from(".next-book > *", { y: 30, opacity: 0, duration: 0.7, stagger: 0.12, ease: "back.out(1.5)",
      scrollTrigger: { trigger: ".next-book", start: "top 85%", toggleActions: "play none none reverse" } });

    /* dusk: the sun goes down */
    var dusk = $(".dusk");
    if (dusk) gsap.fromTo(dusk, { "--sun": "-40px" }, { "--sun": "220px", ease: "none", scrollTrigger: { trigger: dusk, start: "top bottom", end: "bottom top", scrub: true } });

    /* PAGE 5: the mail club */
    gsap.from(".club__pip", { y: 120, opacity: 0, duration: 1, ease: "back.out(1.4)", scrollTrigger: { trigger: ".club", start: "top 70%", toggleActions: "play none none reverse" } });
    gsap.from(".club__words > *", { y: 24, opacity: 0, duration: 0.6, stagger: 0.08, scrollTrigger: { trigger: ".club", start: "top 65%", toggleActions: "play none none reverse" } });
  });

  /* stars come out at night */
  $$(".stars").forEach(function (sky) {
    for (var i = 0; i < 46; i++) {
      var s = document.createElement("span");
      s.className = "star";
      s.style.left = (Math.random() * 100).toFixed(2) + "%";
      s.style.top = (Math.random() * 70).toFixed(2) + "%";
      var size = Math.random() < 0.15 ? 4 : Math.random() < 0.5 ? 3 : 2;
      s.style.width = s.style.height = size + "px";
      sky.appendChild(s);
      gsap.to(s, { opacity: 0.15, duration: 1 + Math.random() * 2.5, yoyo: true, repeat: -1, ease: "sine.inOut", delay: Math.random() * 3 });
    }
  });

  window.addEventListener("load", function () { ST.refresh(); });
})();
