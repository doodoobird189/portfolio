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
