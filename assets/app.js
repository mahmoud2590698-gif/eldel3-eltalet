/* الضلع الثالث — site behaviour */
(function () {
  var MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"];

  function fmtDate(iso) {
    if (!iso) return "";
    var p = iso.split("-");
    if (p.length < 3) return iso;
    return parseInt(p[2], 10) + " " + MONTHS[parseInt(p[1], 10) - 1] + " " + p[0];
  }
  function fmtDur(s) {
    s = parseInt(s || 0, 10);
    var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
    return h ? h + ":" + (m < 10 ? "0" : "") + m + ":" + (x < 10 ? "0" : "") + x
      : m + ":" + (x < 10 ? "0" : "") + x;
  }
  function fmtNum(n) {
    return (n || 0).toLocaleString("ar-EG");
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ---------- chapter seek on an episode page ---------- */
  var player = document.getElementById("player");
  if (player) {
    var base = player.src.split("?")[0];
    Array.prototype.forEach.call(document.querySelectorAll(".chap"), function (b) {
      b.addEventListener("click", function () {
        var t = b.getAttribute("data-t");
        player.src = base + "?start=" + t + "&autoplay=1&rel=0&playsinline=1";
        player.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    });
  }

  /* ---------- episodes filter page ---------- */
  var EPS = window.__EPS__;
  var grid = document.getElementById("ep-grid");
  if (!grid || !EPS) return;

  var q = document.getElementById("q"),
    pl = document.getElementById("pl"),
    sort = document.getElementById("sort"),
    count = document.getElementById("count");

  function card(v) {
    return '<article class="card ep-card">' +
      '<a class="thumb" href="e/' + v.id + '.html">' +
      '<img src="https://i.ytimg.com/vi/' + v.id + '/hqdefault.jpg" alt="" loading="lazy">' +
      '<span class="dur">' + esc(fmtDur(v.s)) + "</span></a>" +
      '<div class="card-body">' +
      '<h3 class="card-title"><a href="e/' + v.id + '.html">' + esc(v.t) + "</a></h3>" +
      '<p class="meta"><span>' + esc(fmtDate(v.d)) + '</span><span class="dot"></span><span>' +
      fmtNum(v.v) + " مشاهدة</span></p></div></article>";
  }

  function render() {
    var term = (q.value || "").trim().toLowerCase();
    var plv = pl.value;
    var list = EPS.filter(function (v) {
      if (plv && (v.p || []).indexOf(plv) === -1) return false;
      if (!term) return true;
      return (v.t + " " + (v.x || "")).toLowerCase().indexOf(term) !== -1;
    });
    var s = sort.value;
    list.sort(function (a, b) {
      if (s === "views") return (b.v || 0) - (a.v || 0);
      if (s === "old") return (a.d || "").localeCompare(b.d || "");
      return (b.d || "").localeCompare(a.d || "");
    });
    grid.innerHTML = list.length
      ? list.map(card).join("")
      : '<p class="empty">مفيش نتائج مطابقة. جرّب كلمة تانية أو اختار «كل القوائم».</p>';
    count.textContent = list.length + " من " + EPS.length + " حلقة";
  }

  [q, pl, sort].forEach(function (el) {
    el.addEventListener("input", render);
    el.addEventListener("change", render);
  });
  render();
})();
