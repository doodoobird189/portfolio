(function () {
  var root = document.documentElement;
  var toggle = document.getElementById('themeToggle');

  // Three Rosé Pine variants: light = Dawn, moon = Moon, dark = Main.
  var ORDER = ['light', 'moon', 'dark'];
  function setThemeChoice(t) {
    if (t === 'auto') {
      try { localStorage.removeItem('theme'); } catch (e) {}
      var h = new Date().getHours();
      root.dataset.theme = h >= 6 && h < 16 ? 'light' : (h >= 16 && h < 20 ? 'moon' : 'dark');
      root.dataset.auto = '1';
      return;
    }
    root.dataset.theme = t;
    delete root.dataset.auto;
    try { localStorage.setItem('theme', t); } catch (e) {}
  }
  window.__setTheme = setThemeChoice;

  toggle.addEventListener('click', function () {
    var i = ORDER.indexOf(root.dataset.theme);
    setThemeChoice(ORDER[(i + 1) % ORDER.length]);
  });

  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  // ---- Mobile nav: fade the edge only when the links overflow ----
  var navLinks = document.querySelector('.nav-links');
  function markNavOverflow() {
    if (navLinks) navLinks.classList.toggle('is-scrollable', navLinks.scrollWidth > navLinks.clientWidth + 1);
  }
  markNavOverflow();
  window.addEventListener('resize', markNavOverflow, { passive: true });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(markNavOverflow);

  // ---- Downloads ----
  // The host redirects files to a CDN on another origin, and browsers ignore the download
  // attribute across origins (the PDF would just open). So fetch the file and save it from a
  // same-origin blob. If that fails, open the file instead, so the click always does something.
  function saveFile(url, name) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(r.status); return r.blob(); }).then(function (b) {
      var u = URL.createObjectURL(b), a = document.createElement('a');
      a.href = u; a.download = name; a.dataset.blob = '1';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(u); }, 10000);
    }).catch(function () { if (!window.open(url, '_blank', 'noopener')) window.location.href = url; });
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[download]');
    if (!a || a.dataset.blob || !window.fetch || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    var href = a.getAttribute('href');
    saveFile(href, a.getAttribute('download') || href.split('/').pop());
  });

  // ---- Hero terminal: typed intro (first visit per session) ----
  function typeIntro() {
    if (!root.classList.contains('typing')) return;
    try { sessionStorage.setItem('typed', '1'); } catch (e) {}
    var kids = Array.prototype.slice.call(document.querySelectorAll('.term-body > *'));
    var i = 0;
    function finish() {
      root.classList.remove('typing');
      kids.forEach(function (k) { k.classList.remove('shown'); });
    }
    function next() {
      if (!root.classList.contains('typing')) return finish();
      if (i >= kids.length) return finish();
      var el = kids[i++];
      var isCmd = el.classList.contains('cmd') && !el.classList.contains('last');
      var tn = isCmd ? el.lastChild : null;
      if (!tn || tn.nodeType !== 3) { el.classList.add('shown'); return setTimeout(next, 70); }
      var full = tn.nodeValue, n = 1;
      tn.nodeValue = ' ';
      var cur = document.createElement('span');
      cur.className = 'cursor';
      el.appendChild(cur);
      el.classList.add('shown');
      (function step() {
        if (n < full.length) { tn.nodeValue = full.slice(0, ++n); return setTimeout(step, 22); }
        setTimeout(function () { el.removeChild(cur); next(); }, 90);
      })();
    }
    setTimeout(next, 120);
  }
  typeIntro();

  // ---- Hero terminal: interactive prompt ----
  var input = document.getElementById('termInput');
  var out = document.getElementById('termOut');
  if (input && out) {
    var CV = 'EthanJoule_CV.pdf';
    var EMAIL = 'ethanjohnjoule@gmail.com';
    var GITHUB = 'https://github.com/doodoobird189';
    var LINKEDIN = 'https://www.linkedin.com/in/ethan-joule-ab2b71194/';
    var PROJECTS = [
      ['f1tenth', 'f1tenth.html', 'Autonomous racing with deep RL (TD3, SAC)'],
      ['recommender', 'recommender.html', 'Hybrid movie recommender, live demo'],
      ['research', 'research-agent.html', 'Multi-agent research assistant (CrewAI)'],
      ['wumpus', 'wumpus.html', 'Tracking with HMMs and junction trees']
    ];
    function esc(t) { return t.replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
    function row(k, d) { return '<span class="row"><span class="k">' + k + '</span><span class="d">' + d + '</span></span>'; }
    function go(url, newTab) { if (newTab) window.open(url, '_blank', 'noopener'); else window.location.href = url; }
    function download(url, name) { saveFile(url, name); }
    function jump(id) { var el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }); }
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    var HELP = [
      ['whoami', 'who I am'],
      ['projects', 'list my projects'],
      ['open <project>', 'read a case study, e.g. open f1tenth'],
      ['cv', 'open my CV (PDF); cv -d downloads it'],
      ['contact', 'email, LinkedIn, GitHub'],
      ['education', 'jump to a section (also experience, skills)'],
      ['theme', 'dawn, moon, main or auto (by your clock)'],
      ['neofetch', 'system info, Rosé Pine edition'],
      ['clear', 'clear the terminal']
    ];

    var COMMANDS = {
      help: function () {
        return HELP.map(function (h) { return row(esc(h[0]), esc(h[1])); }).join('');
      },
      whoami: function () { return 'Ethan Joule. Machine Learning Engineer in Johannesburg / Cape Town,\nbuilding production RAG systems. Open to MLE roles.'; },
      ls: function () { return '<span class="k">about.txt  cv.pdf  links/  projects/</span>'; },
      'cat about.txt': function () {
        return [].map.call(document.querySelectorAll('.about li'), function (li) { return '→ ' + esc(li.textContent); }).join('\n');
      },
      projects: function () {
        return PROJECTS.map(function (p) { return row('<a href="' + p[1] + '">' + esc(p[0]) + '</a>', esc(p[2])); }).join('') +
          '<span class="d">open &lt;name&gt; to read one</span>';
      },
      cv: function (arg) {
        if (arg === '-d' || arg === '--download') { download(CV, 'EthanJoule_CV.pdf'); return 'Downloading <a href="' + CV + '" download="EthanJoule_CV.pdf">cv.pdf</a>…'; }
        go(CV, true); return 'Opening <a href="' + CV + '" target="_blank" rel="noopener">cv.pdf</a>… <span class="d">(cv -d to download)</span>';
      },
      download: function () { return COMMANDS.cv('-d'); },
      contact: function () {
        return row('email', '<a href="mailto:' + EMAIL + '">' + EMAIL + '</a>') +
          row('phone', '<a href="tel:+27606058330">+27 60 605 8330</a>') +
          row('linkedin', '<a href="' + LINKEDIN + '" target="_blank" rel="noopener">ethan-joule</a>') +
          row('github', '<a href="' + GITHUB + '" target="_blank" rel="noopener">doodoobird189</a>');
      },
      github: function () { go(GITHUB, true); return 'Opening GitHub…'; },
      linkedin: function () { go(LINKEDIN, true); return 'Opening LinkedIn…'; },
      email: function () { go('mailto:' + EMAIL); return 'Opening your mail app…'; },
      theme: function (arg) {
        var map = { dawn: 'light', light: 'light', day: 'light', moon: 'moon', dusk: 'moon', main: 'dark', dark: 'dark', night: 'dark', auto: 'auto' };
        var names = { light: 'Dawn', moon: 'Moon', dark: 'Main' };
        var t = map[arg];
        if (arg && !t) return '<span class="err">theme: unknown variant ' + esc(arg) + '</span>\n<span class="d">try dawn, moon, main or auto</span>';
        if (!t) { var order = ['light', 'moon', 'dark']; t = order[(order.indexOf(root.dataset.theme) + 1) % 3]; }
        window.__setTheme(t);
        return t === 'auto' ? 'Following your clock: Rosé Pine ' + names[root.dataset.theme] + ' for now.' : 'Rosé Pine ' + names[t] + '.';
      },
      clear: function () { out.innerHTML = ''; return null; },
      sudo: function () { return '<span class="err">ethan is not in the sudoers file. This incident will be reported.</span>\n<span class="d">(try contact instead)</span>'; },
      exit: function () { return 'There is no exit. Only <span class="k">contact</span>.'; },
      rm: function () { return '<span class="err">Nice try.</span>'; }
    };
    ['experience', 'projects-section', 'skills', 'education'].forEach(function (id) {
      if (id === 'projects-section') return;
      COMMANDS[id] = function () { jump(id); return 'Scrolling to ' + id + '…'; };
    });
    COMMANDS.open = COMMANDS.cd = function (arg) {
      if (!arg) return COMMANDS.projects();
      arg = arg.replace(/\/$/, '').replace(/^projects\//, '');
      if (arg === 'cv.pdf' || arg === 'cv') return COMMANDS.cv();
      for (var k = 0; k < PROJECTS.length; k++) {
        if (PROJECTS[k][0].indexOf(arg) === 0) { var url = PROJECTS[k][1]; setTimeout(function () { go(url); }, 250); return 'Opening ' + PROJECTS[k][0] + '…'; }
      }
      return '<span class="err">No such project: ' + esc(arg) + '</span>\n<span class="d">try projects</span>';
    };
    COMMANDS.cat = function (arg) {
      if (arg === 'about.txt') return COMMANDS['cat about.txt']();
      if (arg === 'cv.pdf') return COMMANDS.cv();
      return '<span class="err">cat: ' + esc(arg || '') + ': No such file</span>';
    };
    COMMANDS.neofetch = function () {
      var art = [
        ['l', '      _.-._      '],
        ['l', "    ,' ,-. `.    "],
        ['r', '   ( (  @  ) )   '],
        ['l', "    `.`-'-',     "],
        ['r', "      `-.-'      "],
        ['p', "   __   |   __   "],
        ['f', "   \\ `-.|.-' /   "],
        ['f', "    `-._|_.-'    "],
        ['p', '        |        '],
        ['p', '        |        ']
      ].map(function (a) { return '<span class="nf-' + a[0] + '">' + esc(a[1]) + '</span>'; }).join('\n');
      var info = [
        ['OS', 'Ubuntu Linux'],
        ['Host', 'Hugging Face Spaces'],
        ['Role', 'Machine Learning Engineer'],
        ['Location', 'Johannesburg / Cape Town'],
        ['Focus', 'RAG · RL · recommender systems'],
        ['Languages', 'Python, SQL, C/C++, C#, TypeScript'],
        ['Degree', 'BEng E&E (Data Engineering)'],
        ['Season', (root.dataset.season || 'spring') + ' (southern hemisphere)'],
        ['Moon', window.__moon ? window.__moon.name + ' (' + Math.round(window.__moon.lit * 100) + '% lit)' : 'behind the clouds'],
        ['Theme', 'Rosé Pine [' + ({ light: 'dawn', moon: 'moon', dark: 'main' }[root.dataset.theme] || 'main') + ']' + (root.dataset.auto ? ' (auto)' : '')]
      ].map(function (r) { return '<span class="nf-k">' + esc(r[0]) + '</span>: ' + esc(r[1]); });
      var sw = ['love', 'gold', 'rose', 'pine', 'foam', 'iris'].map(function (c) { return '<span class="nf-sw" style="background:var(--' + c + ')"></span>'; }).join('');
      return '<span class="nf"><span class="nf-art">' + art + '</span><span class="nf-info">' +
        '<span class="nf-k">ethan</span>@<span class="nf-k">ethanjoule.com</span>\n' +
        '<span class="d">--------------------</span>\n' + info.join('\n') +
        '\n\n<span class="nf-sws">' + sw + '</span></span></span>';
    };
    COMMANDS.matrix = function () {
      if (reduced) return 'Wake up, Neo… <span class="d">(animation skipped: reduced motion is on)</span>';
      setTimeout(function () { if (window.__matrixRain) window.__matrixRain(); }, 150);
      return 'Wake up, Neo… <span class="d">(click or press Esc to stop)</span>';
    };
    COMMANDS.season = function () {
      var s = root.dataset.season || 'spring';
      var what = { spring: 'jacaranda blossoms and rose petals', summer: 'rose petals, and fireflies at dusk', autumn: 'falling leaves', winter: 'drifting pine needles' }[s];
      return 'It is ' + s + ' in South Africa: ' + what + '.';
    };
    COMMANDS.moon = function () {
      var m = window.__moon;
      return m ? 'Tonight: ' + m.name + ', ' + Math.round(m.lit * 100) + '% lit. <span class="d">(the one above the pines is the real one)</span>' : 'The moon is behind the clouds.';
    };
    COMMANDS.hire = function () { return 'Great idea. ' + COMMANDS.contact(); };

    var history = [], hpos = 0;
    function run(raw) {
      var line = raw.trim();
      if (!line) return;
      history.push(line); hpos = history.length;
      var parts = line.split(/\s+/), cmd = parts[0].toLowerCase(), arg = parts.slice(1).join(' ').toLowerCase();
      var fn = COMMANDS[cmd];
      var res = fn ? fn(arg) : '<span class="err">command not found: ' + esc(parts[0]) + '</span>\n<span class="d">type help to see what I can do</span>';
      if (res === null) return;
      var echo = document.createElement('div');
      echo.className = 'echo';
      echo.innerHTML = '<span class="prompt">$</span> ' + esc(line);
      var body = document.createElement('div');
      body.className = 'res';
      body.innerHTML = res;
      out.appendChild(echo);
      out.appendChild(body);
      while (out.children.length > 16) out.removeChild(out.firstChild);
      out.scrollTop = out.scrollHeight;
    }
    var NAMES = ['help', 'whoami', 'projects', 'open ', 'cv', 'download', 'contact', 'education', 'experience', 'skills', 'theme', 'season', 'neofetch', 'clear', 'github', 'linkedin', 'email'];
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { run(input.value); input.value = ''; e.preventDefault(); }
      else if (e.key === 'ArrowUp') { if (hpos > 0) input.value = history[--hpos]; e.preventDefault(); }
      else if (e.key === 'ArrowDown') { hpos = Math.min(history.length, hpos + 1); input.value = history[hpos] || ''; e.preventDefault(); }
      else if (e.key === 'Tab' && input.value) {
        var v = input.value.toLowerCase(), hit;
        if (v.indexOf('open ') === 0) {
          var a = v.slice(5);
          hit = PROJECTS.filter(function (p) { return p[0].indexOf(a) === 0; }).map(function (p) { return 'open ' + p[0]; });
        } else {
          hit = NAMES.filter(function (n) { return n.indexOf(v) === 0; });
        }
        if (hit.length === 1) { input.value = hit[0]; e.preventDefault(); }
      }
      else if (e.key === 'l' && e.ctrlKey) { out.innerHTML = ''; e.preventDefault(); }
    });
  }

  if (!('IntersectionObserver' in window)) return;
  var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Fade sections in as they scroll into view.
  if (!reduced) {
    var targets = document.querySelectorAll(
      '.section > h2, .job, .card, .skills, .contact > p, .contact .cta, ' +
      '.prose > p, .prose > ul, .prose > figure, .prose > .diagram, .prose > .table-wrap, .prose > pre, ' +
      '.prose > .report-card, .prose > .demo, .prose > .chart'
    );
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var el = e.target;
        el.classList.add('in');
        io.unobserve(el);
        // Hand the element back to its own transitions (e.g. card hover) once it has appeared.
        setTimeout(function () { el.classList.remove('reveal', 'in'); }, 650);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    targets.forEach(function (el) {
      // Anything already on screen at load shows immediately.
      if (el.getBoundingClientRect().top < window.innerHeight) return;
      el.classList.add('reveal');
      io.observe(el);
    });
    root.classList.add('reveal-on');
  }

  // Track which section is being read, for the nav (home) and contents sidebar (case studies).
  function slug(t) { return t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }

  // Any depth: the home page nests its sections in two columns.
  var sections = Array.prototype.slice.call(document.querySelectorAll('main section.section'));
  var links = {};

  var navLinks = document.querySelectorAll('.nav-links a[href^="#"]');
  navLinks.forEach(function (a) { links[a.getAttribute('href').slice(1)] = [a]; });

  var isCase = !!document.querySelector('.case-hero');
  if (isCase && sections.length > 2) {
    var toc = document.createElement('nav');
    toc.className = 'toc';
    toc.setAttribute('aria-label', 'Contents');
    var html = '<p class="toc-title">contents</p><ol>';
    sections.forEach(function (s) {
      var h = s.querySelector('h2');
      if (!h) return;
      if (!s.id) s.id = slug(h.textContent);
      html += '<li><a href="#' + s.id + '">' + h.textContent + '</a></li>';
    });
    toc.innerHTML = html + '</ol>';
    document.body.appendChild(toc);
    toc.querySelectorAll('a').forEach(function (a) { links[a.getAttribute('href').slice(1)] = (links[a.getAttribute('href').slice(1)] || []).concat(a); });
  }

  var current = null;
  function setActive(id) {
    if (id === current) return;
    current = id;
    Object.keys(links).forEach(function (k) {
      links[k].forEach(function (a) { a.classList.toggle('active', k === id); });
    });
  }
  // The section being read is the one whose top most recently passed the reading line. Compare
  // positions, not document order: in two columns the order on the page and in the HTML differ.
  function onScroll() {
    var line = window.innerHeight * 0.3, id = null, best = -Infinity, lowest = null, lowestTop = -Infinity;
    sections.forEach(function (s) {
      if (!s.id || !links[s.id]) return;
      var top = s.getBoundingClientRect().top;
      if (top <= line && top > best) { best = top; id = s.id; }
      if (top > lowestTop) { lowestTop = top; lowest = s.id; }
    });
    if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4 && lowest) id = lowest;
    setActive(id);
  }
  var ticking = false;
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { ticking = false; onScroll(); });
  }, { passive: true });
  onScroll();
})();

