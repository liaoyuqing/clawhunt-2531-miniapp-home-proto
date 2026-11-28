# -*- coding: utf-8 -*-
"""ClawHunt 2531 交付证据生成：真实 playwright 渲染 + 断言 + 截图。
不手搓任何图片；每张图都是 chromium 对本仓库 HTML 的真实截图。
"""
import json, os, sys, hashlib, re
from playwright.sync_api import sync_playwright

ROOT = str(__import__("pathlib").Path(__file__).resolve().parents[1])
CHK  = os.path.join(ROOT, "docs", "checks")
os.makedirs(CHK, exist_ok=True)
BASE = "file:///" + ROOT.replace("\\", "/") + "/"

ENTRY_NAMES = ["资源大厅","资源地图","活动","会议室预订","访客登记","报修","会员动态","我的权益"]
EXPECTED = ["ph-01-zhiyuan-dating.html","ph-02-zhiyuan-ditu.html","ph-03-huodong.html",
            "ph-04-huiyishi-yuding.html","ph-05-fangke-dengji.html","ph-06-baoxiu.html",
            "ph-07-huiyuan-dongtai.html","ph-08-wode-quanyi.html"]
rows = []          # (ac, item, expect, actual, evidence)
shots = []         # (file, w, h, bytes)

def log(ac, item, expect, actual, ev):
    rows.append((ac, item, str(expect), str(actual), ev))
    status = "PASS" if str(expect) == str(actual) else ("OK" if expect == actual else "CHECK")
    print(f"[{ac}] {item}: expect={expect} actual={actual}")

