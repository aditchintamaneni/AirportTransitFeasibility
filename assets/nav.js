// side nav: mobile toggle, collapsible groups, highlight the section being read
(function () {
  var side = document.getElementById('sidebar'), menu = document.getElementById('menu');
  if (!side || !menu) return;
  function setOpen(open) { side.classList.toggle('open', open); menu.setAttribute('aria-expanded', open); }
  menu.onclick = function () { setOpen(!side.classList.contains('open')); };
  side.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
  side.querySelectorAll('.side-group').forEach(function (g) {
    var list = g.nextElementSibling;
    if (!list || list.tagName !== 'UL') return;
    var btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'caret'; btn.setAttribute('aria-label', 'Show or hide subsections');
    g.insertBefore(btn, g.firstChild);
    function set(open) { list.hidden = !open; btn.setAttribute('aria-expanded', open); g.classList.toggle('expanded', open); }
    btn.onclick = function () { set(list.hidden); };
    g.querySelector('a').addEventListener('click', function () { set(true); });
    g.setOpen = set; set(false);
  });
  var links = {};
  side.querySelectorAll('a[href^="#"]').forEach(function (a) { links[a.getAttribute('href').slice(1)] = a; });
  var openGroup = null;
  var heads = Array.prototype.filter.call(document.querySelectorAll('main h2[id], main h3[id]'), function (h) { return links[h.id]; });
  function spy() {
    var cur = heads[0];
    for (var i = 0; i < heads.length; i++) { if (heads[i].getBoundingClientRect().top <= 90) cur = heads[i]; else break; }
    side.querySelectorAll('a.active').forEach(function (a) { a.classList.remove('active'); });
    if (!cur) return;
    var a = links[cur.id]; a.classList.add('active');
    var list = a.closest('ul'), g = list ? list.previousElementSibling : a.closest('.side-group');
    if (g && g !== openGroup && g.setOpen) { g.setOpen(true); openGroup = g; }
  }
  window.addEventListener('scroll', spy, { passive: true }); spy();
})();
