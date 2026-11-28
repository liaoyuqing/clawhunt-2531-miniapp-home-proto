/* ClawHunt 2531 · 会员空间小程序首页原型 · 公共脚本
   纯本地 JS，无任何外部请求；数据硬编码，见 samples.json 同源。 */
(function () {
  "use strict";

  /* ── Banner 轮播：3 张，3 秒一张，循环 ─────────────────── */
  function initBanner() {
    var root = document.querySelector("[data-banner]");
    if (!root) return;
    var slides = root.querySelectorAll(".slide");
    var dots = root.querySelectorAll(".dots i");
    if (!slides.length) return;
    var i = 0, timer = null;
    function show(n) {
      i = (n + slides.length) % slides.length;
      for (var k = 0; k < slides.length; k++) {
        slides[k].classList.toggle("on", k === i);
        if (dots[k]) dots[k].classList.toggle("on", k === i);
      }
      root.setAttribute("data-slide", String(i + 1));
    }
    function play() {
      stop();
      timer = setInterval(function () { show(i + 1); }, 3000);
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    show(0); play();
    root.addEventListener("pointerdown", stop);
    root.addEventListener("pointerup", play);
    root.addEventListener("mouseenter", stop);
    root.addEventListener("mouseleave", play);
    window.__banner = { show: show, current: function () { return i + 1; } };
  }

  /* ── 站点切换面板 ─────────────────────────────────────── */
  function initSite() {
    var open = document.querySelector("[data-site-open]");
    var mask = document.querySelector("[data-site-mask]");
    if (!open || !mask) return;
    open.addEventListener("click", function () { mask.classList.add("on"); });
    mask.addEventListener("click", function (e) {
      if (e.target === mask || e.target.closest("[data-site-close]") || e.target.closest(".sheet-i")) {
        mask.classList.remove("on");
      }
    });
  }

  /* ── 下拉刷新：指针下拉超过 55px 触发，1 秒后复位 ─────── */
  function initPullRefresh() {
    var screen = document.querySelector(".screen");
    var ptr = document.querySelector(".ptr");
    if (!screen || !ptr) return;
    var startY = null, pulled = false, busy = false, refreshing = false;
    var THRESHOLD = 55;
    screen.addEventListener("pointerdown", function (e) {
      if (screen.scrollTop > 0 || busy) return;
      startY = e.clientY;
    });
    screen.addEventListener("pointermove", function (e) {
      if (startY === null) return;
      var dy = e.clientY - startY;
      if (dy <= 0) { ptr.classList.remove("on"); return; }
      pulled = dy > THRESHOLD;
      ptr.classList.add("on");
      ptr.classList.toggle("spinning", pulled);
      ptr.querySelector(".ptx").textContent = pulled ? "松开立即刷新" : "下拉刷新";
    });
    function finish() {
      if (startY === null) return;
      startY = null;
      if (!pulled) { ptr.classList.remove("on", "spinning"); return; }
      busy = true;
      ptr.classList.add("on", "spinning");
      ptr.querySelector(".ptx").textContent = "正在刷新…";
      window.__ptr = { refreshing: true };
      setTimeout(function () {
        busy = false; pulled = false; refreshing = true;
        ptr.querySelector(".ptx").textContent = "已更新 · 刚刚";
        window.__ptr = { refreshing: false, done: true, at: Date.now() };
        setTimeout(function () { ptr.classList.remove("on", "spinning"); }, 650);
      }, 1000);
    }
    screen.addEventListener("pointerup", finish);
    screen.addEventListener("pointercancel", function () { startY = null; ptr.classList.remove("on", "spinning"); });
    window.__ptr = { refreshing: refreshing };
  }

  /* ── 占位页：读 query 参数显示目标名 ──────────────────── */
  function initPlaceholder() {
    var host = document.querySelector("[data-ph]");
    if (!host) return;
    var q = new URLSearchParams(location.search);
    var name = q.get("name") || "未命名入口";
    var kind = q.get("kind") || "页面占位";
    var back = q.get("back") || "index.html";
    document.title = name + " · 占位页";
    var el = function (s) { return host.querySelector(s); };
    host.querySelectorAll("[data-ph-name]").forEach(function (n) { n.textContent = name; });
    host.querySelectorAll("[data-ph-kind]").forEach(function (n) { n.textContent = kind; });
    if (el("[data-ph-back]")) el("[data-ph-back]").setAttribute("href", back);
    if (el("[data-ph-back2]")) el("[data-ph-back2]").setAttribute("href", back);
    host.setAttribute("data-ph-ready", "1");
  }

  document.addEventListener("DOMContentLoaded", function () {
    initBanner(); initSite(); initPullRefresh(); initPlaceholder();
    document.documentElement.setAttribute("data-js", "ready");
  });
})();
