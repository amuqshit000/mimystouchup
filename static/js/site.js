// Small progressive enhancements. The site works without JavaScript.
(function () {
  "use strict";
  document.documentElement.classList.add("js");
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function pad(n) { return (n < 10 ? "0" : "") + n; }

  // Print buttons (hidden without JavaScript, where the browser's own print still works).
  document.querySelectorAll("[data-print]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () { window.print(); });
  });

  // data-hide-when-checked="fieldName": hide a group while that checkbox is ticked.
  document.querySelectorAll("[data-hide-when-checked]").forEach(function (group) {
    var form = group.closest("form");
    var box = form && form.querySelector('[name="' + group.getAttribute("data-hide-when-checked") + '"]');
    if (!box) return;
    var sync = function () { group.hidden = box.checked; };
    box.addEventListener("change", sync);
    sync();
  });

  // Copy buttons: data-copy-target="<id of a textarea or input>". Hidden without JavaScript.
  var copyStatus = null;
  document.querySelectorAll("[data-copy-target]").forEach(function (button) {
    button.hidden = false;
    var original = button.textContent;
    button.addEventListener("click", function () {
      var field = document.getElementById(button.getAttribute("data-copy-target"));
      if (!field) return;
      var done = function () {
        button.textContent = button.getAttribute("data-copied-label") || original;
        if (!copyStatus) {
          copyStatus = document.createElement("p");
          copyStatus.className = "sr-only";
          copyStatus.setAttribute("role", "status");
          document.body.appendChild(copyStatus);
        }
        copyStatus.textContent = button.textContent;
        setTimeout(function () { button.textContent = original; }, 2500);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(field.value).then(done, function () {
          field.select(); document.execCommand("copy"); done();
        });
      } else {
        field.select(); document.execCommand("copy"); done();
      }
    });
  });

  // Close the mobile menu when clicking outside it or pressing Escape.
  document.addEventListener("click", function (event) {
    document.querySelectorAll("details[data-menu][open]").forEach(function (menu) {
      if (!menu.contains(event.target)) menu.removeAttribute("open");
    });
  });
  // Filter chips swapped by htmx: keep aria-current on the chosen chip.
  document.addEventListener("click", function (event) {
    var chip = event.target.closest("[data-filter]");
    if (!chip) return;
    chip.parentElement.querySelectorAll("[data-filter]").forEach(function (c) {
      c.removeAttribute("aria-current");
    });
    chip.setAttribute("aria-current", "true");
  });

  // Conditional sections: data-show-when="fieldName=value". Without JS everything stays visible.
  function updateConditional(root) {
    (root || document).querySelectorAll("[data-show-when]").forEach(function (section) {
      var rule = section.getAttribute("data-show-when").split("=");
      var form = section.closest("form");
      if (!form) return;
      var checked = form.querySelector('[name="' + rule[0] + '"]:checked');
      var show = checked ? checked.value === rule[1] : false;
      section.hidden = !show;
      section.querySelectorAll("input, select, textarea").forEach(function (el) {
        el.disabled = !show;
      });
    });
  }
  document.addEventListener("change", function (event) {
    if (event.target.matches("input[type=radio]")) updateConditional(event.target.form);
  });
  document.addEventListener("DOMContentLoaded", function () {
    updateConditional(document);
    var summary = document.querySelector("[data-autofocus]");
    if (summary) summary.focus();
  });

  // Chat: keep the newest message in view, and clear the composer after a successful send.
  function scrollChat(force) {
    document.querySelectorAll("[data-chat-scroll]").forEach(function (box) {
      var nearBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 120;
      if (force || nearBottom) box.scrollTop = box.scrollHeight;
    });
  }
  document.addEventListener("DOMContentLoaded", function () { scrollChat(true); });
  document.addEventListener("htmx:oobAfterSwap", function () { scrollChat(false); });
  document.addEventListener("htmx:afterRequest", function (event) {
    var form = event.detail.elt;
    if (!form.matches || !form.matches("form[data-reset-on-success]")) return;
    var xhr = event.detail.xhr;
    if (event.detail.successful && xhr && xhr.getResponseHeader("HX-Trigger")) {
      form.reset();
      setTimeout(function () { scrollChat(true); }, 300);
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    document.querySelectorAll("details[data-menu][open]").forEach(function (menu) {
      menu.removeAttribute("open");
      menu.querySelector("summary").focus();
    });
  });

  // --- Carousels: [data-carousel] > [data-track] (scroll-snap) + [data-controls] ----------
  // The track scrolls by touch, trackpad or keyboard without JavaScript; this adds the arrows
  // and the "01 / 06" counter, and keeps them in sync with the scroll position. Full-width
  // tracks (.carousel-bleed) centre the current slide; with data-3d the side slides swing back
  // like a coverflow.
  document.querySelectorAll("[data-carousel]").forEach(function (carousel) {
    var track = carousel.querySelector("[data-track]");
    var controls = carousel.querySelector("[data-controls]");
    if (!track) return;
    var items = Array.prototype.slice.call(track.children);
    var centred = track.classList.contains("carousel-bleed");
    var coverflow = track.hasAttribute("data-3d") && !reduceMotion;
    var prev = controls && controls.querySelector("[data-prev]");
    var next = controls && controls.querySelector("[data-next]");
    var count = controls && controls.querySelector("[data-count]");
    if (controls && items.length > 1) controls.hidden = false;
    // Position of an item within the scrolled content.
    function left(item) {
      return item.getBoundingClientRect().left - track.getBoundingClientRect().left + track.scrollLeft;
    }
    function current() {
      var anchor = centred ? track.scrollLeft + track.clientWidth / 2 : track.scrollLeft;
      var best = 0, bestDistance = Infinity;
      items.forEach(function (item, i) {
        var at = centred ? left(item) + item.offsetWidth / 2 : left(item);
        var d = Math.abs(at - anchor);
        if (d < bestDistance) { bestDistance = d; best = i; }
      });
      return best;
    }
    function atEnd() { return track.scrollLeft + track.clientWidth >= track.scrollWidth - 4; }
    function update() {
      if (coverflow) {
        var middle = track.scrollLeft + track.clientWidth / 2;
        items.forEach(function (item) {
          var d = (left(item) + item.offsetWidth / 2 - middle) / item.offsetWidth;
          d = Math.max(-1.4, Math.min(1.4, d));
          item.style.setProperty("--d", d.toFixed(3));
          item.style.setProperty("--ad", Math.min(1, Math.abs(d)).toFixed(3));
        });
      }
      if (!controls || items.length < 2) return;
      var i = (!centred && atEnd()) ? items.length - 1 : current();
      if (count) count.textContent = pad(i + 1) + " / " + pad(items.length);
      if (prev) prev.disabled = track.scrollLeft <= 4;
      if (next) next.disabled = atEnd();
    }
    function go(step) {
      var i = Math.max(0, Math.min(items.length - 1, current() + step));
      var target = centred ? left(items[i]) + items[i].offsetWidth / 2 - track.clientWidth / 2
                           : left(items[i]);
      track.scrollTo({ left: target, behavior: reduceMotion ? "auto" : "smooth" });
    }
    if (prev) prev.addEventListener("click", function () { go(-1); });
    if (next) next.addEventListener("click", function () { go(1); });
    // Clicking a side slide of a coverflow brings it to the centre.
    if (coverflow) {
      items.forEach(function (item, i) {
        item.addEventListener("click", function (event) {
          var c = current();
          if (i !== c) { event.preventDefault(); go(i - c); }
        });
      });
    }
    track.addEventListener("keydown", function (event) {
      if (event.key === "ArrowRight") { event.preventDefault(); go(1); }
      if (event.key === "ArrowLeft") { event.preventDefault(); go(-1); }
    });
    var ticking = false;
    track.addEventListener("scroll", function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () { ticking = false; update(); });
    });
    window.addEventListener("resize", update);
    update();
  });

  // --- Hero slideshow: [data-slideshow] > [data-slides] children change in turn ------------
  // Autoplays (not for reduced motion), pauses on hover, focus or the pause button, and can be
  // stepped with the arrows. Without JavaScript the first slide is shown.
  // Options: data-effect="slices" (the next photo arrives in vertical strips), [data-words]
  // (a giant word per slide that rolls), [data-next-thumb]/[data-next-name] (preview of the
  // next slide), [data-bar] (autoplay progress line).
  document.querySelectorAll("[data-slideshow]").forEach(function (show) {
    var holder = show.querySelector("[data-slides]");
    if (!holder) return;
    var slides = Array.prototype.slice.call(holder.children);
    var controls = show.querySelector("[data-controls]");
    var count = show.querySelector("[data-count]");
    var caption = show.querySelector("[data-caption]");
    var pauseButton = show.querySelector("[data-pause]");
    var words = show.querySelector("[data-words]");
    var nextThumb = show.querySelector("[data-next-thumb]");
    var nextName = show.querySelector("[data-next-name]");
    var bar = show.querySelector("[data-bar]");
    var slices = show.getAttribute("data-effect") === "slices" && !reduceMotion;
    var interval = parseInt(show.getAttribute("data-interval"), 10) || 6000;
    var index = 0, timer = null, paused = reduceMotion, hovering = false, busy = false;
    holder.classList.add("is-ready");
    if (words) words.classList.add("is-ready");
    if (bar) bar.style.setProperty("--interval", interval + "ms");
    function imgOf(i) { return slides[i].querySelector("img"); }
    function render(previous) {
      slides.forEach(function (slide, i) {
        if (i === index) {
          slide.setAttribute("data-active", "");
          slide.removeAttribute("aria-hidden");
        } else {
          slide.removeAttribute("data-active");
          slide.setAttribute("aria-hidden", "true");
        }
      });
      if (words) {
        Array.prototype.forEach.call(words.children, function (word, i) {
          word.classList.toggle("is-active", i === index);
          word.classList.toggle("is-past", i === previous);
        });
      }
      var next = (index + 1) % slides.length;
      if (nextThumb && imgOf(next)) {
        nextThumb.src = imgOf(next).currentSrc || imgOf(next).src;
      }
      if (nextName) nextName.textContent = slides[next].getAttribute("data-label") || "";
      if (count) count.textContent = pad(index + 1) + " / " + pad(slides.length);
      if (caption) caption.textContent = slides[index].getAttribute("data-label") || "";
    }
    // Lay the incoming photo over the stage as vertical strips that slide in, then swap.
    function sliceTo(target, done) {
      var img = imgOf(target);
      var stage = holder.parentElement;
      if (!img || !stage) { done(); return; }
      var go = function () {
        var width = stage.clientWidth, n = width < 640 ? 6 : 9, strip = width / n;
        var layer = document.createElement("div");
        layer.className = "slices";
        layer.setAttribute("aria-hidden", "true");
        for (var i = 0; i < n; i++) {
          var cell = document.createElement("div");
          var copy = document.createElement("img");
          copy.src = img.currentSrc || img.src;
          copy.alt = "";
          copy.style.width = width + "px";
          copy.style.left = -(i * strip) + "px";
          copy.style.setProperty("--i", i);
          cell.appendChild(copy);
          layer.appendChild(cell);
        }
        holder.after(layer);
        stage.classList.add("is-slicing");
        var last = layer.lastChild.firstChild;
        var finish = function () { done(); layer.remove(); stage.classList.remove("is-slicing"); };
        last.addEventListener("animationend", finish, { once: true });
        setTimeout(function () { if (layer.isConnected) finish(); }, 2500);
      };
      if (img.complete && img.naturalWidth) { go(); }
      else if (img.decode) { img.loading = "eager"; img.decode().then(go, done); }
      else { done(); }
    }
    function step(n) {
      if (busy) return;
      var previous = index;
      var target = (index + n + slides.length) % slides.length;
      if (!slices) { index = target; render(previous); return; }
      busy = true;
      sliceTo(target, function () { index = target; render(previous); busy = false; });
      // The word and counter move with the strips.
      if (words) {
        Array.prototype.forEach.call(words.children, function (word, i) {
          word.classList.toggle("is-active", i === target);
          word.classList.toggle("is-past", i === previous);
        });
      }
    }
    function restartBar(running) {
      if (!bar) return;
      bar.classList.remove("is-running");
      if (running) { void bar.offsetWidth; bar.classList.add("is-running"); }
    }
    function schedule() {
      clearTimeout(timer);
      var running = !paused && !hovering && slides.length > 1;
      restartBar(running);
      if (running) {
        timer = setTimeout(function () { step(1); schedule(); }, interval);
      }
    }
    function setPaused(value) {
      paused = value;
      if (pauseButton) {
        pauseButton.setAttribute("aria-pressed", paused ? "true" : "false");
        var label = pauseButton.querySelector("[data-pause-label]");
        if (label) label.textContent = pauseButton.getAttribute(paused ? "data-play" : "data-stop");
      }
      schedule();
    }
    if (slides.length < 2) { render(); return; }
    if (controls) controls.hidden = false;
    show.querySelectorAll("[data-show-when-js]").forEach(function (el) { el.hidden = false; });
    show.querySelectorAll("[data-prev]").forEach(function (b) {
      b.addEventListener("click", function () { step(-1); schedule(); });
    });
    show.querySelectorAll("[data-next]").forEach(function (b) {
      b.addEventListener("click", function () { step(1); schedule(); });
    });
    if (pauseButton) pauseButton.addEventListener("click", function () { setPaused(!paused); });
    show.addEventListener("mouseenter", function () { hovering = true; schedule(); });
    show.addEventListener("mouseleave", function () { hovering = false; schedule(); });
    show.addEventListener("focusin", function () { hovering = true; schedule(); });
    show.addEventListener("focusout", function () { hovering = false; schedule(); });
    document.addEventListener("visibilitychange", function () {
      hovering = document.hidden; schedule();
    });
    // Fetch the other photos once the page has loaded, so transitions never wait.
    window.addEventListener("load", function () {
      slides.forEach(function (slide) {
        var img = slide.querySelector("img");
        if (img) img.loading = "eager";
      });
      render();
    });
    render();
    setPaused(paused);
  });

  // --- Motion ---------------------------------------------------------------------------
  // Scroll-linked and reveal effects. All are decorative: content is readable without
  // JavaScript, and nothing moves for people who ask for reduced motion.
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var lang = (document.documentElement.lang || "en").toLowerCase();

  // Split headings into words, and (for English) letters, so they can rise into place.
  // The heading keeps its full text as its accessible name.
  function splitHeading(el) {
    if (el.hasAttribute("data-split-done")) return;
    el.setAttribute("data-split-done", "");
    var byWord = el.getAttribute("data-split") === "words" || lang.indexOf("en") !== 0;
    // Line breaks become spaces, so "The art of<br>bridal beauty" reads correctly.
    var copy = el.cloneNode(true);
    copy.querySelectorAll("br").forEach(function (br) { br.replaceWith(" "); });
    el.setAttribute("aria-label", copy.textContent.replace(/\s+/g, " ").trim());
    el.style.setProperty("--step", byWord ? "70ms" : "26ms");
    var i = 0;
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (part) {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(" ")); return; }
        var unit = document.createElement("span");
        unit.className = "split-unit";
        unit.setAttribute("aria-hidden", "true");
        (byWord ? [part] : Array.from(part)).forEach(function (piece) {
          var span = document.createElement("span");
          span.textContent = piece;
          span.style.setProperty("--i", i++);
          unit.appendChild(span);
        });
        frag.appendChild(unit);
      });
      node.parentNode.replaceChild(frag, node);
    });
  }

  var revealSelector = "[data-reveal], [data-split], [data-unveil], [data-stagger], [data-tilt-in]";
  var observer = null;
  if ("IntersectionObserver" in window && !reduceMotion) {
    observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
  }

  function tilt(card) {
    if (card.hasAttribute("data-tilt-on")) return;
    card.setAttribute("data-tilt-on", "");
    card.addEventListener("pointermove", function (event) {
      var box = card.getBoundingClientRect();
      var x = (event.clientX - box.left) / box.width - 0.5;
      var y = (event.clientY - box.top) / box.height - 0.5;
      card.classList.add("is-tilting");
      card.style.setProperty("--rx", (x * 8).toFixed(2) + "deg");
      card.style.setProperty("--ry", (-y * 8).toFixed(2) + "deg");
    });
    card.addEventListener("pointerleave", function () {
      card.classList.remove("is-tilting");
      card.style.setProperty("--rx", "0deg");
      card.style.setProperty("--ry", "0deg");
    });
  }

  function magnetic(button) {
    if (button.classList.contains("is-magnetic")) return;
    button.classList.add("is-magnetic");
    button.addEventListener("pointermove", function (event) {
      var box = button.getBoundingClientRect();
      var x = event.clientX - box.left - box.width / 2;
      var y = event.clientY - box.top - box.height / 2;
      // A gentle lean (at most 3px), so the button never runs away from the cursor.
      var clamp = function (v) { return Math.max(-3, Math.min(3, v)); };
      button.style.setProperty("--mx", clamp(x * 0.06).toFixed(1) + "px");
      button.style.setProperty("--my", clamp(y * 0.08).toFixed(1) + "px");
    });
    button.addEventListener("pointerleave", function () {
      button.style.setProperty("--mx", "0px");
      button.style.setProperty("--my", "0px");
    });
  }

  // Set things up inside `root` (the page, or content swapped in by htmx).
  function initMotion(root) {
    root.querySelectorAll("[data-split]").forEach(splitHeading);
    root.querySelectorAll("[data-stagger]").forEach(function (list) {
      Array.prototype.forEach.call(list.children, function (child, i) {
        child.style.setProperty("--i", Math.min(i, 8));
      });
    });
    var targets = root.querySelectorAll(revealSelector);
    if (root.matches && root.matches(revealSelector)) targets = [root].concat(Array.from(targets));
    Array.prototype.forEach.call(targets, function (el) {
      if (observer) observer.observe(el); else el.classList.add("is-visible");
    });
    if (finePointer && !reduceMotion) {
      root.querySelectorAll("[data-tilt]").forEach(tilt);
      root.querySelectorAll("[data-magnetic]").forEach(magnetic);
    }
  }
  initMotion(document);
  document.addEventListener("htmx:afterSwap", function (event) { initMotion(event.detail.target); });

  // Depth scenes: layers inside [data-depth-scene] drift with the pointer (3D parallax).
  document.querySelectorAll("[data-depth]").forEach(function (layer) {
    layer.style.setProperty("--depth", parseFloat(layer.getAttribute("data-depth")) || 1);
  });
  if (finePointer && !reduceMotion) {
    document.querySelectorAll("[data-depth-scene]").forEach(function (scene) {
      var frame = 0;
      scene.addEventListener("pointermove", function (event) {
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(function () {
          var box = scene.getBoundingClientRect();
          scene.style.setProperty("--tx", ((event.clientX - box.left) / box.width * 2 - 1).toFixed(3));
          scene.style.setProperty("--ty", ((event.clientY - box.top) / box.height * 2 - 1).toFixed(3));
        });
      });
      scene.addEventListener("pointerleave", function () {
        scene.style.setProperty("--tx", 0);
        scene.style.setProperty("--ty", 0);
      });
    });
  }

  // The sticky header's height, for pinned sections below it.
  var header = document.querySelector("body > header");
  function measureHeader() {
    if (header) {
      document.documentElement.style.setProperty("--header-h", header.offsetHeight + "px");
    }
  }
  measureHeader();
  window.addEventListener("resize", measureHeader);

  // Scroll-linked effects, updated once per frame.
  var progressBar = document.querySelector("[data-scroll-progress]");
  var parallax = reduceMotion ? [] : Array.from(document.querySelectorAll("[data-parallax]"));
  var curtains = reduceMotion ? [] : Array.from(document.querySelectorAll("[data-curtain]"));
  var fans = Array.from(document.querySelectorAll("[data-fan]"));
  fans.forEach(function (fan) {
    var cards = Array.from(fan.querySelectorAll("[data-fan-card]"));
    var middle = (cards.length - 1) / 2;
    cards.forEach(function (card, i) { card.style.setProperty("--k", i - middle); });
    if (!reduceMotion) fan.querySelector(".fan").classList.add("is-live");
    if (reduceMotion) fan.style.setProperty("--p", 1);
  });
  var ticking = false;
  function onScroll() {
    ticking = false;
    var vh = window.innerHeight;
    if (header) header.classList.toggle("is-scrolled", window.scrollY > 12);
    updateDrift(vh);
    if (progressBar) {
      var max = document.documentElement.scrollHeight - vh;
      progressBar.style.setProperty("--scroll", max > 0 ? (window.scrollY / max).toFixed(4) : 0);
    }
    parallax.forEach(function (el) {
      var box = el.getBoundingClientRect();
      if (box.bottom < -200 || box.top > vh + 200) return;
      var speed = parseFloat(el.getAttribute("data-parallax")) || 0.15;
      var offset = (box.top + box.height / 2 - vh / 2) * -speed;
      el.style.setProperty("--py", offset.toFixed(1) + "px");
    });
    curtains.forEach(function (stage) {
      // How far the following content has covered the pinned hero (0 to 1).
      var next = stage.nextElementSibling;
      if (!next) return;
      if (getComputedStyle(stage).position !== "sticky") {
        stage.style.setProperty("--cover", 0);
        return;
      }
      var box = stage.getBoundingClientRect();
      var cover = 1 - (next.getBoundingClientRect().top - box.top) / Math.max(box.height, 1);
      stage.style.setProperty("--cover", Math.max(0, Math.min(1, cover)).toFixed(3));
    });
    if (!reduceMotion) {
      fans.forEach(function (fan) {
        // 0 while the section enters, 1 once it has scrolled about one screen.
        var box = fan.getBoundingClientRect();
        var travel = Math.max(box.height - vh * 0.6, vh * 0.5);
        var p = (vh * 0.75 - box.top) / travel;
        fan.style.setProperty("--p", Math.max(0, Math.min(1, p)).toFixed(3));
      });
    }
  }
  // Photo rows that slide sideways with the page: each row starts centred and travels by
  // up to half its overflow, in its own direction, as its section crosses the screen.
  // data-drift-range="120" caps the travel to ±120px (for long, calm strips).
  var driftRows = reduceMotion ? [] : Array.from(document.querySelectorAll("[data-drift]"));
  function updateDrift(vh) {
    driftRows.forEach(function (row) {
      var box = row.getBoundingClientRect();
      if (box.bottom < -100 || box.top > vh + 100) return;
      var overflow = Math.max(0, row.scrollWidth - window.innerWidth);
      var p = (box.top + box.height / 2 - vh / 2) / (vh / 2 + box.height / 2); // 1 .. -1
      var dir = parseFloat(row.getAttribute("data-drift")) || 1;
      var reach = overflow / 2;
      var cap = parseFloat(row.getAttribute("data-drift-range"));
      if (cap) reach = Math.min(reach, cap);
      var dx = -overflow / 2 + dir * p * reach;
      row.style.setProperty("--dx", dx.toFixed(1) + "px");
    });
  }

  // Scroll speed, smoothed: leans [data-velocity] rows and streaks the ambient light.
  var lastY = window.scrollY, velocity = 0, velocityFrame = 0;
  var leaners = reduceMotion ? [] : Array.from(document.querySelectorAll("[data-velocity]"));
  function settleVelocity() {
    var y = window.scrollY;
    velocity = velocity * 0.82 + (y - lastY) * 0.18;
    lastY = y;
    var skew = Math.max(-5, Math.min(5, velocity * -0.12));
    leaners.forEach(function (el) { el.style.setProperty("--skew", skew.toFixed(2) + "deg"); });
    if (Math.abs(velocity) > 0.05) {
      velocityFrame = requestAnimationFrame(settleVelocity);
    } else {
      velocity = 0;
      velocityFrame = 0;
      leaners.forEach(function (el) { el.style.setProperty("--skew", "0deg"); });
    }
  }
  window.addEventListener("scroll", function () {
    if (!velocityFrame && !reduceMotion) velocityFrame = requestAnimationFrame(settleVelocity);
  }, { passive: true });

  // Ambient light: glowing dust at different depths that streams past as you scroll (and
  // stretches into streaks when you scroll fast), plus large soft light leaks that drift with
  // the scroll position. Off for reduced motion; paused while the tab is hidden.
  var ambient = document.querySelector("[data-ambient]");
  if (ambient && ambient.getContext && !reduceMotion) {
    ambient.hidden = false;
    var ctx = ambient.getContext("2d");
    var styles = getComputedStyle(document.body);
    var gold = styles.getPropertyValue("--gold").trim() || "#d4b07a";
    var blush = styles.getPropertyValue("--highlight").trim() || "#d9a9a1";
    var dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    var W = 0, H = 0, dust = [], leaks = [];
    var rgb = function (hex) {
      var n = parseInt(hex.replace("#", ""), 16);
      return [(n >> 16) & 255, (n >> 8) & 255, n & 255].join(",");
    };
    var colours = [rgb(gold), rgb(blush), "255,240,225"];
    function resize() {
      W = window.innerWidth; H = window.innerHeight;
      ambient.width = W * dpr; ambient.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = W < 640 ? 26 : 55;
      dust = [];
      for (var i = 0; i < count; i++) {
        var z = 0.25 + Math.random() * 0.75;
        dust.push({ x: Math.random() * W, y: Math.random() * H, z: z,
                    r: 0.6 + z * 2, a: 0.12 + z * 0.35, c: colours[i % 3],
                    drift: (Math.random() - 0.5) * 0.15, phase: Math.random() * 6.28 });
      }
      leaks = [
        { x: 0.15, y: 0.25, r: 0.55, c: colours[0], speed: 0.9 },
        { x: 0.85, y: 0.65, r: 0.5, c: colours[1], speed: -0.7 },
        { x: 0.5, y: 1.0, r: 0.6, c: colours[0], speed: 0.5 },
      ];
    }
    resize();
    window.addEventListener("resize", resize);
    var prevY = window.scrollY, running = true, t = 0;
    function frame() {
      if (!running) return;
      t += 1;
      var y = window.scrollY, dy = y - prevY;
      prevY = y;
      var max = Math.max(1, document.documentElement.scrollHeight - H);
      var progress = y / max;
      ctx.clearRect(0, 0, W, H);
      // Light leaks: big, faint, moving with the scroll position.
      leaks.forEach(function (leak, i) {
        var lx = (leak.x + Math.sin(progress * 6.28 * leak.speed + i) * 0.18) * W;
        var ly = ((leak.y - progress * leak.speed * 0.8) % 1.2 + 1.2) % 1.2 * H;
        var radius = leak.r * Math.max(W, H);
        var g = ctx.createRadialGradient(lx, ly, 0, lx, ly, radius);
        g.addColorStop(0, "rgba(" + leak.c + ",0.08)");
        g.addColorStop(1, "rgba(" + leak.c + ",0)");
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, W, H);
      });
      // Dust: nearer motes move more with the scroll, like depth.
      dust.forEach(function (m) {
        m.y -= dy * m.z * 0.55 + 0.12 * m.z;
        m.x += m.drift + Math.sin(t * 0.01 + m.phase) * 0.08;
        if (m.y < -20) { m.y = H + 20; m.x = Math.random() * W; }
        if (m.y > H + 20) { m.y = -20; m.x = Math.random() * W; }
        if (m.x < -20) m.x = W + 20;
        if (m.x > W + 20) m.x = -20;
        var twinkle = 0.75 + Math.sin(t * 0.03 + m.phase) * 0.25;
        var streak = Math.min(60, Math.abs(dy) * m.z * 0.9);
        ctx.fillStyle = "rgba(" + m.c + "," + (m.a * twinkle).toFixed(3) + ")";
        ctx.shadowColor = "rgba(" + m.c + ",0.9)";
        ctx.shadowBlur = 8 * m.z;
        if (streak > 1.5) {
          ctx.beginPath();
          ctx.ellipse(m.x, m.y + (dy > 0 ? streak / 2 : -streak / 2), m.r, m.r + streak / 2, 0, 0, 6.283);
          ctx.fill();
        } else {
          ctx.beginPath();
          ctx.arc(m.x, m.y, m.r, 0, 6.283);
          ctx.fill();
        }
      });
      ctx.shadowBlur = 0;
      requestAnimationFrame(frame);
    }
    document.addEventListener("visibilitychange", function () {
      running = !document.hidden;
      if (running) { prevY = window.scrollY; requestAnimationFrame(frame); }
    });
    requestAnimationFrame(frame);
  }

  function requestScroll() {
    if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
  }
  window.addEventListener("scroll", requestScroll, { passive: true });
  window.addEventListener("resize", requestScroll);
  onScroll();

  // --- Live-update failures: tell the customer and offer to try again ----------------------
  // htmx swaps nothing on a network or server error, so without this a tap would silently do
  // nothing. The notice is in base.html (translated); this fills it in and wires "Try again".
  var toast = document.querySelector("[data-net-toast]");
  if (toast) {
    var lastFailed = null;
    var showToast = function (kind, elt) {
      lastFailed = elt;
      toast.querySelector("[data-net-text]").textContent = toast.getAttribute("data-" + kind);
      toast.hidden = false;
    };
    document.addEventListener("htmx:sendError", function (e) { showToast("offline", e.detail.elt); });
    document.addEventListener("htmx:responseError", function (e) { showToast("server", e.detail.elt); });
    document.addEventListener("htmx:beforeRequest", function () { toast.hidden = true; });
    toast.querySelector("[data-net-close]").addEventListener("click", function () { toast.hidden = true; });
    toast.querySelector("[data-net-retry]").addEventListener("click", function () {
      toast.hidden = true;
      var elt = lastFailed;
      if (!elt || !elt.isConnected) { window.location.reload(); return; }
      var form = elt.closest("form");
      if (form && (elt === form || form.getAttribute("hx-trigger") === "change")) {
        htmx.trigger(form, form.getAttribute("hx-trigger") === "change" ? "change" : "submit");
      } else {
        elt.click();
      }
    });
  }

  // In-page updates (cart, calendar, filters) replace a block of the page. While the old block is
  // gone the browser's scroll anchoring can latch onto the footer and jump far down the page,
  // so keep the reader exactly where they were.
  var keepY = null;
  document.addEventListener("htmx:beforeSwap", function () { keepY = window.scrollY; });
  document.addEventListener("htmx:afterSwap", function () {
    if (keepY !== null) {
      if (window.__lenis) { window.__lenis.scrollTo(keepY, { immediate: true }); }
      else { window.scrollTo(0, keepY); }
      keepY = null;
    }
  });

  // A form re-shown with errors after a POST (e.g. Ferry "add to cart") sits at the POST URL;
  // put the page's own address back so a refresh doesn't resend the form.
  var replaceUrl = document.querySelector("[data-replace-url]");
  if (replaceUrl && window.history.replaceState) {
    window.history.replaceState(null, "", replaceUrl.getAttribute("data-replace-url"));
  }
})();
