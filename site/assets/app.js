/* ===================================================================
   Ship-Traffic · interaksi halaman
   Semua angka berasal dari results/tables/ di repository.
   =================================================================== */
(function () {
  'use strict';

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fmt = function (n, dec) {
    return Number(n).toLocaleString('id-ID', {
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
  var heroLines = document.querySelector('.hero-lines');
  var heroIn = document.querySelector('.hero-in');
  var navScore = document.getElementById('navScore');
  var hasilSec = document.getElementById('hasil');

  function parallax(y) {
    if (y > window.innerHeight * 1.1) return;
    if (heroLines) {
      heroLines.style.transform = 'translate3d(0,' + (y * 0.14).toFixed(1) + 'px,0)';
    }
    if (heroIn) {
      heroIn.style.transform = 'translate3d(0,' + (-y * 0.05).toFixed(1) + 'px,0)';
      heroIn.style.opacity = Math.max(1 - y / (window.innerHeight * 0.9), 0).toFixed(3);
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

    // chip hasil muncul selama bagian Hasil melewati layar
    if (navScore && hasilSec) {
      var r = hasilSec.getBoundingClientRect();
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

  // saudara yang sama masuk berurutan, bukan serentak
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

    // jaring pengaman: apa pun yang sudah masuk layar tetap ditampilkan,
    // termasuk saat observer tidak sempat berjalan (tab latar, lompat anchor).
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

  /* ---------------- timeline ---------------- */
  var DATES = [
    { d: '2026-07-12', set: 'pengembangan', calm: false, det: 2, tp: 2, fp: 0, fn: 0 },
    { d: '2026-07-24', set: 'pengembangan', calm: false, det: 3, tp: 3, fp: 0, fn: 0 },
    { d: '2026-08-05', set: 'uji', calm: false, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-08-17', set: 'uji', calm: false, det: 1, tp: 1, fp: 0, fn: 0 },
    { d: '2026-08-29', set: 'pengembangan', calm: false, det: 6, tp: 5, fp: 1, fn: 0 },
    { d: '2026-09-10', set: 'pengembangan', calm: false, det: 4, tp: 3, fp: 0, fn: 0 },
    { d: '2026-09-22', set: 'uji', calm: false, det: 1, tp: 1, fp: 0, fn: 0 },
    { d: '2026-10-04', set: 'pengembangan', calm: false, det: 4, tp: 4, fp: 0, fn: 1 },
    { d: '2026-10-16', set: 'uji', calm: false, det: 8, tp: 7, fp: 1, fn: 0 },
    { d: '2026-11-09', set: 'uji', calm: true, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-11-21', set: 'uji', calm: true, det: 0, tp: 0, fp: 0, fn: 0 },
    { d: '2026-12-03', set: 'pengembangan', calm: true, det: 3, tp: 3, fp: 0, fn: 3 }
  ];

  var timeline = document.getElementById('timeline');
  var tlDetail = document.getElementById('tlDetail');
  var maxDet = Math.max.apply(null, DATES.map(function (x) { return Math.max(x.det, x.fn); }));

  DATES.forEach(function (o, i) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'tl-item' + (o.set === 'uji' ? ' uji' : '') + (o.calm ? ' calm' : '');
    b.setAttribute('aria-label', 'Tanggal ' + o.d);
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
    '<span><i></i> Set pengembangan</span>' +
    '<span class="u"><i></i> Set uji</span>' +
    '<span class="c"><i></i> Laut sangat tenang</span>';
  timeline.insertAdjacentElement('afterend', legend);

  function pickDate(i) {
    var o = DATES[i];
    Array.prototype.forEach.call(timeline.children, function (c, k) {
      c.classList.toggle('on', k === i);
    });
    var f1 = (2 * o.tp) / (2 * o.tp + o.fp + o.fn);
    if (o.tp + o.fp + o.fn === 0) f1 = 0;
    var badge = o.set === 'uji' ? 'Set uji' : 'Set pengembangan';
    var calm = o.calm ? ' · laut sangat tenang' : '';
    var remark = '';
    if (o.tp + o.fp + o.fn === 0) {
      remark = 'Tidak ada kapal berlabel maupun terdeteksi pada tanggal ini.';
    } else if (o.fn > 0 && o.fp === 0) {
      remark = o.fn + ' kapal terlewat — semuanya ber-VH lemah pada laut tenang.';
    } else if (o.fp > 0 && o.fn === 0) {
      remark = o.fp + ' alarm palsu dari kapal panjang yang terbelah.';
    } else if (o.fp > 0 && o.fn > 0) {
      remark = o.fp + ' alarm palsu dan ' + o.fn + ' kapal terlewat.';
    } else {
      remark = 'Semua kapal berlabel terdeteksi tanpa alarm palsu.';
    }
    tlDetail.innerHTML =
      '<h4>' + o.d + '<em>' + badge + calm + '</em></h4>' +
      '<div class="tl-kpis">' +
        '<span class="tl-kpi">Deteksi<b>' + o.det + '</b></span>' +
        '<span class="tl-kpi">TP<b>' + o.tp + '</b></span>' +
        '<span class="tl-kpi">FP<b>' + o.fp + '</b></span>' +
        '<span class="tl-kpi">FN<b>' + o.fn + '</b></span>' +
        '<span class="tl-kpi">F1<b class="gold">' + (fmt(f1, 2)) + '</b></span>' +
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
      no: '01', name: 'Eksplorasi', title: 'Eksplorasi citra',
      body: 'Statistik kanal, histogram, dan konsistensi antartanggal. Median laut VV bergerak dari −15,9 sampai −26,3 dB, sehingga ambang tetap tidak mungkin dipakai. Tiga tanggal November–Desember ditandai sebagai laut sangat tenang.',
      out: ['statistik kanal VV/VH', 'kandidat target per tanggal', 'parameter awal CFAR'],
      note: 'Ambang tetap −10 dB memberi 0 sampai 196 kandidat per tanggal.'
    },
    {
      no: '02', name: 'Prapemrosesan', title: 'Prapemrosesan citra',
      body: 'Intensitas diubah ke dB untuk tampilan, tepi 40 px dibuang karena cincin latar CFAR tidak lengkap di sana, dan laut tenang ditandai (median VV di bawah −20 dB). Filter Lee 7×7 dipilih untuk tampilan; CFAR tetap memakai citra asli.',
      out: ['S1_*_VV_prep.tif', 'mask_analisis.tif', 'perbandingan Lee vs median'],
      note: 'Median 7×7 memangkas kontras 10,4 dB dan menghapus kapal kecil.'
    },
    {
      no: '03', name: 'Segmentasi', title: 'Segmentasi CFAR dan Otsu',
      body: 'Ambang lokal dari rerata cincin training dengan model clutter Gamma (ENL 3,7, Pfa 1e-6), kotak pelindung 21 px dan training 85 px. Otsu dijalankan pada AOI yang sama sebagai baseline ambang global.',
      out: ['S1_*_VV_label.tif', '03_deteksi.csv', 'sensitivitas Pfa dan jendela'],
      note: 'CFAR mentah: 1.592 deteksi. Otsu: 105.275 deteksi.'
    },
    {
      no: '04', name: 'Morfologi', title: 'Morfologi dan komponen terhubung',
      body: 'Closing dengan disk radius 1 menyatukan bagian kapal yang terpecah, lalu komponen lebih kecil dari 5 piksel dibuang. Hasilnya 92 objek dari 1.592 deteksi mentah.',
      out: ['komponen terhubung berlabel', 'jumlah objek per tanggal'],
      note: 'Closing radius 1 dipilih agar dua kapal berdekatan tidak ikut tergabung.'
    },
    {
      no: '05', name: 'Fitur', title: 'Fitur objek dalam satuan meter',
      body: 'Setiap objek dihitung panjang, luas, rasio sumbu, kontras VV/VH, dan tekstur GLCM 32 tingkat pada potongan 21 × 21 px. Semua panjang dan luas dikonversi ke meter, kontras ke dB.',
      out: ['04_fitur_objek.csv', '04_seleksi_fitur.csv'],
      note: 'Fitur ini juga dipakai eksperimen ML di notebook 06.'
    },
    {
      no: '06', name: 'Konfirmasi VH', title: 'Konfirmasi objek pada kanal VH',
      body: 'Objek dipertahankan hanya bila puncak VH juga lolos ambang CFAR Gamma yang sama. Pfa dan ENL mengikuti detektor; ambang tidak di-tuning dari label kebenaran dasar.',
      out: ['objek terkonfirmasi per tanggal', 'kontras VV/VH per objek'],
      note: '59 alarm palsu menjadi 2, dengan harga 3 kapal ber-VH lemah.'
    },
    {
      no: '07', name: 'Evaluasi', title: 'Evaluasi dan visualisasi',
      body: 'Titik kebenaran dasar dipasangkan satu-satu dengan centroid deteksi dalam radius 100 m. Metrik dihitung per tahap, per set, dan per tanggal, lalu density map 1 km dan peta akhir disusun.',
      out: ['05_metrik_per_tahap.csv', '05_metrik_per_set.csv', 'peta_akhir.png', '05_kapal_final.geojson'],
      note: 'Peta akhir: 32 kapal pada 12 akuisisi.'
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
        '<p class="sb-k">Keluaran</p>' +
        '<ul class="sb-list">' + s.out.map(function (o) { return '<li>' + o + '</li>'; }).join('') + '</ul>' +
        '<p class="sb-note">' + s.note + '</p>' +
      '</div>';
  }
  pickStep(0);

  /* ---------------- metrics explorer ---------------- */
  var STAGES = [
    {
      no: 'A', name: 'Otsu', det: 105275, tp: 9, fp: 105266, fn: 24,
      note: 'Ambang global jatuh di bawah median laut. Hampir seluruh piksel lolos, termasuk 105.266 alarm palsu.'
    },
    {
      no: 'B', name: 'CFAR mentah', det: 1592, tp: 33, fp: 1558, fn: 0,
      note: 'Semua kapal berlabel tertangkap, tetapi deteksi piksel masih berupa gumpalan dan speckle.'
    },
    {
      no: 'C', name: '+ morfologi', det: 92, tp: 32, fp: 59, fn: 1,
      note: 'Recall tetap tinggi, precision baru 0,35 — objek laut yang terang masih lolos.'
    },
    {
      no: 'D', name: '+ konfirmasi VH', det: 32, tp: 29, fp: 2, fn: 4,
      note: 'Konfirmasi VH membuang 57 dari 59 alarm palsu, dengan harga 3 kapal ber-VH lemah.'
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
    b.innerHTML = '<span class="t-no">Tahap ' + s.no + '</span><span class="t-name">' + s.name + '</span>';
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
        '<span class="metric-v" data-to="' + row.v + '">0,00</span>' +
      '</div>';
    }).join('');

    expCounts.innerHTML =
      '<div class="count"><div class="count-k">Deteksi</div><div class="count-v" data-to="' + s.det + '">0</div></div>' +
      '<div class="count"><div class="count-k">True positive</div><div class="count-v gold" data-to="' + s.tp + '">0</div></div>' +
      '<div class="count"><div class="count-k">False positive</div><div class="count-v" data-to="' + s.fp + '">0</div></div>' +
      '<div class="count"><div class="count-k">False negative</div><div class="count-v" data-to="' + s.fn + '">0</div></div>';

    // angka dihitung naik, bukan berganti mendadak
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