// ---- Interactive dot field: dots near the pointer light up (fine pointers, motion allowed) ----
(function () {
  var mq = window.matchMedia;
  if (!mq || !mq('(pointer: fine)').matches || mq('(prefers-reduced-motion: reduce)').matches) return;
  var root = document.documentElement;
  var canvas = document.createElement('canvas');
  canvas.className = 'dotfield';
  canvas.setAttribute('aria-hidden', 'true');
  document.body.insertBefore(canvas, document.body.firstChild);
  var ctx = canvas.getContext('2d');
  if (!ctx) return;

  var GAP = 22, R = 130;
  var W = 0, H = 0, dpr = 1;
  var px = -9999, py = -9999;      // pointer (viewport)
  var sx = px, sy = py;            // smoothed pointer
  var energy = 0, target = 0;      // fades in on move, out on leave
  var raf = 0, colA, colB, base;

  function hexToRgb(h) {
    h = h.trim().replace('#', '');
    if (h.length === 3) h = h.replace(/./g, '$&$&');
    var n = parseInt(h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function readTheme() {
    var cs = getComputedStyle(root);
    colA = hexToRgb(cs.getPropertyValue('--iris'));
    colB = hexToRgb(cs.getPropertyValue('--love'));
    base = root.dataset.theme === 'light' ? [121, 117, 147] : [110, 106, 134];
  }
  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    kick();
  }
  function draw() {
    raf = 0;
    sx += (px - sx) * 0.22; sy += (py - sy) * 0.22;
    energy += (target - energy) * 0.12;
    ctx.clearRect(0, 0, W, H);
    if (energy > 0.01) {
      // Dots sit at document (11 + 22i, 11 + 22j), matching the CSS background grid.
      var oy = window.scrollY, ox = window.scrollX;
      var i0 = Math.floor((sx + ox - R - 11) / GAP), i1 = Math.ceil((sx + ox + R - 11) / GAP);
      var j0 = Math.floor((sy + oy - R - 11) / GAP), j1 = Math.ceil((sy + oy + R - 11) / GAP);
      for (var i = i0; i <= i1; i++) {
        for (var j = j0; j <= j1; j++) {
          var x = 11 + i * GAP - ox, y = 11 + j * GAP - oy;
          var dx = x - sx, dy = y - sy, d = Math.sqrt(dx * dx + dy * dy);
          if (d > R) continue;
          var t = 1 - d / R; t = Math.pow(t, 1.6) * energy;
          var m = Math.min(1, Math.max(0, (x / W)));          // iris on the left, love on the right
          var c0 = colA[0] + (colB[0] - colA[0]) * m, c1 = colA[1] + (colB[1] - colA[1]) * m, c2 = colA[2] + (colB[2] - colA[2]) * m;
          var r = base[0] + (c0 - base[0]) * t, g = base[1] + (c1 - base[1]) * t, b = base[2] + (c2 - base[2]) * t;
          ctx.fillStyle = 'rgba(' + (r | 0) + ',' + (g | 0) + ',' + (b | 0) + ',' + (0.2 + 0.42 * t).toFixed(3) + ')';
          ctx.beginPath();
          ctx.arc(x, y, 1 + 1.1 * t, 0, 6.2832);
          ctx.fill();
        }
      }
    }
    var moving = Math.abs(px - sx) > 0.3 || Math.abs(py - sy) > 0.3 || Math.abs(target - energy) > 0.005;
    if (moving) kick();
  }
  function kick() { if (!raf) raf = requestAnimationFrame(draw); }

  window.addEventListener('pointermove', function (e) {
    if (e.pointerType !== 'mouse' && e.pointerType !== 'pen') return;
    if (sx < -999) { sx = e.clientX; sy = e.clientY; }
    px = e.clientX; py = e.clientY;
    // Over text, the glow steps back so it never competes with what you're reading.
    var t = e.target;
    var overText = t && t.closest && t.closest('p, li, h1, h2, h3, a, figcaption, td, th, blockquote, .toc, .term, .tags, .skills, .card');
    target = overText ? 0.3 : 1; kick();
  }, { passive: true });
  document.addEventListener('pointerleave', function () { target = 0; kick(); });
  window.addEventListener('blur', function () { target = 0; kick(); });
  window.addEventListener('scroll', kick, { passive: true });
  window.addEventListener('resize', resize);
  new MutationObserver(function () { readTheme(); kick(); }).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  readTheme();
  resize();
})();

// ---- Rose and pine line art: draw the strokes in when they come into view ----
(function () {
  var arts = document.querySelectorAll('.art');
  if (!arts.length || !('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.documentElement.classList.add('art-ready');
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      var el = e.target;
      // Next frame, so the undrawn state paints first and the transition runs.
      requestAnimationFrame(function () { requestAnimationFrame(function () { el.classList.add('drawn'); }); });
      io.unobserve(el);
    });
  }, { threshold: 0.25 });
  arts.forEach(function (a) { io.observe(a); });
})();

