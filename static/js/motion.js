// Motion components. Each one is switched on by a data attribute, does nothing without
// JavaScript, and stays still for people who ask for reduced motion.
(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // --- Smooth scrolling (Lenis): the page glides to a stop after a mouse-wheel or trackpad
  // scroll. Touch scrolling stays native, and it is off for reduced motion. Anchor links land
  // below the sticky header. Areas that scroll on their own (chat) opt out with
  // data-lenis-prevent.
  if (!reduceMotion && window.Lenis && !document.querySelector("[data-no-smooth-scroll]")) {
    var header = document.querySelector("body > header");
    window.__lenis = new window.Lenis({
      autoRaf: true,
      lerp: 0.12,
      anchors: { offset: -((header ? header.offsetHeight : 72) + 16) },
    });
  }

  // --- A. Detail zoom story: [data-zoom-story] with steps [data-zoom-step data-x data-y data-s].
  // The portrait stays pinned while the captions scroll past; each caption zooms the photo to
  // its detail (eyes, lips, skin). Without JS or with reduced motion: a photo and a plain list.
  document.querySelectorAll("[data-zoom-story]").forEach(function (story) {
    if (reduceMotion) return;
    var steps = Array.prototype.slice.call(story.querySelectorAll("[data-zoom-step]"));
    var stage = story.querySelector(".zoom-story-stage");
    if (!steps.length || !stage) return;
    story.classList.add("is-live");
    story.style.setProperty("--steps", steps.length);
    var current = -1;
    var show = function (i) {
      if (i === current) return;
      current = i;
      steps.forEach(function (s, n) { s.classList.toggle("is-current", n === i); });
      var s = i < 0 ? null : steps[i];
      stage.style.setProperty("--zx", s ? s.getAttribute("data-x") : "50%");
      stage.style.setProperty("--zy", s ? s.getAttribute("data-y") : "50%");
      stage.style.setProperty("--zs", s ? s.getAttribute("data-s") : 1);
    };
    var frame = 0;
    var update = function () {
      frame = 0;
      var box = story.getBoundingClientRect();
      var travel = Math.max(1, box.height - window.innerHeight);
      var p = Math.min(1, Math.max(0, -box.top / travel));
      // The first quarter shows the whole face, then one detail per step.
      show(p < 0.12 ? -1 : Math.min(steps.length - 1, Math.floor((p - 0.12) / 0.88 * steps.length)));
    };
    window.addEventListener("scroll", function () {
      if (!frame) frame = requestAnimationFrame(update);
    }, { passive: true });
    update();
  });

  // --- B. Photo morph: a link with [data-morph] names its photo "hero-photo" just before the
  // page changes; the next page's main photo carries the same name ([data-morph-target]), so
  // the browser glides one into the other (cross-document View Transitions; elsewhere the page
  // simply changes).
  if (!reduceMotion) {
    document.addEventListener("click", function (event) {
      var link = event.target.closest("a[href]");
      if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey) return;
      var card = link.closest("[data-morph]");
      var img = card && card.querySelector("img");
      if (!img) return;
      document.querySelectorAll("[data-morph] img").forEach(function (other) {
        other.style.viewTransitionName = "";
      });
      img.style.viewTransitionName = "hero-photo";
    });
    // Coming back (browser Back), forget the name so the page doesn't keep it.
    window.addEventListener("pageshow", function () {
      document.querySelectorAll("[data-morph] img").forEach(function (img) {
        img.style.viewTransitionName = "";
      });
    });
  }

  // --- C. Fabric zoom: [data-zoom] around a photo. Click or tap to magnify, move the pointer
  // (or drag a finger) to look around, click again or press Escape to zoom out. A real button
  // inside it ([data-zoom-toggle]) makes it work from the keyboard too.
  document.querySelectorAll("[data-zoom]").forEach(function (box) {
    var toggle = box.querySelector("[data-zoom-toggle]");
    var aim = function (x, y) {
      var r = box.getBoundingClientRect();
      box.style.setProperty("--ox", Math.min(100, Math.max(0, (x - r.left) / r.width * 100)) + "%");
      box.style.setProperty("--oy", Math.min(100, Math.max(0, (y - r.top) / r.height * 100)) + "%");
    };
    var set = function (on, x, y) {
      if (on && x !== undefined) aim(x, y);
      if (!on) { box.style.setProperty("--ox", "50%"); box.style.setProperty("--oy", "50%"); }
      box.classList.toggle("is-zoomed", on);
      if (toggle) toggle.setAttribute("aria-pressed", on ? "true" : "false");
    };
    box.addEventListener("click", function (event) {
      if (event.target.closest("[data-zoom-toggle]")) return;
      set(!box.classList.contains("is-zoomed"), event.clientX, event.clientY);
    });
    box.addEventListener("pointermove", function (event) {
      if (box.classList.contains("is-zoomed")) aim(event.clientX, event.clientY);
    });
    box.addEventListener("mouseleave", function () { if (finePointer) set(false); });
    if (toggle) {
      toggle.addEventListener("click", function () {
        set(!box.classList.contains("is-zoomed"));
      });
    }
    box.addEventListener("keydown", function (event) {
      if (event.key === "Escape") set(false);
    });
  });

  // --- D. Fly-to-cart: a form with [data-fly-to-cart]. When every option is chosen, a copy of
  // the photo ([data-fly-image]) flies to the cart button ([data-cart-target]) before the form
  // is sent. If something is missing, the form is sent straight away and the page explains.
  document.querySelectorAll("form[data-fly-to-cart]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (reduceMotion || form.dataset.flying) return;
      // Only animate when every required option is chosen; otherwise the server explains.
      var complete = Array.prototype.every.call(form.querySelectorAll("fieldset[data-required]"), function (set) {
        return !!set.querySelector("input:checked");
      });
      var marked = document.querySelector("[data-fly-image]");
      var source = marked && (marked.tagName === "IMG" ? marked : marked.querySelector("img"));
      var target = Array.prototype.find.call(document.querySelectorAll("[data-cart-target]"), function (el) {
        var r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
      });
      if (!complete || !source || !target) return;
      event.preventDefault();
      form.dataset.flying = "1";
      var from = source.getBoundingClientRect();
      var to = target.getBoundingClientRect();
      var copy = source.cloneNode(false);
      copy.removeAttribute("srcset");
      copy.src = source.currentSrc || source.src;
      copy.alt = "";
      copy.className = "fly-to-cart";
      var size = Math.min(from.width, 160);
      copy.style.width = size + "px";
      copy.style.height = size * 1.25 + "px";
      copy.style.left = (from.left + from.width / 2 - size / 2) + "px";
      copy.style.top = Math.max(8, from.top + from.height / 2 - size * 0.625) + "px";
      document.body.appendChild(copy);
      var dx = to.left + to.width / 2 - (parseFloat(copy.style.left) + size / 2);
      var dy = to.top + to.height / 2 - (parseFloat(copy.style.top) + size * 0.625);
      requestAnimationFrame(function () {
        copy.style.transform = "translate(" + dx + "px," + dy + "px) scale(0.12)";
        copy.style.opacity = "0.4";
      });
      setTimeout(function () {
        target.classList.add("cart-bump");
        form.submit();
      }, 650);
    });
  });

  // --- E. Stacking steps: each step pins a little lower than the one before.
  document.querySelectorAll(".stack-steps").forEach(function (list) {
    Array.prototype.forEach.call(list.children, function (item, i) {
      item.style.setProperty("--i", i);
    });
  });

  // --- H. Before/after: [data-compare] with an <input type=range>. Dragging anywhere on the
  // photo or using the arrow keys moves the divider; the range keeps it accessible.
  document.querySelectorAll("[data-compare]").forEach(function (box) {
    var range = box.querySelector("input[type=range]");
    if (!range) return;
    var sync = function () { box.style.setProperty("--split", range.value + "%"); };
    range.addEventListener("input", sync);
    sync();
  });
})();
