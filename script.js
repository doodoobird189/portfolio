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

  document.getElementById('year').textContent = new Date().getFullYear();
})();
