/* ===================================================================
   Ship-Traffic · page interactions
   All figures come from results/tables/ in the repository.
   =================================================================== */
(function () {
  'use strict';

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fmt = function (n, dec) {
    return Number(n).toLocaleString('en-US', {
      minimumFractionDigits: dec || 0,
      maximumFractionDigits: dec || 0
    });
  };
  var pct = function (v) { return (v * 100).toFixed(1) + '%'; };

  /* ---------------- nav ---------------- */
  var nav = document.getElementById('nav');
  var progress = document.getElementById('progress');
  var links = Array.prototype.slice.call(document.querySelectorAll('.nav-links a'));
  var sections = links.map(function (a) {
    return document.querySelector(a.getAttribute('href'));
  });
  var heroIn = document.querySelector('.hero-in');
  var navScore = document.getElementById('navScore');
  var resultsSec = document.getElementById('results');

  function parallax(y) {
    if (heroIn && y > heroIn.offsetTop + heroIn.offsetHeight + 200) return;
    if (heroIn) {
      heroIn.style.transform = 'translate3d(0,' + (-y * 0.05).toFixed(1) + 'px,0)';
      // on small screens the hero is taller than the viewport: fade only once its end is on screen
      var extra = Math.max(heroIn.offsetTop + heroIn.offsetHeight - window.innerHeight, 0);
      var past = Math.max(y - extra, 0);
      heroIn.style.opacity = Math.min(Math.max(1 - past / (window.innerHeight * 0.9), 0), 1).toFixed(3);
    }
  }

  function onScroll() {
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    var y = h.scrollTop;
    progress.style.width = (max > 0 ? (y / max) * 100 : 0) + '%';
    nav.classList.toggle('scrolled', y > 40);

    var active = -1;
    sections.forEach(function (sec, i) {
      if (sec && sec.getBoundingClientRect().top <= 140) active = i;
    });
    links.forEach(function (a, i) { a.classList.toggle('on', i === active); });

    // the score chip shows while the Results section is on screen
    if (navScore && resultsSec) {
      var r = resultsSec.getBoundingClientRect();
      navScore.classList.toggle('show', r.top < window.innerHeight * 0.6 && r.bottom > 130);
    }
    if (!reduce) parallax(y);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  var navToggle = document.getElementById('navToggle');
  var navLinks = document.querySelector('.nav-links');
  navToggle.addEventListener('click', function () {
    var open = navLinks.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  navLinks.addEventListener('click', function (e) {
    if (e.target.tagName === 'A') {
      navLinks.classList.remove('open');
      navToggle.setAttribute('aria-expanded', 'false');
    }
  });

  /* ---------------- reveal + count-up ---------------- */
  var reveals = document.querySelectorAll('.reveal');

  // siblings enter one after another, not all at once
  function stagger(el) {
    var parent = el.parentElement;
    if (!parent) return;
    var sibs = Array.prototype.filter.call(parent.children, function (c) {
      return c.classList.contains('reveal');
    });
    var idx = sibs.indexOf(el);
    el.style.setProperty('--d', (Math.min(idx, 5) * 80) + 'ms');
  }

  if (reduce || !('IntersectionObserver' in window)) {
    reveals.forEach(function (el) { el.classList.add('in'); });
    document.querySelectorAll('[data-count]').forEach(function (el) {
      el.textContent = fmt(el.dataset.count, +el.dataset.dec || 0);
    });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        stagger(en.target);
        en.target.classList.add('in');
        io.unobserve(en.target);
        if (en.target.id === 'stats') countStats(en.target);
      });
    }, { threshold: 0.01, rootMargin: '0px 0px -40px 0px' });
    reveals.forEach(function (el) { io.observe(el); });

    // safety net: anything already on screen is always shown,
    // even when the observer had no chance to run (background tab, anchor jump).
    function sweep() {
      var vh = window.innerHeight;
      reveals.forEach(function (el) {
        if (el.classList.contains('in')) return;
        var r = el.getBoundingClientRect();
        if (r.bottom > 0 && r.top < vh - 40) {
          stagger(el);
          el.classList.add('in');
          io.unobserve(el);
          if (el.id === 'stats') countStats(el);
        }
      });
    }
    window.addEventListener('scroll', sweep, { passive: true });
    window.addEventListener('resize', sweep);
    document.addEventListener('visibilitychange', sweep);
    [160, 600, 1600, 3200].forEach(function (t) { setTimeout(sweep, t); });
  }

  function animateValue(el, target, dec, dur) {
    if (reduce) { el.textContent = fmt(target, dec); return; }
    var start = performance.now();
    dur = dur || 800;
    function tick(now) {
      var t = Math.min((now - start) / dur, 1);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = fmt(target * eased, dec);
      if (t < 1) requestAnimationFrame(tick);
      else el.textContent = fmt(target, dec);
    }
    requestAnimationFrame(tick);
  }

  function countStats(root) {
    root.querySelectorAll('[data-count]').forEach(function (el) {
      animateValue(el, parseFloat(el.dataset.count), +el.dataset.dec || 0, 950);
    });
  }

  /* ---------------- hero: radar picture -> bright objects -> ships ---------------- */
  (function hero() {
    var radar = document.getElementById('radar');
    var marks = document.getElementById('radarMarks');
    var cap = document.getElementById('radarCap');
    var points = window.HERO_POINTS;
    if (!radar || !points) return;
    var buttons = Array.prototype.slice.call(document.querySelectorAll('#radarSteps button'));
    var CAPS = [
      '12 radar images of the same 20 × 20 km of sea, overlaid. Metal reflects radar strongly, so ships show up bright.',
      'CFAR and morphology mark 92 objects that are brighter than the sea around them. Many are false alarms.',
      'VH confirmation keeps 32 objects as ships and rejects 60. Against manual labels, F1 is 0.91.'
    ];
    marks.innerHTML = points.map(function (p) {
      return '<rect class="' + (p[2] ? 'ship' : 'rejected') + '" x="' + (p[0] - 1.7).toFixed(2) +
        '" y="' + (p[1] - 1.7).toFixed(2) + '" width="3.4" height="3.4"></rect>';
    }).join('');

    function show(i) {
      radar.dataset.stage = i;
      cap.textContent = CAPS[i];
      buttons.forEach(function (b, k) { b.setAttribute('aria-pressed', k === i ? 'true' : 'false'); });
    }
    var timers = [];
    buttons.forEach(function (b, i) {
      b.addEventListener('click', function () {
        timers.forEach(clearTimeout);          // the visitor takes over
        cap.setAttribute('aria-live', 'polite');
        show(i);
      });
    });
    if (reduce) { show(2); return; }
    show(0);                                   // plays once, then rests on the result
    timers.push(setTimeout(function () { show(1); }, 3200));
    timers.push(setTimeout(function () { show(2); }, 6800));
  })();

  /* ---------------- timeline ---------------- */
  var DATES = [
    { d: '2026-07-12', set: 'dev', calm: false, det: 2, tp: 2, fp: 0, fn: 0 },
    { d: '2026-07-24', set: 'dev', calm: false, det: 3, tp: 3, fp: 0, fn: 0 },
    { d: '2026-08-05', set: 'test', calm: false, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-08-17', set: 'test', calm: false, det: 1, tp: 1, fp: 0, fn: 0 },
    { d: '2026-08-29', set: 'dev', calm: false, det: 6, tp: 5, fp: 1, fn: 0 },
    { d: '2026-09-10', set: 'dev', calm: false, det: 4, tp: 3, fp: 0, fn: 0 },
    { d: '2026-09-22', set: 'test', calm: false, det: 1, tp: 1, fp: 0, fn: 0 },
    { d: '2026-10-04', set: 'dev', calm: false, det: 4, tp: 4, fp: 0, fn: 1,
      miss: '1 ship missed: its VH signal is too weak.' },
    { d: '2026-10-16', set: 'test', calm: false, det: 8, tp: 7, fp: 1, fn: 0 },
    { d: '2026-11-09', set: 'test', calm: true, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-11-21', set: 'test', calm: true, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-12-03', set: 'dev', calm: true, det: 3, tp: 3, fp: 0, fn: 3,
      miss: '3 ships missed: two with weak VH and one masked by a very bright ship nearby.' }
  ];

  var timeline = document.getElementById('timeline');
  var tlDetail = document.getElementById('tlDetail');
  var maxDet = Math.max.apply(null, DATES.map(function (x) { return Math.max(x.det, x.fn); }));

  DATES.forEach(function (o, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'tl-item' + (o.set === 'test' ? ' test' : '') + (o.calm ? ' calm' : '');
    b.setAttribute('aria-label', 'Date ' + o.d);
    b.dataset.i = i;
    var h = Math.max((o.det / maxDet) * 100, 4);
    b.innerHTML =
      '<span class="tl-num">' + o.det + '</span>' +
      '<span class="tl-bar" data-h="' + h + '" style="height:0%"></span>' +
      '<span class="tl-date">' + o.d.slice(5) + '</span>' +
      '<span class="tl-dot"></span>';
    b.addEventListener('click', function () { pickDate(i); });
    b.addEventListener('mouseenter', function () { pickDate(i); });
    b.addEventListener('focus', function () { pickDate(i); });
    timeline.appendChild(b);
  });

  var legend = document.createElement('div');
  legend.className = 'tl-legend';
  legend.innerHTML =
    '<span><i></i> Development set</span>' +
    '<span class="u"><i></i> Test set</span>' +
    '<span class="c"><i></i> Very calm sea</span>';
  timeline.insertAdjacentElement('afterend', legend);

  function pickDate(i) {
    var o = DATES[i];
    Array.prototype.forEach.call(timeline.children, function (c, k) {
      c.classList.toggle('on', k === i);
    });
    var none = o.tp + o.fp + o.fn === 0;       // F1 is undefined without ships
    var f1 = none ? 0 : (2 * o.tp) / (2 * o.tp + o.fp + o.fn);
    var badge = o.set === 'test' ? 'Test set' : 'Development set';
    var calm = o.calm ? ' · very calm sea' : '';
    var remark = '';
    if (none) {
      remark = 'No labelled or detected ships on this date.';
    } else if (o.miss) {
      remark = o.miss;
    } else if (o.fp > 0) {
      remark = o.fp + ' false alarm: a piece of a long ship that was split.';
    } else {
      remark = 'All labelled ships detected with no false alarms.';
    }
    tlDetail.innerHTML =
      '<h4>' + o.d + '<em>' + badge + calm + '</em></h4>' +
      '<div class="tl-kpis">' +
        '<span class="tl-kpi">Detections<b>' + o.det + '</b></span>' +
        '<span class="tl-kpi">TP<b>' + o.tp + '</b></span>' +
        '<span class="tl-kpi">FP<b>' + o.fp + '</b></span>' +
        '<span class="tl-kpi">FN<b>' + o.fn + '</b></span>' +
        '<span class="tl-kpi">F1<b class="gold">' + (none ? '–' : fmt(f1, 2)) + '</b></span>' +
      '</div>' +
      '<p class="small" style="margin-top:12px">' + remark + '</p>';
  }
  pickDate(0);

  function growTimeline() {
    Array.prototype.forEach.call(timeline.children, function (b, i) {
      var bar = b.querySelector('.tl-bar');
      var target = bar.dataset.h + '%';
      if (reduce) { bar.style.height = target; return; }
      setTimeout(function () { bar.style.height = target; }, 70 * i);
    });
  }
  if ('IntersectionObserver' in window && !reduce) {
    var tlio = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        growTimeline();
        tlio.disconnect();
      });
    }, { threshold: 0.3 });
    tlio.observe(timeline);
  } else {
    growTimeline();
  }

  /* ---------------- stepper ---------------- */
  var STEPS = [
    {
      no: '01', name: 'Exploration', title: 'Image exploration',
      body: 'Channel statistics, histograms, and consistency between dates. The VV sea median moves from −15.9 to −26.3 dB, so a fixed threshold cannot work. Three November–December dates are flagged as very calm sea.',
      out: ['VV/VH channel statistics', 'target candidates per date', 'initial CFAR parameters'],
      note: 'A fixed −10 dB threshold gives 0 to 196 candidates per date.'
    },
    {
      no: '02', name: 'Preprocessing', title: 'Image preprocessing',
      body: 'Intensity is converted to dB for display, a 40 px edge is dropped because the CFAR background ring is incomplete there, and calm sea is flagged (VV median below −20 dB). A 7×7 Lee filter is used for display; CFAR still uses the original image.',
      out: ['S1_*_VV_prep.tif', 'mask_analisis.tif', 'Lee vs median comparison'],
      note: 'A 7×7 median cuts contrast by 10.4 dB and erases small ships.'
    },
    {
      no: '03', name: 'Segmentation', title: 'CFAR and Otsu segmentation',
      body: 'A local threshold from the mean of the training ring with a Gamma clutter model (ENL 3.7, Pfa 1e-6), a 21 px guard box and an 85 px training box. Otsu runs on the same AOI as the global-threshold baseline.',
      out: ['S1_*_VV_label.tif', '03_deteksi.csv', 'Pfa and window sensitivity'],
      note: 'Raw CFAR: 1,592 detections. Otsu: 105,275 detections.'
    },
    {
      no: '04', name: 'Morphology', title: 'Morphology and connected components',
      body: 'Closing with a radius-1 disk joins broken parts of a ship, then components smaller than 5 pixels are dropped. That leaves 92 objects from 1,592 raw detections.',
      out: ['labelled connected components', 'object count per date'],
      note: 'A closing radius of 1 was chosen so that two nearby ships are not merged.'
    },
    {
      no: '05', name: 'Features', title: 'Object features in metres',
      body: 'Each object gets its length, area, axis ratio, VV/VH contrast, and 32-level GLCM texture on a 21 × 21 px chip. Lengths and areas are converted to metres and square metres, contrast to dB.',
      out: ['04_fitur_objek.csv', '04_seleksi_fitur.csv'],
      note: 'The ML experiment in notebook 06 uses the same features.'
    },
    {
      no: '06', name: 'VH confirmation', title: 'Confirming objects in the VH channel',
      body: 'An object is kept only if its VH peak also passes the same Gamma CFAR threshold. Pfa and ENL follow the detector; the threshold is not tuned on the ground truth labels.',
      out: ['confirmed objects per date', 'VV/VH contrast per object'],
      note: '59 false alarms drop to 2, at the cost of 3 ships with weak VH.'
    },
    {
      no: '07', name: 'Evaluation', title: 'Evaluation and visualisation',
      body: 'Ground truth points are paired one-to-one with detection centroids within a 100 m radius. Metrics are computed per stage, per set, and per date, then the 1 km density map and the final map are drawn.',
      out: ['05_metrik_per_tahap.csv', '05_metrik_per_set.csv', 'peta_akhir.png', '05_kapal_final.geojson'],
      note: 'Final map: 32 ships in 12 acquisitions.'
    }
  ];

  var stepper = document.getElementById('stepper');
  var stepBody = document.getElementById('stepBody');

  STEPS.forEach(function (s, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'step';
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-selected', 'false');
    b.innerHTML = '<span class="step-no">' + s.no + '</span><span class="step-name">' + s.name + '</span>';
    b.addEventListener('click', function () { pickStep(i); });
    stepper.appendChild(b);
  });

  function pickStep(i) {
    var s = STEPS[i];
    Array.prototype.forEach.call(stepper.children, function (c, k) {
      c.classList.toggle('on', k === i);
      c.setAttribute('aria-selected', k === i ? 'true' : 'false');
    });
    stepBody.innerHTML =
      '<div>' +
        '<h3 class="sb-title"><span>' + s.no + '</span> · ' + s.title + '</h3>' +
        '<p class="sb-body">' + s.body + '</p>' +
      '</div>' +
      '<div class="sb-out">' +
        '<p class="sb-k">Output</p>' +
        '<ul class="sb-list">' + s.out.map(function (o) { return '<li>' + o + '</li>'; }).join('') + '</ul>' +
        '<p class="sb-note">' + s.note + '</p>' +
      '</div>';
  }
  pickStep(0);

  /* ---------------- metrics explorer ---------------- */
  var STAGES = [
    {
      no: 'A', name: 'Otsu', det: 105275, tp: 9, fp: 105266, fn: 24,
      note: 'The global threshold falls below the sea median. More than half of the pixels pass, giving 105,266 false alarms.'
    },
    {
      no: 'B', name: 'Raw CFAR', det: 1592, tp: 33, fp: 1558, fn: 0,
      note: 'Every labelled ship is caught, but the pixel detections are still fragments and speckle.'
    },
    {
      no: 'C', name: '+ morphology', det: 92, tp: 32, fp: 59, fn: 1,
      note: 'Recall stays high, but precision is only 0.35: bright spots on the sea still pass.'
    },
    {
      no: 'D', name: '+ VH confirmation', det: 32, tp: 29, fp: 2, fn: 4,
      note: 'VH confirmation removes 57 of 59 false alarms, at the cost of 3 ships with weak VH.'
    }
  ];

  var stageTabs = document.getElementById('stageTabs');
  var expMetrics = document.getElementById('expMetrics');
  var expCounts = document.getElementById('expCounts');
  var expNote = document.getElementById('expNote');

  STAGES.forEach(function (s, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'exp-tab';
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-selected', 'false');
    b.innerHTML = '<span class="t-no">Stage ' + s.no + '</span><span class="t-name">' + s.name + '</span>';
    b.addEventListener('click', function () { pickStage(i); });
    stageTabs.appendChild(b);
  });

  function pickStage(i) {
    var s = STAGES[i];
    Array.prototype.forEach.call(stageTabs.children, function (c, k) {
      c.classList.toggle('on', k === i);
      c.setAttribute('aria-selected', k === i ? 'true' : 'false');
    });
    var p = s.tp + s.fp ? s.tp / (s.tp + s.fp) : 0;
    var r = s.tp + s.fn ? s.tp / (s.tp + s.fn) : 0;
    var f = p + r ? (2 * p * r) / (p + r) : 0;

    var rows = [
      { k: 'Precision', v: p },
      { k: 'Recall', v: r },
      { k: 'F1', v: f }
    ];
    expMetrics.innerHTML = rows.map(function (row) {
      var w = Math.max(row.v * 100, row.v > 0 ? 1.2 : 0);
      return '<div class="metric">' +
        '<span class="metric-k">' + row.k + '</span>' +
        '<span class="metric-bar"><span class="metric-fill" style="width:' + w + '%"></span></span>' +
        '<span class="metric-v" data-to="' + row.v + '">0.00</span>' +
      '</div>';
    }).join('');

    expCounts.innerHTML =
      '<div class="count"><div class="count-k">Detections</div><div class="count-v" data-to="' + s.det + '">0</div></div>' +
      '<div class="count"><div class="count-k">True positive</div><div class="count-v gold" data-to="' + s.tp + '">0</div></div>' +
      '<div class="count"><div class="count-k">False positive</div><div class="count-v" data-to="' + s.fp + '">0</div></div>' +
      '<div class="count"><div class="count-k">False negative</div><div class="count-v" data-to="' + s.fn + '">0</div></div>';

    // numbers count up instead of switching abruptly
    expMetrics.querySelectorAll('.metric-v').forEach(function (el) {
      animateValue(el, parseFloat(el.dataset.to), 2, 640);
    });
    expCounts.querySelectorAll('.count-v').forEach(function (el) {
      animateValue(el, parseFloat(el.dataset.to), 0, 560);
    });

    expNote.textContent = s.note;
  }
  pickStage(0);

  /* ---------------- lightbox ---------------- */
  var lb = document.getElementById('lightbox');
  var lbImg = document.getElementById('lbImg');
  var lbCap = document.getElementById('lbCap');
  var lbClose = document.getElementById('lbClose');
  var lastFocus = null;

  document.querySelectorAll('[data-zoom]').forEach(function (img) {
    img.addEventListener('click', function () {
      var fig = img.closest('figure');
      var cap = fig ? fig.querySelector('figcaption') : null;
      lastFocus = img;
      lbImg.src = img.src;
      lbImg.alt = img.alt;
      lbCap.textContent = cap ? cap.textContent : '';
      lb.hidden = false;
      requestAnimationFrame(function () { lb.classList.add('open'); });
      lbClose.focus();
    });
  });

  function closeLb() {
    lb.classList.remove('open');
    setTimeout(function () { lb.hidden = true; }, reduce ? 0 : 200);
    if (lastFocus) lastFocus.focus();
  }
  lbClose.addEventListener('click', closeLb);
  lb.addEventListener('click', function (e) {
    if (e.target === lb || e.target === lbImg) closeLb();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !lb.hidden) closeLb();
  });
})();