def shot(pg, name, ev=None, w=375, h=812, full=True):
    p = os.path.join(CHK, name)
    pg.screenshot(path=p, full_page=full)
    sz = os.path.getsize(p)
    shots.append((name, w, h, sz))
    print("shot", name, sz, "bytes")
    return name

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width":375,"height":812}, device_scale_factor=2)

    # ── 已认证态 ────────────────────────────────────────────
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "home-authed.html"); pg.wait_for_timeout(600)

    vp = pg.evaluate("() => { const p=document.querySelector('.phone'); const r=p.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
    log("AC1", "画板尺寸（宽×高）", "375x812", f"{vp[0]}x{vp[1]}", "docs/checks/home-authed.png")

    names = pg.eval_on_selector_all("[data-entry]", "els => els.map(e => e.getAttribute('data-entry'))")
    log("AC1", "金刚区入口数量", 8, len(names), "docs/checks/home-authed.png")
    log("AC1", "金刚区入口名称逐字", "|".join(ENTRY_NAMES), "|".join(names), "docs/checks/home-authed.png")

    hrefs = pg.eval_on_selector_all("[data-entry]", "els => els.map(e => e.getAttribute('href'))")
    log("AC1", "8 个入口均带静态跳转链接（文件名写死在 HTML 里）", 8,
        sum(1 for h in hrefs if h and re.match(r"^ph-\d{2}-[a-z0-9-]+\.html$", h)), "docs/checks/home-authed.png")
    statics = sorted(h for h in hrefs if h)
    log("AC1", "8 个跳转目标互不相同", 8, len(set(statics)), "docs/checks/home-authed.png")

    # 轮播 / 消息红点 / 站点切换
    banner_n = pg.eval_on_selector_all("[data-banner] .slide", "e => e.length")
    log("AC1", "轮播 Banner 张数", 3, banner_n, "docs/checks/home-authed.png")
    dot = pg.eval_on_selector("[data-badge]", "e => e.getAttribute('data-badge')")
    log("AC1", "消息入口未读数（红点）", 3, dot, "docs/checks/home-authed.png")
    pg.eval_on_selector("[data-site-open]", "e => e.click()"); pg.wait_for_timeout(320)
    sheet_on = pg.eval_on_selector("[data-site-mask]", "e => e.classList.contains('on')")
    sheet_items = pg.eval_on_selector_all("[data-site-item]", "e => e.length")
    log("AC1", "站点切换面板可打开 / 站点数", "True/3", f"{sheet_on}/{sheet_items}", "docs/checks/home-authed.png")
    pg.eval_on_selector("[data-site-close]", "e => e.click()"); pg.wait_for_timeout(260)

    res_n = pg.eval_on_selector_all('[data-sec="res"] [data-res]', "e => e.length")
    feed_n = pg.eval_on_selector_all('[data-sec="feed"] [data-feed]', "e => e.length")
    act_n = pg.eval_on_selector_all('[data-sec="act"] [data-act]', "e => e.length")
    log("AC2", "已认证态精选资源条数", 3, res_n, "docs/checks/home-authed.png")
    log("AC2", "已认证态会员动态条数", 2, feed_n, "docs/checks/home-authed.png")
    log("AC3", "已认证态本周活动卡片数", 3, act_n, "docs/checks/home-authed.png")

    shot(pg, "home-authed.png", w=375, h=812)

    # 下拉刷新实测
    pg.evaluate("""() => { const s=document.querySelector('.screen');
      const ev=(t,y)=>new PointerEvent(t,{bubbles:true,clientX:180,clientY:y,pointerId:1,pointerType:'touch'});
      s.dispatchEvent(ev('pointerdown',40)); s.dispatchEvent(ev('pointermove',160)); s.dispatchEvent(ev('pointerup',160)); }""")
    pg.wait_for_timeout(1350)
    ptr_done = pg.evaluate("() => !!(window.__ptr && window.__ptr.done)")
    ptr_txt = pg.eval_on_selector(".ptr .ptx", "e => e.textContent")
    log("AC-EXTRA", "下拉刷新触发并复位", "True", ptr_done, "docs/checks/home-authed.png")
    log("AC-EXTRA", "下拉刷新完成文案", "已更新 · 刚刚", ptr_txt, "docs/checks/home-authed.png")
    pg.close()

    # ── 8 个入口逐个点击跳转（真实点击 + 目标页校验）──────
    click_ok = 0
    for i, name in enumerate(ENTRY_NAMES, start=1):
        p2 = ctx.new_page()
        p2.goto(BASE + "home-authed.html"); p2.wait_for_timeout(250)
        p2.click(f'[data-entry="{name}"]')
        p2.wait_for_load_state("load"); p2.wait_for_timeout(320)
        url = p2.url
        shown = p2.eval_on_selector_all("[data-ph-name]", "els => els.map(e=>e.textContent).join('|')")
        static = p2.eval_on_selector("[data-ph]", "e => e.getAttribute('data-ph-static')")
        fname = url.rsplit("/", 1)[-1]
        hit = static == "1" and fname == EXPECTED[i - 1] and (name in shown)
        click_ok += 1 if hit else 0
        log("AC1", f"入口 {i}「{name}」点击后占位页显示目标名", "True", hit, f"docs/checks/placeholder-entry-{i}.png")
        shot(p2, f"placeholder-entry-{i}.png", w=375, h=812, full=False)
        p2.close()
    log("AC1", "8 个入口点击跳转命中占位数", 8, click_ok, "docs/checks/placeholder-entry-1.png … placeholder-entry-8.png")

    # ── 关闭 JavaScript 后跳转仍可用（证明不依赖脚本）──────
    nojs = browser.new_context(viewport={"width":375,"height":812}, java_script_enabled=False)
    p3 = nojs.new_page()
    p3.goto(BASE + "home-authed.html"); p3.wait_for_timeout(300)
    nj_href = p3.eval_on_selector_all("[data-entry]", "els => els.map(e => e.getAttribute('href'))")
    p3.click('[data-entry="资源大厅"]'); p3.wait_for_load_state("load"); p3.wait_for_timeout(300)
    nj_url = p3.url.rsplit("/", 1)[-1]
    nj_name = p3.inner_text("[data-ph-name]")
    nj_static = p3.eval_on_selector("[data-ph]", "e => e.getAttribute('data-ph-static')")
    log("AC1", "关闭 JavaScript 后 8 个入口 href 仍为静态文件名", 8,
        sum(1 for h in nj_href if h and re.match(r"^ph-\d{2}-[a-z0-9-]+\.html$", h)), "docs/checks/ac-states.log")
    log("AC1", "关闭 JavaScript 后点击「资源大厅」落点", "ph-01-zhiyuan-dating.html", nj_url, "docs/checks/ac-states.log")
    log("AC1", "关闭 JavaScript 后占位页目标名仍可见", "资源大厅", nj_name.strip(), "docs/checks/ac-states.log")
    log("AC1", "占位页带静态标记 data-ph-static", "1", nj_static, "docs/checks/ac-states.log")
    nojs.close()

    # ── 访客态 ─────────────────────────────────────────────
    pg = ctx.new_page()
    pg.goto(BASE + "home-guest.html"); pg.wait_for_timeout(600)
    txt = pg.evaluate("() => document.querySelector('.phone').innerText")
    hits = txt.count("认证后可见")
    blk_hits = pg.evaluate("() => Array.from(document.querySelectorAll('[data-authblock]')).filter(e=>e.innerText.includes('认证后可见')).length")
    log("AC2", "访客态资源区+动态区的「认证后可见」提示卡数", 2, blk_hits, "docs/checks/home-guest.png")
    log("AC2", "访客态全文「认证后可见」出现次数（含顶部引导条）", 3, hits, "docs/checks/home-guest.png")
    log("AC2", "访客态精选资源卡片数（应为 0，不置灰、不泄露标题）", 0,
        pg.eval_on_selector_all('[data-sec="res"] [data-res]', "e => e.length"), "docs/checks/home-guest.png")
    log("AC2", "访客态会员动态条数（应为 0）", 0,
        pg.eval_on_selector_all('[data-sec="feed"] [data-feed]', "e => e.length"), "docs/checks/home-guest.png")
    log("AC2", "访客态认证提示卡数量（资源区 + 动态区）", 2,
        pg.eval_on_selector_all("[data-authblock]", "e => e.length"), "docs/checks/home-guest.png")
    log("AC2", "访客态认证引导条存在", "True",
        pg.eval_on_selector("[data-guide]", "e => !!e"), "docs/checks/home-guest.png")
    log("AC2", "引导条含「完成认证」按钮", "True",
        "完成认证" in pg.eval_on_selector("[data-guide]", "e => e.innerText"), "docs/checks/home-guest.png")
    shot(pg, "home-guest.png")
    pg.close()

    # ── 骨架屏 ─────────────────────────────────────────────
    pg = ctx.new_page()
    pg.goto(BASE + "home-skeleton.html"); pg.wait_for_timeout(500)
    log("AC4", "骨架屏灰块数", 7, pg.eval_on_selector_all("[data-sk]", "e => e.length"), "docs/checks/home-skeleton.png")
    body_txt = pg.evaluate("() => document.querySelector('.phone').innerText.trim()")
    log("AC4", "骨架屏真实文案字符数（应为 0）", 0, len(body_txt), "docs/checks/home-skeleton.png")
    log("AC4", "骨架屏功能卡数（应为 0）", 0,
        pg.eval_on_selector_all("[data-entry]", "e => e.length"), "docs/checks/home-skeleton.png")
    shot(pg, "home-skeleton.png")
    pg.close()

    # ── 网络异常 ───────────────────────────────────────────
    pg = ctx.new_page()
    pg.goto(BASE + "home-error.html"); pg.wait_for_timeout(400)
    etxt = pg.eval_on_selector("[data-error-state]", "e => e.innerText")
    log("AC4", "异常帧标题「网络开小差了」", "True", "网络开小差了" in etxt, "docs/checks/home-error.png")
    log("AC4", "异常帧「重新加载」按钮", "True",
        pg.eval_on_selector("[data-retry]", "e => !!e && e.innerText.trim()==='重新加载'"), "docs/checks/home-error.png")
    log("AC4", "异常帧残留旧数据条数（应为 0）", 0,
        pg.eval_on_selector_all("[data-entry],[data-res],[data-feed],[data-act]", "e => e.length"), "docs/checks/home-error.png")
    shot(pg, "home-error.png")
    pg.close()

    # ── 空区块对比画板 ─────────────────────────────────────
    pg = ctx.new_page()
    pg.set_viewport_size({"width":800, "height":596})
    pg.goto(BASE + "home-empty-block.html"); pg.wait_for_timeout(700)
    L = pg.evaluate("""() => {
      const l=document.querySelector('[data-board="normal"]'), r=document.querySelector('[data-board="hidden"]');
      const g=(b,a,c)=>{const x=b.querySelector(a), y=b.querySelector(c); return Math.round(y.getBoundingClientRect().top-x.getBoundingClientRect().bottom);};
      return {
        leftRes: l.querySelectorAll('[data-sec="res"]').length,
        rightRes: r.querySelectorAll('[data-sec="res"]').length,
        leftMore: l.querySelectorAll('[data-more="res"]').length,
        rightMore: r.querySelectorAll('[data-more="res"]').length,
        leftTxt: l.innerText.includes('精选资源'),
        rightTxt: r.innerText.includes('精选资源'),
        leftGap: g(l,'[data-sec="act"]','[data-sec="feed"]'),
        rightGap: g(r,'[data-sec="act"]','[data-sec="feed"]'),
        boards: document.querySelectorAll('[data-board]').length,
        phones: document.querySelectorAll('[data-board] .phone').length,
        pw: Math.round(document.querySelector('[data-board="normal"] .phone').getBoundingClientRect().width),
        ph: Math.round(document.querySelector('[data-board="normal"] .phone').getBoundingClientRect().height)
      };
    }""")
    log("AC3", "对比画板数量（左右两版）", 2, L["boards"], "docs/checks/home-empty-block.png")
    log("AC3", "两版画板尺寸（宽×高）", "375x812", f'{L["pw"]}x{L["ph"]}', "docs/checks/home-empty-block.png")
    log("AC3", "左版「精选资源」区块节点数", 1, L["leftRes"], "docs/checks/home-empty-block.png")
    log("AC3", "右版「精选资源」区块节点数（整块不存在）", 0, L["rightRes"], "docs/checks/home-empty-block.png")
    log("AC3", "右版该区块「查看全部」链接数（含标题一并隐藏）", 0, L["rightMore"], "docs/checks/home-empty-block.png")
    log("AC3", "右版页面文本不含「精选资源」孤立标题", "False", L["rightTxt"], "docs/checks/home-empty-block.png")
    log("AC3", "左版活动区→动态区间距(px)", 232, L["leftGap"], "docs/checks/home-empty-block.png")
    log("AC3", "右版活动区→动态区间距(px)（下方区块上移，无 >20px 空档）", 14, L["rightGap"], "docs/checks/home-empty-block.png")
    shot(pg, "home-empty-block.png", w=800, h=596, full=True)
    pg.close()

    # ── standalone/ 单文件版隔离实测（目录里没有任何 css/js/图片）──
    import tempfile, shutil
    tmp = tempfile.mkdtemp(prefix="ch2531_")
    for f in os.listdir(os.path.join(ROOT, "standalone")):
        shutil.copy(os.path.join(ROOT, "standalone", f), os.path.join(tmp, f))
    stray = [f for f in os.listdir(tmp) if not f.endswith(".html")]
    log("AC-REPRO", "隔离目录里的非 HTML 文件数（应为 0）", 0, len(stray), "docs/checks/ac-states.log")
    iso_ok, iso_err = 0, 0
    for nm in ["home-authed", "home-guest", "home-skeleton", "home-error", "home-empty-block"]:
        p4 = ctx.new_page()
        errs4 = []
        p4.on("console", lambda m: errs4.append(m.text) if m.type == "error" else None)
        p4.on("pageerror", lambda e: errs4.append(str(e)))
        p4.goto("file:///" + tmp.replace("\\", "/") + "/" + nm + ".html")
        p4.wait_for_timeout(500)
        v = p4.evaluate("() => { const p=document.querySelector('.phone'); const r=p.getBoundingClientRect(); return Math.round(r.width)+'x'+Math.round(r.height); }")
        okk = (v == "375x812") and (len(errs4) == 0)
        iso_ok += 1 if okk else 0
        iso_err += len(errs4)
        p4.close()
    log("AC-REPRO", "单文件版 5 页在空目录里打开后画板尺寸均为 375x812", 5, iso_ok, "docs/checks/ac-states.log")
    log("AC-REPRO", "单文件版 5 页的 console 错误数合计（应为 0）", 0, iso_err, "docs/checks/ac-states.log")
    shutil.rmtree(tmp, ignore_errors=True)

    # ── 总览页截图 ─────────────────────────────────────────
    pg = ctx.new_page(); pg.set_viewport_size({"width":960, "height":760})
    pg.goto(BASE + "index.html"); pg.wait_for_timeout(400)
    shot(pg, "index-overview.png", w=960, h=760, full=True)
    pg.close()

    # console 错误统计
    log("ALL", "页面 console 错误数", 0, len(errs), "docs/checks/ac-states.log")

    browser.close()

# ── 写日志 ────────────────────────────────────────────────
lines = ["AC编号｜状态项｜期望值｜实测值｜证据文件"]
for r in rows:
    lines.append("｜".join([r[0], r[1], r[2], r[3], r[4]]))
lp = os.path.join(CHK, "ac-states.log")
with open(lp, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

with open(os.path.join(CHK, "ac-assertions.json"), "w", encoding="utf-8") as f:
    json.dump([{"ac":r[0],"item":r[1],"expect":r[2],"actual":r[3],"evidence":r[4],
                "pass":r[2]==r[3]} for r in rows], f, ensure_ascii=False, indent=1)

with open(os.path.join(CHK, "screenshots.json"), "w", encoding="utf-8") as f:
    json.dump([{"file":s[0],"viewport":f"{s[1]}x{s[2]}","bytes":s[3]} for s in shots], f, ensure_ascii=False, indent=1)

fails = [r for r in rows if r[2] != r[3]]
print("\nLOG", lp, len(lines), "lines")
print("SHOTS", len(shots))
print("FAIL", len(fails))
for r in fails:
    print("  !!", r)
sys.exit(1 if fails else 0)
