(function () {
  var root = document.documentElement;
  var toggle = document.getElementById('themeToggle');

  function isDark() {
    return root.dataset.theme !== 'light';
  }

  toggle.addEventListener('click', function () {
    var next = isDark() ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('theme', next); } catch (e) {}
  });

  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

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
    function jump(id) { var el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' }); }
    function setTheme(t) { root.dataset.theme = t; try { localStorage.setItem('theme', t); } catch (e) {} }
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    var HELP = [
      ['whoami', 'who I am'],
      ['projects', 'list my projects'],
      ['open <project>', 'read a case study, e.g. open f1tenth'],
      ['cv', 'open my CV (PDF)'],
      ['contact', 'email, LinkedIn, GitHub'],
      ['education', 'jump to a section (also experience, skills)'],
      ['theme', 'switch light / dark'],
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
      cv: function () { go(CV, true); return 'Opening <a href="' + CV + '" target="_blank" rel="noopener">cv.pdf</a>…'; },
      contact: function () {
        return row('email', '<a href="mailto:' + EMAIL + '">' + EMAIL + '</a>') +
          row('linkedin', '<a href="' + LINKEDIN + '" target="_blank" rel="noopener">ethan-joule</a>') +
          row('github', '<a href="' + GITHUB + '" target="_blank" rel="noopener">doodoobird189</a>');
      },
      github: function () { go(GITHUB, true); return 'Opening GitHub…'; },
      linkedin: function () { go(LINKEDIN, true); return 'Opening LinkedIn…'; },
      email: function () { go('mailto:' + EMAIL); return 'Opening your mail app…'; },
      theme: function (arg) {
        var t = arg === 'light' || arg === 'dark' ? arg : (root.dataset.theme === 'light' ? 'dark' : 'light');
        setTheme(t);
        return 'Theme set to ' + t + '.';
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
    var NAMES = ['help', 'whoami', 'projects', 'open ', 'cv', 'contact', 'education', 'experience', 'skills', 'theme', 'clear', 'github', 'linkedin', 'email'];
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

  var sections = Array.prototype.slice.call(document.querySelectorAll('main > section.section'));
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
  function onScroll() {
    var line = window.innerHeight * 0.3, id = null;
    sections.forEach(function (s) {
      if (s.id && links[s.id] && s.getBoundingClientRect().top <= line) id = s.id;
    });
    if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4 && sections.length) {
      var last = sections[sections.length - 1];
      if (last.id && links[last.id]) id = last.id;
    }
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
