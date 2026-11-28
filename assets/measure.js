/* 对比画板的实测数字：页面加载后由 DOM 量取，不手写。 */
(function () {
  "use strict";
  function q(root, sel) { return root.querySelector(sel); }
  function n(root, sel) { return root.querySelectorAll(sel).length; }
  function set(k, v) {
    var el = document.querySelector('[data-f="' + k + '"]');
    if (el) el.textContent = String(v);
  }
  document.addEventListener("DOMContentLoaded", function () {
    var L = document.querySelector('[data-board="normal"]');
    var R = document.querySelector('[data-board="hidden"]');
    if (!L || !R) return;
    set("left-res", n(L, '[data-sec="res"]'));
    set("left-more", n(L, '[data-more="res"]'));
    set("right-res", n(R, '[data-sec="res"]'));
    set("right-more", n(R, '[data-more="res"]'));
    var la = q(L, '[data-sec="act"]'), lf = q(L, '[data-sec="feed"]');
    var ra = q(R, '[data-sec="act"]'), rf = q(R, '[data-sec="feed"]');
    function gap(a, b) {
      if (!a || !b) return "-";
      return Math.round(b.getBoundingClientRect().top - a.getBoundingClientRect().bottom);
    }
    set("left-gap", gap(la, lf));
    set("right-gap", gap(ra, rf));
    document.documentElement.setAttribute("data-measured", "1");
  });
})();
