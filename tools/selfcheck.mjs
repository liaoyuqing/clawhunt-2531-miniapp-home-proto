#!/usr/bin/env node
/**
 * 静态自检：不需要浏览器、不需要联网、不需要安装依赖。
 * 用法：node tools/selfcheck.mjs
 * 退出码 0 = 全部断言通过；非 0 = 有断言失败。
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (p) => fs.readFileSync(path.join(ROOT, p), "utf8");
let pass = 0, fail = 0;
const ok = (name, cond, extra = "") => {
  if (cond) { pass++; console.log("PASS  " + name + (extra ? "  [" + extra + "]" : "")); }
  else { fail++; console.log("FAIL  " + name + (extra ? "  [" + extra + "]" : "")); }
};
const count = (s, re) => (s.match(re) || []).length;

const ENTRIES = ["资源大厅","资源地图","活动","会议室预订","访客登记","报修","会员动态","我的权益"];
const FILES = ["index.html","home-authed.html","home-guest.html","home-skeleton.html",
               "home-error.html","home-empty-block.html","placeholder.html","interaction.md","samples.json",
               "assets/app.css","assets/app.js","assets/measure.js"];

console.log("== 文件存在性 ==");
for (const f of FILES) ok("存在 " + f, fs.existsSync(path.join(ROOT, f)));

const authed = read("home-authed.html");
const guest = read("home-guest.html");
const skel = read("home-skeleton.html");
const err = read("home-error.html");
const empty = read("home-empty-block.html");
const ph = read("placeholder.html");

console.log("== AC1 金刚区 8 入口 ==");
const names = [...authed.matchAll(/data-entry="([^"]+)"/g)].map(m => m[1]);
ok("入口数量 == 8", names.length === 8, "实际 " + names.length);
ok("入口名称逐字一致", JSON.stringify(names) === JSON.stringify(ENTRIES), names.join("/"));
const entryHrefs = [...authed.matchAll(/data-entry="[^"]+" href="([^"]+)"/g)].map(m => m[1]);
ok("8 个入口都带静态跳转（不依赖 JS / query）", entryHrefs.length === 8 && entryHrefs.every(h => /^ph-\d{2}-[a-z0-9-]+\.html$/.test(h)), entryHrefs[0] || "");
ok("8 个入口的跳转目标页在仓库里真实存在", entryHrefs.every(h => fs.existsSync(path.join(ROOT, h))), entryHrefs.length + " 个");
ok("占位目标页共 20 个（金刚区 8 + 查看全部 4 + Banner 1 + 活动 3 + 资源 3 + 播客 1）",
   fs.readdirSync(ROOT).filter(f => /^ph-\d{2}-[a-z0-9-]+\.html$/.test(f)).length === 20);
ok("每个目标页的目标名写死在 HTML 里（不靠 JS 注入）",
   fs.readdirSync(ROOT).filter(f => /^ph-\d{2}-/.test(f)).every(f => /<div class="ph-name" data-ph-name>[^<]+<\/div>/.test(fs.readFileSync(path.join(ROOT,f),"utf8"))));
ok("全站 HTML 不再出现 query 形态的占位链接",
   fs.readdirSync(ROOT).filter(f => f.endsWith(".html")).every(f => !fs.readFileSync(path.join(ROOT,f),"utf8").includes("placeholder.html?name=")));

console.log("== AC1 其他必备元素 ==");
ok("Banner 3 张", count(authed, /class="slide[ "]/g) === 3, "实际 " + count(authed, /class="slide[ "]/g));
ok("消息未读红点", /data-badge="3"/.test(authed) && /class="dot"/.test(authed));
ok("站点切换面板 3 项", count(authed, /data-site-item/g) === 3);
ok("本周活动 3 张卡", count(authed, /data-act /g) === 3);
ok("精选资源 3 条", count(authed, /class="rrow"/g) === 3);
ok("会员动态 2 条", count(authed, /data-feed/g) === 2);
ok("播客卡片 1 张", count(authed, /data-pod/g) === 1);
ok("播客含时长 28:41", /28:41/.test(authed));

console.log("== AC2 访客态 ==");
ok("资源区认证提示卡", /data-sec="res"[\s\S]{0,800}?认证后可见/.test(guest));
ok("动态区认证提示卡", /data-sec="feed"[\s\S]{0,800}?认证后可见/.test(guest));
ok("访客态无资源卡（应为 0）", count(guest, /class="rrow"/g) === 0, "实际 " + count(guest, /class="rrow"/g));
ok("访客态无动态条（应为 0）", count(guest, /class="drow"/g) === 0, "实际 " + count(guest, /class="drow"/g));
ok("认证引导条 + 完成认证按钮", /data-guide/.test(guest) && /完成认证/.test(guest));

console.log("== AC3 空区块对比 ==");
ok("对比画板两个 board", count(empty, /data-board=/g) === 2);
ok("右版无精选资源区块", !/data-board="hidden"[\s\S]*?data-sec="res"/.test(empty.split('data-board="hidden"')[1] || ""));

console.log("== AC4 骨架屏 / 异常 ==");
ok("骨架块 7 个", count(skel, /data-sk="/g) === 7, "实际 " + count(skel, /data-sk="/g));
ok("骨架屏无功能卡", count(skel, /data-entry/g) === 0);
ok("骨架屏无资源/动态/活动数据", count(skel, /data-res|data-feed|data-act/g) === 0);
ok("异常帧标题", /网络开小差了/.test(err));
ok("异常帧重新加载按钮", /data-retry/.test(err) && /重新加载/.test(err));
ok("异常帧无旧数据", count(err, /data-entry|data-res|data-feed|data-act/g) === 0);

console.log("== 离线自足 ==");
const webText = FILES.filter(f => /\.(html|css|js)$/.test(f)).map(f => read(f)).join("\n");
const ext = webText.match(/https?:\/\/[^\s"'<>)]+/g) || [];
ok("HTML/CSS/JS 内无任何外部 URL", ext.length === 0, ext.slice(0, 3).join(" "));
ok("无 <img src=http", !/<img[^>]+src="http/.test(webText));
ok("无 @import / url(http)", !/@import|url\(\s*["']?http/.test(webText));
ok("无外部 <script src=http / <link href=http", !/<(script|link)[^>]+(src|href)="http/.test(webText));

console.log("== 单文件版（standalone/）==");
const SADIR = path.join(ROOT, "standalone");
const SAF = fs.existsSync(SADIR) ? fs.readdirSync(SADIR).filter(f => f.endsWith(".html")) : [];
ok("standalone 下有 5 个单文件页面", SAF.length === 5, SAF.join(","));
const SATXT = SAF.map(f => fs.readFileSync(path.join(SADIR, f), "utf8"));
ok("单文件版不引用 assets/ 目录", SATXT.every(t => !t.includes("assets/")));
ok("单文件版不引用任何外部 URL", SATXT.every(t => !/https?:\/\//.test(t)));
ok("单文件版样式与脚本全部内联", SATXT.every(t => t.includes("<style>") && t.includes("<script>")));
ok("单文件版页面尺寸仍是 375x812", SATXT.every(t => t.includes("width:375px;height:812px")));

console.log("\n结果：" + pass + " passed, " + fail + " failed, 共 " + (pass + fail) + " 条断言");
process.exit(fail === 0 ? 0 : 1);