// ---- Matrix rain in Rosé Pine: Konami code or the terminal's `matrix` command ----
(function () {
  var running = false;
  function rain() {
    if (running) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    running = true;
    var root = document.documentElement;
    var cs = getComputedStyle(root);
    var light = root.dataset.theme === 'light';
    var cols = ['--pine', '--foam', '--iris', '--rose'].map(function (v) { return cs.getPropertyValue(v).trim(); });
    var head = cs.getPropertyValue('--text').trim();
    var bg = light ? 'rgba(250, 244, 237, 0.16)' : 'rgba(25, 23, 36, 0.14)';
    var c = document.createElement('canvas');
    c.className = 'matrix';
    c.setAttribute('aria-hidden', 'true');
    document.body.appendChild(c);
    var ctx = c.getContext('2d');
    if (!ctx) { c.parentNode.removeChild(c); running = false; return; }
    var dpr = Math.min(window.devicePixelRatio || 1, 2), W = window.innerWidth, H = window.innerHeight;
    c.width = W * dpr; c.height = H * dpr; c.style.width = W + 'px'; c.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var FS = 16, n = Math.ceil(W / FS);
    var glyphs = 'アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワ0123456789ROSÉPINE<>/$#';
    var y = [], col = [];
    for (var i = 0; i < n; i++) { y.push(Math.random() * -H / FS); col.push(cols[i % cols.length]); }
    ctx.font = '600 ' + FS + 'px "JetBrains Mono", monospace';
    var start = performance.now(), last = 0, stopAt = 6500, stopping = false, raf;
    function frame(now) {
      raf = requestAnimationFrame(frame);
      if (now - last < 50) return;
      last = now;
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);
      for (var i = 0; i < n; i++) {
        var ch = glyphs[(Math.random() * glyphs.length) | 0];
        var py = y[i] * FS;
        ctx.fillStyle = col[i];
        ctx.fillText(ch, i * FS, py - FS);
        ctx.fillStyle = head;
        ctx.fillText(glyphs[(Math.random() * glyphs.length) | 0], i * FS, py);
        if (py > H && Math.random() > 0.975) y[i] = 0;
        y[i] += 1;
      }
      if (now - start > stopAt) stop();
    }
    function stop() {
      if (stopping) return;
      stopping = true;
      c.classList.add('fade');
      setTimeout(function () {
        cancelAnimationFrame(raf);
        if (c.parentNode) c.parentNode.removeChild(c);
        document.removeEventListener('keydown', onKey);
        running = false;
      }, 820);
    }
    function onKey(e) { if (e.key === 'Escape') stop(); }
    c.addEventListener('click', stop);
    document.addEventListener('keydown', onKey);
    raf = requestAnimationFrame(frame);
  }
  window.__matrixRain = rain;

  var seq = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
  var pos = 0;
  document.addEventListener('keydown', function (e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    var k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    pos = k === seq[pos] ? pos + 1 : (k === seq[0] ? 1 : 0);
    if (pos === seq.length) { pos = 0; rain(); }
  });
})();

// ---- Tab title while the visitor is away ----
(function () {
  var original = document.title;
  var away = { light: '🌸 the garden is waiting', moon: '🌇 the garden is waiting', dark: '🌙 the garden is waiting' };
  document.addEventListener('visibilitychange', function () {
    document.title = document.hidden ? (away[document.documentElement.dataset.theme] || away.dark) : original;
  });
})();
