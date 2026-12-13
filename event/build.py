# -*- coding: utf-8 -*-
"""イベント用 Million March（ぼくの隊長）を、本体の million_march.html から生成する。

本体は触らない。ここに書いた置き換えを順に当てて event/million_march.html を書き出す。
置き換えは「ちょうど n 回一致」を確かめ、合わなければ止まる（本体が変わって当たらなくなったら気づけるように）。

    python event/build.py
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "million_march.html")
DST = os.path.join(HERE, "million_march.html")

with io.open(SRC, "r", encoding="utf-8") as f:
    html = f.read()


def rep(old, new, n=1):
    global html
    c = html.count(old)
    if c != n:
        sys.exit("置き換え失敗: %d 回のはずが %d 回: %r" % (n, c, old[:60]))
    html = html.replace(old, new)


def rep_re(pattern, new, n):
    global html
    html, c = re.subn(pattern, new, html)
    if c != n:
        sys.exit("置き換え失敗(正規表現): %d 回のはずが %d 回: %r" % (n, c, pattern))


# --- 置き場所が event/ に変わるので、素材と戻り先のパスを直す ---
rep('"assets/', '"../assets/', 9)          # アイコン2・prepared・v2/v2g/evolve/level-units・bgm・backgrounds
rep("url(assets/", "url(../assets/", 2)    # マップの雲・ランキングの背景
rep("'assets/", "'../assets/", 1)
rep('<link rel="manifest" href="million_march.webmanifest">', "")   # 本体のPWA設定は使わない
rep('href="./">ほかのゲームを選ぶ</a>', 'href="index.html">べつの隊長をかく</a>', 2)
rep('href="feedback.html?game=million"', 'href="../feedback.html?game=million"', 2)

# --- 保存のキーを分ける（本体の Million March と同じ origin で動くため、続き・設定・記録が混ざらないように） ---
rep('get(k, d) { try { const v = localStorage.getItem(k);', 'get(k, d) { try { const v = localStorage.getItem("ev:" + k);')
rep('set(k, v) { try { localStorage.setItem(k, JSON.stringify(v));', 'set(k, v) { try { localStorage.setItem("ev:" + k, JSON.stringify(v));')
rep('del(k) { try { localStorage.removeItem(k);', 'del(k) { try { localStorage.removeItem("ev:" + k);')
rep('"zg.best"', '"ev:zg.best"', 2)
rep('const MAP_KEY = "mm.map";', 'const MAP_KEY = "ev:mm.map";')   # マップは store を通さず直接読み書きしている

# --- ランキングは本体と同じ GAS に、別のゲーム "nagasaki" として記録する。プレイ回数は送らない ---
# GAS は知らないゲーム名を geigeki 扱いにするので、?view=players に nagasaki があるとき（ranking-gas.js の更新後）だけ使う
rep('const GAME_ID = "million";', '''const GAME_ID = "nagasaki";
let rankReady = false;   // 受け側が長崎クエストに対応していると確かめられたら true（それまでランキングは出さない・送らない）
/* AIへの注文で楽にしたゲームは、ランキングに入れない。兵力はマップに残って次の面へ続くので、一度でも使ったら、隊長をとりなおすまで（ev: が消えるまで）対象外 */
function markEased() { const o = Order.all(); if (o.enemy < 1 || o.speed < 1 || o.army > 0 || o.food > 1 || o.giant === false) store.set("rk.eased", 1); }''')
rep("function countPlay() {\n  if (!RANKING_API) return;\n", "function countPlay() {\n  markEased();\n  return;   // 長崎クエストは、プレイ回数を送らない\n")
rep('if (RANKING_API) document.getElementById("btnRankTitle").hidden = false;',
    '''if (RANKING_API && location.protocol !== "file:") fetch(RANKING_API + "?view=players", { cache: "no-store" }).then((r) => r.json()).then((d) => {
  if (!d.players || typeof d.players[GAME_ID] !== "number") return;
  rankReady = true; document.getElementById("btnRankTitle").hidden = false;
}).catch(() => {});''')
rep("const on = !!RANKING_API;", 'const eased = store.get("rk.eased", 0) === 1, on = rankReady && !eased;')
rep('document.getElementById("btnRankRec").hidden = !on;', 'document.getElementById("btnRankRec").hidden = !rankReady;')
rep('recName.value = store.get("mm.name", "");', 'recName.value = store.get("mm.name", "") || HERO_NAME;')
rep('recMsg.textContent = on ? "今週のランキングに記録を残そう" : "";',
    'recMsg.textContent = on ? "ランキングはみんなに見えるよ。本名は入れないでね" : rankReady ? "AIに注文して楽にしたゲームは、ランキングに入らないよ" : "";')
rep("if (!RANKING_API || !lastResult || registered) return;", "if (!rankReady || !lastResult || registered) return;")
rep('placeholder="なまえ（12文字まで）"', 'placeholder="ニックネーム（12文字まで）"')

# --- 名前（事業名が決まるまで仮） ---
rep("<title>Million March</title>", "<title>長崎クエスト</title>")
rep("<h1>Million March</h1>", "<h1>長崎クエスト</h1>")
rep('<meta name="apple-mobile-web-app-title" content="Million March">', '<meta name="apple-mobile-web-app-title" content="長崎クエスト">')

# --- 落書きの隊長 ---
HERO = r'''
/* ===== 落書きの隊長（イベント用）=====
   event/index.html で取り込んだ落書き（白を抜いた PNG の dataURL）を localStorage から読み、
   先頭の兵と「隊長」の段の兵を、その絵で描く。2コマ目は少し傾けて歩いているように見せる */
const Hero = (() => {
  const url = (() => { try { return localStorage.getItem("ev:hero") || ""; } catch (e) { return ""; } })();
  /* チーム（3人組）の落書き。先頭は今の番の子、「隊長」の段の兵には仲間の落書きも混ぜる */
  const teamUrls = (() => { try { return (JSON.parse(localStorage.getItem("ev:team") || "[]") || []).map((m) => m && m.url).filter(Boolean); } catch (e) { return []; } })();
  const sets = [];       // [frames]（読み込めたものから入る）
  let frames = null;     // 今の番の子
  function load(src, mine) {
    const img = new Image();
    img.onload = () => {
      const w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) return;
      const fr = [1, 2].map((f) => {
        const c = document.createElement("canvas");
        c.width = Math.round(w * 1.2); c.height = Math.round(h * 1.1);
        const g = c.getContext("2d");
        g.translate(c.width / 2, c.height);
        if (f === 2) { g.rotate(0.07); g.scale(1.04, 0.96); }
        // 白いふちどり：白く塗った同じ形を8方向にずらして敷き、その上に絵を置く（暗い地面でも黒い線が見える）
        const sil = document.createElement("canvas"); sil.width = w; sil.height = h;
        const sg = sil.getContext("2d");
        sg.drawImage(img, 0, 0); sg.globalCompositeOperation = "source-in"; sg.fillStyle = "#fff"; sg.fillRect(0, 0, w, h);
        const o = Math.max(2, Math.round(Math.max(w, h) * 0.028));
        for (let a = 0; a < 8; a++) g.drawImage(sil, -w / 2 + Math.cos(a * Math.PI / 4) * o, -h + Math.sin(a * Math.PI / 4) * o, w, h);
        g.drawImage(img, -w / 2, -h, w, h);
        return c;
      });
      if (mine) frames = fr;
      sets.push(fr);
    };
    img.src = src;
  }
  if (url) load(url, true);
  teamUrls.filter((u) => u !== url).forEach((u) => load(u, false));
  const ok = () => !!frames;
  /** 足元合わせ：下端中央を (x, y) に置き、高さ h で描く。pick があれば仲間の落書きから選ぶ（兵ごとに決まった子） */
  function foot(ctx, x, y, h, frame, pick) {
    const fr = pick != null && sets.length > 1 ? sets[Math.floor(pick * 997) % sets.length] : frames;
    if (!fr) return false;
    const c = fr[frame === 2 ? 1 : 0], w = (h * c.width) / c.height;
    ctx.drawImage(c, x - w / 2, y - h, w, h);
    return true;
  }
  return { ok, foot, has: !!url };
})();

/* ===== AIに注文（イベント用）=====
   子どもの注文（声・文字）を、AI が「設定」に書き換える。設定はゲームの数か所（敵の数・速さ・景色・曲・隊長の大きさ・
   最初の仲間の数・長崎のアイテムの量・巨人）だけに効く。コードそのものは書き換えないので、何を言っても壊れない。
   設定は ev:order に残り、3人の注文が積み重なっていく（新しいチームを取り込むと消える） */
const ORDER_DEFAULT = { enemy: 1, speed: 1, army: 0, theme: "", bgm: "", hero: 1, food: 1, giant: true };
const Order = (() => {
  let o = Object.assign({}, ORDER_DEFAULT);
  try { Object.assign(o, JSON.parse(localStorage.getItem("ev:order") || "{}") || {}); } catch (e) {}
  const api = {
    get enemy() { return o.enemy; }, get speed() { return o.speed; }, get army() { return o.army; },
    get theme() { return o.theme; }, get bgm() { return o.bgm; }, get hero() { return o.hero; },
    get food() { return o.food; }, get giant() { return o.giant; },
    all: () => Object.assign({}, o),
    set(n) { o = Object.assign({}, n); try { localStorage.setItem("ev:order", JSON.stringify(o)); } catch (e) {} },
    /** 景色の差し替え。theme は背景の絵のファイル名の一部（"inasayama" など） */
    themeObj() {
      if (!o.theme) return null;
      return STAGE_THEMES.concat(EXTRA_THEMES).find((t) => t.file.indexOf(o.theme) >= 0) || null;
    },
  };
  return api;
})();

'''
rep("/** 追加素材（XSprites）→ 既存素材（SpriteKit）の順で描く */", HERO + "/** 追加素材（XSprites）→ 既存素材（SpriteKit）の順で描く */")

# 先頭の兵に印をつける（placeCrowd は units[0] を最前列に置く）
rep("    flag: i % 53 === 11,  // 大軍になったら旗を掲げる兵\n",
    "    flag: i % 53 === 11,  // 大軍になったら旗を掲げる兵\n    lead: i === 0,        // 先頭の兵（落書きの隊長を描く）\n")

# 描くとき：味方の先頭と「隊長」の段は落書きで。武器は重ねない
rep("  const sid = SP.first(ids);\n  if (sid && SP.foot(ctx, sid, p.x, feet, h * 1.08)) {",
    "  if (ally && (u.lead || r === 1) && Hero.ok()) {\n"
    "    if (u.lead) {   // 先頭の隊長は足元に金色の光の輪を出して目立たせる\n"
    "      ctx.strokeStyle = 'rgba(255,214,120,.9)'; ctx.lineWidth = Math.max(1.5, p.s * 0.09);\n"
    "      ctx.beginPath(); ctx.ellipse(p.x, p.y, p.s * 0.9, p.s * 0.28, 0, 0, Math.PI * 2); ctx.stroke();\n"
    "      ctx.fillStyle = 'rgba(255,214,120,.18)'; ctx.fill();\n"
    "    }\n"
    "    Hero.foot(ctx, p.x, feet, h * 1.08 * (u.lead ? 3.2 * Order.hero : 1.3), frame, u.lead ? null : u.ph);\n"
    "    return;\n"
    "  }\n"
    "  const sid = SP.first(ids);\n  if (sid && SP.foot(ctx, sid, p.x, feet, h * 1.08)) {")

# 落書きがまだ無いときは取り込みページへ
rep("const ovTitle = document.getElementById(\"ovTitle\");",
    "const ovTitle = document.getElementById(\"ovTitle\");\n"
    "if (!Hero.has && !location.search.includes(\"nohero\")) location.replace(\"index.html\");")

# --- 背景を長崎の風景に（ChatGPT で制作・event/assets/backgrounds/、1536×1024 webp） ---
rep('img.src = "../assets/backgrounds/" + theme.file;', 'img.src = "assets/backgrounds/" + theme.file;')
rep('sec.style.backgroundImage = "url(../assets/backgrounds/" + a.file + ".webp)";', 'sec.style.backgroundImage = "url(assets/backgrounds/" + a.file + ".webp)";')
rep("""  { name: "翠緑の遺跡", file: "level_01_02_valley.png",   mist: [22, 91, 84],  sky: ["#70aaa9", "#c1d5bf", "#144f50"] },
  { name: "黄金の砂漠", file: "level_03_04_desert.png",   mist: [110, 70, 30], sky: ["#d9b77a", "#f0dcae", "#6b4a26"] },
  { name: "氷雪の神殿", file: "level_05_06_snow.png",     mist: [60, 90, 130], sky: ["#9fc3dc", "#e6f0f5", "#3b5a74"] },
  { name: "灼熱の要塞", file: "level_07_08_volcano.png",  mist: [90, 25, 15],  sky: ["#b8583a", "#e8a066", "#3a1a14"] },
  { name: "天空の聖域", file: "level_09_10_sky.png",      mist: [120, 100, 60], sky: ["#8fc1e8", "#f6e7c0", "#6c7fa0"] },
];""",
"""  { name: "眼鏡橋の朝", file: "nagasaki_01_meganebashi.webp", mist: [60, 110, 120], sky: ["#8fc0c8", "#d8e8e0", "#2d5a60"] },
  { name: "夕焼けの出島", file: "nagasaki_02_dejima.webp",   mist: [150, 90, 40],  sky: ["#e8a050", "#f6d8a0", "#7a4020"] },
  { name: "稲佐山の夜景", file: "nagasaki_03_inasayama.webp", mist: [30, 40, 90],   sky: ["#2a3a7a", "#6a78b8", "#0c1030"] },
  { name: "軍艦島の夕日", file: "nagasaki_04_gunkanjima.webp", mist: [120, 40, 30], sky: ["#c85a3a", "#f0a060", "#4a1a14"] },
  { name: "天空のグラバー園", file: "nagasaki_05_glover.webp", mist: [140, 130, 110], sky: ["#8fc1e8", "#f6e7c0", "#6c7fa0"] },
];
/* エンドレス（11面〜）は、長崎の祭りと街を順に巡る */
const EXTRA_THEMES = [
  { name: "ランタンの夜", file: "nagasaki_06_lantern.webp", mist: [120, 40, 40],  sky: ["#4a1a2a", "#c04040", "#1a0810"] },
  { name: "くんちの秋", file: "nagasaki_07_kunchi.webp",    mist: [140, 120, 100], sky: ["#7fb0d8", "#f0e0c0", "#405070"] },
  { name: "坂の街と路面電車", file: "nagasaki_08_tram.webp", mist: [120, 140, 150], sky: ["#5fa8e0", "#e8f0f8", "#2a5080"] },
];""")
rep("const themeFor = (st) => STAGE_THEMES[themeIndex(st)];",
    "const themeFor = (st) => Order.themeObj() || (st > 10 ? EXTRA_THEMES[(st - 11) % EXTRA_THEMES.length] : STAGE_THEMES[themeIndex(st)]);")
rep("""  { name: "翠緑の遺跡", file: "level_01_02_valley", nodes: [1, 2] },
  { name: "黄金の砂漠", file: "level_03_04_desert", nodes: [3, "b3", 4] },
  { name: "氷雪の神殿", file: "level_05_06_snow", nodes: [5, 6, "b6"] },
  { name: "灼熱の要塞", file: "level_07_08_volcano", nodes: [7, 8] },
  { name: "天空の聖域", file: "level_09_10_sky", nodes: [9, "b9", 10] },
  { name: "果てなき遠征", file: "level_09_10_sky", nodes: ["ex"], ex: true },""",
"""  { name: "眼鏡橋の朝", file: "nagasaki_01_meganebashi", nodes: [1, 2] },
  { name: "夕焼けの出島", file: "nagasaki_02_dejima", nodes: [3, "b3", 4] },
  { name: "稲佐山の夜景", file: "nagasaki_03_inasayama", nodes: [5, 6, "b6"] },
  { name: "軍艦島の夕日", file: "nagasaki_04_gunkanjima", nodes: [7, 8] },
  { name: "天空のグラバー園", file: "nagasaki_05_glover", nodes: [9, "b9", 10] },
  { name: "果てなき長崎めぐり", file: "nagasaki_06_lantern", nodes: ["ex"], ex: true },""")

# --- Google アナリティクスは送らない（本体サイトの集計にブースの回数が混ざるため）。感想は game=event で分ける ---
rep("""  if (localStorage.getItem('machino-ai-noga') === '1' || location.hostname !== 'machino-ai.jp') {
    window['ga-disable-G-740PJ5K47G'] = true;
  }""", """  window['ga-disable-G-740PJ5K47G'] = true;   // イベント版は計測しない""")
rep('href="../feedback.html?game=million"', 'href="../feedback.html?game=event"', 2)

# --- 長崎のアイテム（道に落ちている。拾うと兵力が増え、図鑑にたまる） ---
FOODS = r"""
/* ===== 長崎のアイテム（イベント用）=====
   道の端に落ちている。通ると拾えて兵力が少し増え、クリア画面の図鑑にたまる。絵は event/assets/items/（ChatGPT で制作・白抜き） */
const FOODS = [
  { id: "castella", name: "カステラ" },
  { id: "champon", name: "ちゃんぽん" },
  { id: "saraudon", name: "皿うどん" },
  { id: "kakuni", name: "角煮まんじゅう" },
  { id: "turkish", name: "トルコライス" },
  { id: "milkseki", name: "ミルクセーキ" },
];
const FOOD_BONUS = 0.08;     // 拾ったときの兵力の伸び（8%・最低+3）
const foodImgs = {};
for (const f of FOODS) { const im = new Image(); im.src = "assets/items/" + f.id + ".webp"; foodImgs[f.id] = im; }
const foodsGot = () => store.get("mm.foods", {}) || {};
function eatFood(it) {
  it.got = 1;
  const before = crowd.count;
  setCount(Math.max(before + 3, Math.round(before * (1 + FOOD_BONUS))));
  popText(it.food.name + "！ +" + fmt(crowd.count - before), C.gold, it.z, true);
  const got = foodsGot(); got[it.food.id] = (got[it.food.id] || 0) + 1; store.set("mm.foods", got);
  for (let i = 0; i < 16; i++) puff(it.x + rnd(-.5, .5), rnd(.6, 1.6), it.z, C.gold, 1);
  addFx("fx_spark", it.x, 1.4, it.z, 1.6, 0.5, 1.2);
  Snd.great(); vib(20); bumpArmy();
}
function drawFood(it) {
  if (it.got > 0) return;
  const bob = Math.sin(time * 3 + it.z) * 0.12;
  const b = proj(it.x, 0.55 + bob, it.z), g = proj(it.x, 0, it.z);
  if (!b || !g) return;
  const s = g.s;
  const alpha = Math.max(0, Math.min(1, (DRAW_Z - (it.z - cam.z)) / 34));
  if (alpha <= 0 || s < 2) return;
  ctx.globalAlpha = alpha;
  ctx.fillStyle = "rgba(0,0,0,.22)";
  ctx.beginPath(); ctx.ellipse(g.x, g.y, s * 0.55, s * 0.16, 0, 0, 6.2832); ctx.fill();
  const im = foodImgs[it.food.id], h = 1.5 * s;
  if (im && im.complete && im.naturalWidth) {
    const w = h * im.naturalWidth / im.naturalHeight;
    ctx.drawImage(im, b.x - w / 2, b.y - h / 2, w, h);
  } else {
    ctx.fillStyle = C.gold; ctx.beginPath(); ctx.arc(b.x, b.y, s * 0.5, 0, 6.2832); ctx.fill();
  }
  ctx.globalAlpha = 1;
}
/** クリア画面に出す「集めた長崎のもの」 */
function foodsSummary() {
  const got = foodsGot(), names = FOODS.filter((f) => got[f.id]).map((f) => f.name);
  return names.length ? "集めた長崎のもの（" + names.length + "/" + FOODS.length + "）：" + names.join("・") : "道に落ちている長崎のものを拾うと、兵力が増えて図鑑にたまる。";
}

"""
rep("/* --- 宝箱 -------------------------------------------------- */", FOODS + "/* --- 宝箱 -------------------------------------------------- */")

# 置く：2ゲートに1つ、ゲートとゲートの間の道の端に
rep("    z += rnd(gap, gap + 6);\n\n    // 道の途中に巨人。",
    "    z += rnd(gap, gap + 6);\n"
    "    if (Order.food > 0 && i % (Order.food >= 2 ? 1 : 2) === 0) {   // 注文で量が変わる（0=なし・1=2ゲートに1つ・2=毎ゲート・3=左右両方）\n"
    "      const fx = Math.random() < 0.5 ? -1.6 : 1.6;\n"
    "      items.push({ type: \"food\", z: z - rnd(4, 7), x: fx, food: FOODS[(st * 3 + i) % FOODS.length], got: 0 });\n"
    "      if (Order.food >= 3) items.push({ type: \"food\", z: z - rnd(8, 10), x: -fx, food: FOODS[(st * 3 + i + 1) % FOODS.length], got: 0 });\n"
    "    }\n\n"
    "    // 道の途中に巨人。")

# 拾う
rep("    } else if (it.type === \"chest\") {\n      if (!it.open && crowd.pz < it.z && crowd.z >= it.z) {",
    "    } else if (it.type === \"food\") {\n"
    "      if (!it.got && crowd.pz < it.z && crowd.z >= it.z) {\n"
    "        if (Math.abs(crowd.x - it.x) < 1.7) eatFood(it); else it.got = -1;   // 取り逃し\n"
    "      }\n"
    "    } else if (it.type === \"chest\") {\n      if (!it.open && crowd.pz < it.z && crowd.z >= it.z) {")

# 描く（奥・手前の2か所）
rep("    if (it.type === \"chest\") drawChest(it);\n    else if (it.type === \"gate\") drawGate(it);",
    "    if (it.type === \"chest\") drawChest(it);\n    else if (it.type === \"food\") drawFood(it);\n    else if (it.type === \"gate\") drawGate(it);", 2)

# クリア画面に図鑑
rep("  document.getElementById(\"clearTitle\").textContent = \"神殿を制圧した\";\n  document.getElementById(\"btnNext\").textContent = \"次のステージへ\";",
    "  document.getElementById(\"clearTitle\").textContent = \"神殿を制圧した\";\n  document.getElementById(\"btnNext\").textContent = \"次のステージへ\";\n"
    "  document.getElementById(\"clearLede\").textContent = foodsSummary();")

# --- オープニングのストーリー（紙芝居。背景8枚＋Geminiのナレーション。台本は story.md） ---
STORY_HTML = r"""
  <div class="ov story" id="ovStory" hidden>
    <div class="story-bg" id="storyBg"></div>
    <div class="story-bg" id="storyBg2"></div>
    <div class="story-text" id="storyText"></div>
    <button class="story-snd" id="storySnd" type="button" aria-label="ナレーションのオン・オフ">
      <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l5 4V5L8 9H4z"/><path class="w1" d="M16 9a4 4 0 0 1 0 6"/><path class="w2" d="M19 6a8 8 0 0 1 0 12"/><path class="x" d="M17 9l5 6M22 9l-5 6"/></svg>
    </button>
    <div class="story-ui">
      <button class="btn" id="storyStart">▶ ものがたりをはじめる</button>
      <button class="btn ghost" id="storyNext" hidden>つぎへ</button>
      <button class="howto-link" id="storySkip">とばす</button>
    </div>
  </div>
"""
STORY_CSS = r"""
  .ov.story{padding:0; background:#000; overflow:hidden; z-index:5}   /* .ov の半透明の背景を上書きして、下のゲーム画面を見せない */
  .story-bg{position:absolute; inset:0; background:#000 center/cover no-repeat; opacity:0; transition:opacity 1.2s ease}
  .story-bg.on{opacity:1}
  .story-text{position:absolute; left:0; right:0; bottom:18%; padding:0 16px; text-align:center; color:#fff; font-size:clamp(19px,5vw,36px); font-weight:700; line-height:1.75; word-break:keep-all; overflow-wrap:anywhere; text-shadow:0 2px 14px rgba(0,0,0,.95),0 0 3px #000; opacity:0; transition:opacity .6s}
  .story-text.on{opacity:1}
  .story-ui{position:absolute; left:0; right:0; bottom:6%; display:flex; gap:10px; justify-content:center; align-items:center; flex-wrap:wrap}
  .story-ui .howto-link{color:rgba(255,255,255,.75)}
  .story-snd{position:absolute; top:14px; right:14px; width:48px; height:48px; border-radius:50%; border:1.5px solid rgba(255,255,255,.7); background:rgba(0,0,0,.45); color:#fff; display:flex; align-items:center; justify-content:center; cursor:pointer; padding:0}
  .story-snd .x{display:none}
  .story-snd.off .w1, .story-snd.off .w2{display:none}
  .story-snd.off .x{display:block}
  .story-snd.off{color:rgba(255,255,255,.6)}
"""
STORY_JS = r"""
<script>
/* オープニング：背景を切り替えながらナレーションを流す。index.html で新しい隊長を取り込むたびに ev: が消えるので、子ども1人につき1回見る */
(() => {
  const HERO_NAME = (() => { try { return (localStorage.getItem("ev:hero.name") || "").trim().slice(0, 8); } catch (e) { return ""; } })();   // 本体の HERO_NAME は別スクリプトの中なので、ここでも読む
  const SCENES = [
    ["nagasaki_01_meganebashi", "いまから450年前。\n長崎は、海と山にはさまれた、\n小さな村でした。"],
    ["nagasaki_02_dejima", "船に乗って、遠い国から\nたくさんの人がやってきました。\n日本で外国とつながる港は、\n長崎だけ。\nカステラも、ちゃんぽんも、ガラスも、\nここから日本中に広まったのです。"],
    ["nagasaki_07_kunchi", "長崎の人たちは、\nよその国の文化をこわがらず、\n自分たちの祭りや食べものに混ぜて、\n新しいものを作ってきました。"],
    ["nagasaki_04_gunkanjima", "船を作る技、\n海の底から石炭をほる技。\n長崎の人の手が、\n日本を動かしてきました。"],
    ["nagasaki_03_inasayama", "そしていま。\nこの光のひとつひとつが、\n長崎で働く人たち、\n長崎で暮らす家族です。"],
    ["nagasaki_08_tram", "でも、長崎の人は、\n少しずつ減っています。\nこのまちの次の450年は、\nだれが作るのでしょう。"],
    ["nagasaki_05_glover", "きみが描いた隊長といっしょに、\n長崎のまちを進みましょう。\nカステラを拾い、仲間を集め、\nまだ見たことのない長崎へ。\n未来の長崎を作るのは、きみです。"],
  ];
  const ov = document.getElementById("ovStory"), bgs = [document.getElementById("storyBg"), document.getElementById("storyBg2")];
  const txt = document.getElementById("storyText"), bStart = document.getElementById("storyStart"), bNext = document.getElementById("storyNext"), bSkip = document.getElementById("storySkip");
  const K = "ev:story.seen", KM = "ev:story.mute";
  let i = -1, audio = null, timer = 0, cur = 0;
  const bSnd = document.getElementById("storySnd");
  let muted = (() => { try { return localStorage.getItem(KM) === "1"; } catch (e) { return false; } })();
  function paintSnd() { bSnd.classList.toggle("off", muted); }
  bSnd.addEventListener("click", () => { muted = !muted; try { localStorage.setItem(KM, muted ? "1" : "0"); } catch (e) {} paintSnd(); if (audio) audio.muted = muted; });
  paintSnd();
  function seen() { try { return localStorage.getItem(K) === "1"; } catch (e) { return false; } }
  function markSeen() { try { localStorage.setItem(K, "1"); } catch (e) {} }
  function show(n) {
    i = n;
    const [bg, t] = SCENES[n];
    cur ^= 1;
    bgs[cur].style.backgroundImage = "url(assets/backgrounds/" + bg + ".webp)";
    bgs[cur].classList.add("on"); bgs[cur ^ 1].classList.remove("on");
    txt.classList.remove("on"); setTimeout(() => { txt.innerHTML = t.split("\n").map((l) => "<span>" + l + "</span>").join("<br>"); txt.classList.add("on"); }, 300);
    if (audio) { audio.pause(); audio = null; }
    clearTimeout(timer);
    audio = new Audio("assets/story/" + String(n + 1).padStart(2, "0") + ".mp3");
    audio.muted = muted;   // 切っていても再生はして、ナレーションの長さで次へ進む
    audio.onended = () => { timer = setTimeout(next, 900); };
    audio.onerror = () => { timer = setTimeout(next, 5500); };
    audio.play().catch(() => { timer = setTimeout(next, 5500); });
  }
  function next() { if (i + 1 < SCENES.length) show(i + 1); else end(); }
  function end() {
    clearTimeout(timer); if (audio) { audio.pause(); audio = null; }
    markSeen(); ov.hidden = true;
    const title = document.getElementById("ovTitle"); if (title) title.hidden = false;
  }
  function open() {
    i = -1; ov.hidden = false; bStart.hidden = false; bNext.hidden = true; txt.textContent = ""; txt.classList.remove("on");
    bgs[0].style.backgroundImage = "url(assets/backgrounds/" + SCENES[0][0] + ".webp)"; bgs[0].classList.add("on"); bgs[1].classList.remove("on");
    const title = document.getElementById("ovTitle"); if (title) title.hidden = true;
  }
  bStart.addEventListener("click", () => { bStart.hidden = true; bNext.hidden = false; show(0); });
  bNext.addEventListener("click", next);
  bSkip.addEventListener("click", end);
  const again = document.getElementById("btnStory"); if (again) again.addEventListener("click", open);
  if (!seen() && !location.search.includes("nostory")) open();
})();
</script>
"""
rep('  <div class="ov" id="ovTitle">', STORY_HTML + '  <div class="ov" id="ovTitle">')
rep("  .ov{\n", STORY_CSS + "  .ov{\n")
rep("</script>\n\n</body></html>", "</script>\n" + STORY_JS + "\n</body></html>")
# タイトルから見直せるように
rep('<button class="howto-link" id="btnHowto">遊び方</button>', '<button class="howto-link" id="btnHowto">遊び方</button><button class="howto-link" id="btnStory">ものがたり</button><button class="howto-link" id="btnOrder">AIに注文</button>')

# --- 隊長の名前（index.html で入力。ゲームのところどころで呼ぶ） ---
rep("const Hero = (() => {",
    "const HERO_NAME = (() => { try { return (localStorage.getItem(\"ev:hero.name\") || \"\").trim().slice(0, 8); } catch (e) { return \"\"; } })();\n"
    "const heroCall = () => (HERO_NAME ? HERO_NAME + \"隊長\" : \"隊長\");\n"
    "const Hero = (() => {")
# 出撃時：面の告知の下に名前を呼ぶ
rep("  else showBanner(\"STAGE \" + st, st === 1 ? place + \" ─ 進め、進め！\" : place);",
    "  else showBanner(\"STAGE \" + st, st === 1 ? place + \" ─ 進め、進め！\" : place);\n"
    "  setTimeout(() => { if (state === \"run\") popText(heroCall() + \"、出撃！\", C.gold, crowd.z + 6, true); }, 900);")
# アイテムを拾ったときは名前を呼ばない（くどい。2026-10-19 本人）
# 隊の結成
rep("      popText(RANK_NAME[top] + \" 結成!\", C.gold, crowd.z + 4, true);",
    "      popText((HERO_NAME ? HERO_NAME + \"の\" : \"\") + RANK_NAME[top] + \" 結成!\", C.gold, crowd.z + 4, true);")
# 制圧・全滅・制覇の画面
rep("  document.getElementById(\"clearTitle\").textContent = \"神殿を制圧した\";\n  document.getElementById(\"btnNext\").textContent = \"次のステージへ\";",
    "  document.getElementById(\"clearTitle\").textContent = heroCall() + \"、神殿を制圧！\";\n  document.getElementById(\"btnNext\").textContent = \"次のステージへ\";")
rep("      <h2 class=\"lose\">軍勢は尽きた</h2>", "      <h2 class=\"lose\" id=\"overTitle\">軍勢は尽きた</h2>")
rep("  document.getElementById(\"oStage\").textContent = \"Stage \" + stage;",
    "  document.getElementById(\"overTitle\").textContent = heroCall() + \"、軍勢は尽きた\";\n  document.getElementById(\"oStage\").textContent = \"Stage \" + stage;")
rep("      <h1 style=\"font-size:clamp(28px,6vw,42px)\">神殿は落ちた</h1>", "      <h1 style=\"font-size:clamp(28px,6vw,42px)\" id=\"winTitle\">神殿は落ちた</h1>")
rep("    document.getElementById(\"wArmy\").textContent  = fmt(crowd.count);",
    "    document.getElementById(\"winTitle\").textContent = heroCall() + \"、神殿は落ちた\";\n    document.getElementById(\"wArmy\").textContent  = fmt(crowd.count);")
# タイトル画面：名前を見出しの上に
rep("      <h1>長崎クエスト</h1>", "      <h1>長崎クエスト</h1>\n      <p class=\"tag-line\" id=\"heroLine\" hidden></p>")
rep("const ovTitle = document.getElementById(\"ovTitle\");",
    "const ovTitle = document.getElementById(\"ovTitle\");\n"
    "if (HERO_NAME) { const hl = document.getElementById(\"heroLine\"); hl.textContent = HERO_NAME + \"隊長、準備はいいか。\"; hl.hidden = false; }")
# 紙芝居の最後の場面だけ、名前で呼びかける（音声は「きみ」のまま）
rep("[\"nagasaki_05_glover\", \"きみが描いた隊長といっしょに、",
    "[\"nagasaki_05_glover\", (HERO_NAME ? HERO_NAME + \"隊長\" : \"きみが描いた隊長\") + \"といっしょに、")

# --- トークタイム（2面クリアごとに、長崎の未来を考えるお題を出す。3分の時計つき） ---
TALK_HTML = r"""
  <div class="ov" id="ovTalk" hidden>
    <div class="tablet">
      <div class="eyebrow">トークタイム</div>
      <h2 id="talkTitle">長崎の未来を考えよう</h2>
      <p class="talk-theme" id="talkTheme"></p>
      <p class="lede" id="talkHint"></p>
      <div class="talk-timer"><span id="talkClock">3:00</span><button class="btn ghost" id="talkStart">3分はかる</button></div>
      <p class="lede">まわりの人と話してみよう。答えはひとつじゃない。</p>
      <div class="btn-row">
        <button class="btn" id="talkNext">話したら、つぎのステージへ</button>
      </div>
    </div>
  </div>
"""
TALK_CSS = r"""
  .talk-theme{font-size:clamp(20px,3.4vw,30px); font-weight:700; line-height:1.5; margin:8px 0 10px; color:#ffe9b8}
  .talk-timer{display:flex; align-items:center; justify-content:center; gap:14px; margin:6px 0 10px}
  .talk-timer span{font:700 34px/1 "Barlow Semi Condensed", sans-serif; letter-spacing:.04em; min-width:4ch; text-align:center}
"""
TALK_JS = r"""
/* ===== トークタイム（イベント用）=====
   2・4・6・8面をクリアして次へ進むとき、長崎の未来を考えるお題を出す。ボーナス面・エンドレスでは出さない */
const TALKS = [
  ["長崎にもっと人が来るには、何があったらいい？", "ヒント：きみが友だちを長崎に呼ぶなら、どこに連れていく？"],
  ["100年後も残したい、長崎のものは？", "ヒント：建物、食べもの、お祭り、景色。ひとつ選ぶなら？"],
  ["長崎の海で、未来にどんな仕事ができる？", "ヒント：船をつくる、風で電気をつくる、海の中を調べる。ほかには？"],
  ["坂や階段が多い長崎。みんなが楽に暮らすには？", "ヒント：おじいちゃん・おばあちゃんや、ベビーカーの人のことも考えてみよう"],
  ["外国から来た人に、長崎の何を見せたい？", "ヒント：長崎は昔から、外国の人をむかえてきたまち"],
  ["きみが大人になったとき、長崎でどんな仕事をしたい？", "ヒント：いまはまだ無い仕事でもいい"],
  ["新しい長崎名物をつくるなら、どんなもの？", "ヒント：カステラもちゃんぽんも、昔はだれかが考えた新しいものだった"],
];
const Talk = (() => {
  const ov = document.getElementById("ovTalk"), theme = document.getElementById("talkTheme"), hint = document.getElementById("talkHint");
  const clock = document.getElementById("talkClock"), bStart = document.getElementById("talkStart"), bNext = document.getElementById("talkNext");
  let after = null, timer = 0, left = 180;
  function paint() { clock.textContent = Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0"); }
  function stopTimer() { clearInterval(timer); timer = 0; }
  function show(st, cont) {
    const idx = Math.floor((st - 1) / 2) % TALKS.length;
    const t = TALKS[(idx + (store.get("mm.talkOffset", 0) | 0)) % TALKS.length];
    theme.textContent = t[0]; hint.textContent = t[1];
    left = 180; paint(); stopTimer(); bStart.disabled = false; bStart.textContent = "3分はかる";
    after = cont; ov.hidden = false;
  }
  bStart.addEventListener("click", () => {
    if (timer) return;
    bStart.textContent = "はかっています";
    timer = setInterval(() => { left = Math.max(0, left - 1); paint(); if (!left) { stopTimer(); bStart.textContent = "3分たった！"; Snd.great(); vib(60); } }, 1000);
  });
  bNext.addEventListener("click", () => { stopTimer(); ov.hidden = true; const f = after; after = null; if (f) f(); });
  /** 出すかどうか：通常面の2・4・6・8をクリアしたあと */
  const due = (st) => !inBonus && !!mapRun && st % 2 === 0 && st < FINAL_STAGE;
  return { show, due };
})();

"""
rep('  <div class="ov" id="ovTitle">', TALK_HTML + '  <div class="ov" id="ovTitle">')
rep("  .ov{\n", TALK_CSS + "  .ov{\n")
rep('document.getElementById("btnNext").addEventListener("click", () => {\n  if (inBonus || !mapRun) { showMap(); return; }',
    TALK_JS +
    'document.getElementById("btnNext").addEventListener("click", () => {\n'
    '  if (Talk.due(stage)) { const st = stage; ovClear.hidden = true; Talk.show(st, () => startNode(st + 1)); return; }\n'
    '  if (inBonus || !mapRun) { showMap(); return; }')

# --- AIに注文：設定をゲームの数か所に効かせる ---
rep("  const n = Math.max(5, Math.round(base * ease(st)));",
    "  const n = Math.max(5, Math.round(base * ease(st) * Order.enemy));")   # ステージの組み立て（二分探索）も敵の数を見込むので、増えても抜けられる
rep("    if (i === mid || (st >= 6 && i === gates - 2)) {",
    "    if (Order.giant && (i === mid || (st >= 6 && i === gates - 2))) {")
rep("  crowd.speed = 8 + Math.min(st - 1, 9) * 0.6;     // 8 → 13.4（旧版の約2/3）",
    "  crowd.speed = 8 + Math.min(st - 1, 9) * 0.6;     // 8 → 13.4（旧版の約2/3）\n  crowd.speed *= Order.speed;")
rep("  Snd.song(themeIndex(st), st % 2 === 0);",
    "  if (Order.bgm) Snd.song(Order.bgm); else Snd.song(themeIndex(st), st % 2 === 0);")
rep("  let army = e.army, power = e.power, boost = null;",
    "  let army = Order.army > 0 ? Order.army : e.army, power = e.power, boost = null;")

# --- 3人組（ブース用）：1人ずつ1面を遊び、そのあと1人ずつAIに注文して、注文が積み重なったゲームで遊ぶ ---
TEAM_HTML = r"""
  <div class="ov" id="ovTurn" hidden>
    <div class="tablet">
      <div class="eyebrow" id="turnEyebrow">つぎの番</div>
      <div class="turn-pic"><img id="turnPic" alt=""></div>
      <h2 id="turnName">隊長の番！</h2>
      <p class="lede" id="turnLede">ゲートをえらんで、仲間をふやそう。</p>
      <div class="btn-row"><button class="btn" id="turnGo">▶ 出撃</button></div>
    </div>
  </div>

  <div class="ov" id="ovOrder" hidden>
    <div class="tablet order">
      <div class="eyebrow" id="ordWho">AIに注文</div>
      <h2>ゲームを、どう変えたい？</h2>
      <p class="lede">話すか、書くか、下からえらんでね。</p>
      <div class="ord-row">
        <input id="ordText" type="text" maxlength="60" placeholder="たとえば：敵を3倍にして" autocomplete="off">
        <button class="btn ghost" id="ordMic" type="button">話す</button>
      </div>
      <div class="ord-chips" id="ordChips"></div>
      <div class="btn-row"><button class="btn" id="ordSend" type="button">AIにたのむ</button></div>
      <div class="ord-result" id="ordResult" hidden>
        <p class="ord-say" id="ordSay"></p>
        <div class="ord-cap">AIが書きかえた、ゲームの設定</div>
        <pre class="ord-code" id="ordCode"></pre>
      </div>
      <div class="btn-row"><button class="btn" id="ordGo" type="button">この注文で出撃</button></div>
      <p class="ord-mode" id="ordMode"></p>
      <details class="ord-staff"><summary>係の人の設定</summary>
        <p>AIにつなぐときは、Claude の APIキーをこの端末にだけ保存します（空にすると、おてほんモード）。</p>
        <div class="ord-row"><input id="ordKey" type="password" placeholder="sk-ant-..." autocomplete="off"><button class="btn ghost" id="ordKeySave" type="button">保存</button></div>
        <button class="howto-link" id="ordReset" type="button">注文をぜんぶ元にもどす</button>
      </details>
    </div>
  </div>

  <div class="ov" id="ovDone" hidden>
    <div class="tablet">
      <div class="eyebrow">ゲームづくり</div>
      <h2 class="win" id="doneTitle">みんなでつくったゲーム、完成！</h2>
      <p class="lede">プログラムを1行も書かずに、<br>ことばだけでゲームが変わったね。<br>これが、AIを使ったゲームづくり。</p>
      <ul class="done-list" id="doneList"></ul>
      <div class="btn-row">
        <button class="btn" id="doneNext">つぎのチームへ</button>
        <button class="btn ghost" id="doneMore">このまま遊ぶ</button>
      </div>
    </div>
  </div>
"""
TEAM_CSS = r"""
  .turn-pic{height:150px; display:flex; align-items:flex-end; justify-content:center; margin:6px 0 4px}
  .turn-pic img{max-height:150px; max-width:70%; box-sizing:border-box; padding:8px; border-radius:12px; background:#f6f1e6}   /* 黒い線の落書きが暗い板に沈まないように */
  .tablet.order{width:min(560px, 100%)}
  .ord-row{display:flex; gap:8px; margin:8px 0}
  .ord-row input{flex:1; min-width:0; font-size:18px; padding:10px 12px; border-radius:10px; border:1px solid rgba(224,168,60,.55); background:#1a1411; color:#fff}
  .ord-row .btn{flex:0 0 auto; padding-left:16px; padding-right:16px}
  .ord-chips{display:flex; flex-wrap:wrap; gap:6px; justify-content:center; margin:4px 0 10px}
  .ord-chips button{font:inherit; font-size:14px; padding:6px 10px; border-radius:999px; border:1px solid rgba(255,233,184,.35); background:rgba(255,255,255,.06); color:#ffe9b8; cursor:pointer}
  .ord-mic-on{background:#c0392b !important; color:#fff !important}
  .ord-result{margin:10px 0 6px; text-align:left}
  .ord-say{font-size:18px; font-weight:700; color:#ffe9b8; margin:0 0 8px; text-align:center}
  .ord-cap{font-size:12px; color:rgba(255,255,255,.6); margin:0 0 4px}
  .ord-code{margin:0; padding:10px 12px; border-radius:8px; background:#0e1512; color:#9fe0b0; font:14px/1.6 ui-monospace, Consolas, monospace; white-space:pre-wrap; word-break:break-all}
  .ord-mode{font-size:12px; color:rgba(255,255,255,.55); margin:8px 0 0}
  .ord-staff{font-size:13px; color:rgba(255,255,255,.7); text-align:left; margin-top:6px}
  .ord-staff summary{cursor:pointer}
  .done-list{text-align:left; margin:6px 0 12px; padding-left:1.2em; line-height:1.7}
  .done-list small{color:rgba(255,255,255,.6)}
"""
TEAM_JS = r"""
/* ===== 3人組とAIに注文（イベント用）===== */
const AI_MODEL = "claude-haiku-5-5";
const ORDER_LABEL = { enemy: "敵の数（ばい）", speed: "進む速さ（ばい）", army: "最初の仲間の数（0=ふつう）", theme: "景色",
  bgm: "音楽", hero: "隊長の大きさ（ばい）", food: "長崎のアイテムの量（0〜3）", giant: "巨人が出る" };
const ORDER_THEMES = { meganebashi: "眼鏡橋の朝", dejima: "夕焼けの出島", inasayama: "稲佐山の夜景", gunkanjima: "軍艦島の夕日",
  glover: "天空のグラバー園", lantern: "ランタンの夜", kunchi: "くんちの秋", tram: "坂の街と路面電車" };
const ORDER_BGMS = { valley: "明るい行進曲", desert: "ふしぎな曲", snow: "しずかな曲", volcano: "はげしい曲", sky: "空の曲", bonus: "お宝の曲" };
const ORDER_CHIPS = ["敵を2倍にして", "夜にして", "隊長を大きくして", "カステラをいっぱいにして", "はげしい音楽にして", "巨人をなしにして", "ゆっくりにして", "仲間を500人にして"];

/** 範囲の外の値・知らない値を捨てる（AIの答えも、おてほんの答えも、ここを通す） */
function cleanOrder(ch) {
  const out = {}, num = (v, lo, hi) => (typeof v === "number" && isFinite(v) ? Math.max(lo, Math.min(hi, Math.round(v * 100) / 100)) : null);
  if (!ch || typeof ch !== "object") return out;
  if ("enemy" in ch && num(ch.enemy, 0.2, 5) != null) out.enemy = num(ch.enemy, 0.2, 5);
  if ("speed" in ch && num(ch.speed, 0.5, 2) != null) out.speed = num(ch.speed, 0.5, 2);
  if ("army" in ch && num(ch.army, 0, 2000) != null) out.army = Math.round(num(ch.army, 0, 2000));
  if ("hero" in ch && num(ch.hero, 0.6, 2.5) != null) out.hero = num(ch.hero, 0.6, 2.5);
  if ("food" in ch && num(ch.food, 0, 3) != null) out.food = Math.round(num(ch.food, 0, 3));
  if ("giant" in ch && typeof ch.giant === "boolean") out.giant = ch.giant;
  if ("theme" in ch && (ch.theme === "" || ORDER_THEMES[ch.theme])) out.theme = ch.theme;
  if ("bgm" in ch && (ch.bgm === "" || ORDER_BGMS[ch.bgm])) out.bgm = ch.bgm;
  return out;
}

/** おてほんモード：ことばの手がかりで設定を変える（回線が無いとき・APIキーが無いとき） */
function orderOffline(raw, cur) {
  const t = String(raw || "").replace(/[０-９．]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xFEE0));
  const ch = {}, say = [];
  const KN = { "二": 2, "三": 3, "四": 4, "五": 5, "十": 10, "百": 100 };
  const m1 = t.match(/(\d+(?:\.\d+)?)\s*(倍|ばい)/), m2 = t.match(/([二三四五十百])\s*(倍|ばい)/);
  const mul = m1 ? +m1[1] : m2 ? KN[m2[1]] : 0;
  const few = /少な|すくな|減ら|へら|よわ|弱/.test(t);
  const none = /なし|無し|いらない|消して|けして|出さない|ださない|やめ/.test(t);
  if (/敵|てき|モンスター|わるもの|悪者/.test(t)) {
    ch.enemy = few || none ? cur.enemy / 2 : cur.enemy * (mul || 2);
    say.push(ch.enemy > cur.enemy ? "敵を" + Math.round(ch.enemy / cur.enemy) + "倍にした" : "敵をへらした");
  }
  if (/巨人|きょじん|ボス/.test(t)) { ch.giant = !none; say.push(none ? "巨人をなしにした" : "巨人を出すようにした"); }
  if (/ゆっくり|遅|おそく|のろ/.test(t)) { ch.speed = cur.speed * 0.7; say.push("ゆっくりにした"); }
  else if (/速|はやく|スピード|ダッシュ/.test(t)) { ch.speed = cur.speed * 1.5; say.push("速くした"); }
  const hm = /隊長|たいちょう|ぼく|わたし|自分|じぶん|キャラ/.test(t);
  if (hm && /大き|おおき|でか|巨大|きょだい/.test(t)) { ch.hero = cur.hero * 1.5; say.push("隊長を大きくした"); }
  else if (hm && /小さ|ちいさ/.test(t)) { ch.hero = cur.hero * 0.7; say.push("隊長を小さくした"); }
  if (/仲間|なかま|兵|味方|みかた|軍/.test(t)) {
    const m = t.match(/(\d+)\s*(人|にん|体|匹|ひき)?/);
    ch.army = m ? +m[1] : few ? 10 : (mul ? 50 * mul : 300);
    say.push("最初の仲間を" + Math.min(2000, ch.army) + "人にした");
  }
  if (/カステラ|ちゃんぽん|皿うどん|角煮|トルコライス|ミルクセーキ|食べ|たべ|アイテム|お菓子|おかし|ごはん/.test(t)) {
    ch.food = none ? 0 : few ? 1 : 3; say.push(ch.food ? "長崎のアイテムをふやした" : "アイテムをなしにした");
  }
  const TH = [[/夜|よる|夜景|やけい|稲佐|いなさ/, "inasayama"], [/夕|ゆうやけ|出島|でじま/, "dejima"], [/ランタン|祭|まつり|赤/, "lantern"],
    [/くんち|秋|あき/, "kunchi"], [/電車|でんしゃ|坂|さか/, "tram"], [/軍艦|ぐんかん|島|しま/, "gunkanjima"],
    [/眼鏡|めがね|橋|はし|朝|あさ/, "meganebashi"], [/グラバー|空|そら|天空/, "glover"]];
  if (!/音楽|おんがく|曲|きょく|BGM|歌|うた/.test(t)) for (const [re, k] of TH) if (re.test(t)) { ch.theme = k; say.push(ORDER_THEMES[k] + "にした"); break; }
  if (/音楽|おんがく|曲|きょく|BGM|歌|うた|音/.test(t)) {
    const b = /はげし|激し|ロック|かっこ|強/.test(t) ? "volcano" : /しずか|静か|やさし|ねむ/.test(t) ? "snow" : /ふしぎ|不思議|こわ/.test(t) ? "desert"
      : /お宝|たから|楽し|たのし|ノリ/.test(t) ? "bonus" : /空|そら/.test(t) ? "sky" : "valley";
    ch.bgm = b; say.push("音楽を「" + ORDER_BGMS[b] + "」にした");
  }
  const c = cleanOrder(ch);
  if (!Object.keys(c).length) return null;
  return { changes: c, say: say.join("、") + "よ！" };
}

/** AI（Claude）に、注文を設定の書きかえに直してもらう。つながらないときは null（おてほんモードに切り替える） */
async function orderAI(text, cur) {
  let key = ""; try { key = localStorage.getItem("evcfg:apikey") || ""; } catch (e) {}
  if (!key || !navigator.onLine) return null;
  const sys = "あなたは子ども向けゲーム「長崎クエスト」の設定係です。小学生・中学生の注文を読み、ゲームの設定をどう変えるかをJSONだけで答えます。\n" +
    "設定（かっこ内は範囲）：enemy=敵の数の倍率(0.2〜5)、speed=進む速さの倍率(0.5〜2)、army=最初の仲間の数(0はふつう、〜2000)、" +
    "hero=隊長の絵の大きさの倍率(0.6〜2.5)、food=道に落ちている長崎の食べもの(カステラ等)の量(0なし,1ふつう,2多い,3すごく多い)、giant=巨人を出すか(true/false)、" +
    "theme=景色(" + Object.entries(ORDER_THEMES).map(([k, v]) => k + "=" + v).join(", ") + "、\"\"は面ごとの景色)、" +
    "bgm=音楽(" + Object.entries(ORDER_BGMS).map(([k, v]) => k + "=" + v).join(", ") + "、\"\"は面ごとの曲)。\n" +
    "倍・もっと・少し などは、いまの設定からの変化として数を決めてください。設定で表せない注文（3Dにして等）は changes を空にして、できないことをやさしく伝えます。\n" +
    "答えの形：{\"changes\":{変える設定だけ},\"say\":\"子どもへのひとこと（ひらがな多め・40字以内・敬語なし）\"}";
  const ctrl = new AbortController(), tm = setTimeout(() => ctrl.abort(), 9000);
  try {
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST", signal: ctrl.signal,
      headers: { "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" },
      body: JSON.stringify({ model: AI_MODEL, max_tokens: 300, system: sys,
        messages: [{ role: "user", content: "いまの設定：" + JSON.stringify(cur) + "\n注文：" + text }] }),
    });
    if (!r.ok) return null;
    const j = await r.json();
    const s = (j.content || []).map((c) => c.text || "").join("");
    const m = s.match(/\{[\s\S]*\}/); if (!m) return null;
    const o = JSON.parse(m[0]);
    return { changes: cleanOrder(o.changes), say: String(o.say || "").slice(0, 60), ai: true };
  } catch (e) { return null; } finally { clearTimeout(tm); }
}

const fmtOrderVal = (k, v) => k === "theme" ? (v ? '"' + ORDER_THEMES[v] + '"' : '"面ごと"') : k === "bgm" ? (v ? '"' + ORDER_BGMS[v] + '"' : '"面ごと"') : String(v);

const OrderUI = (() => {
  const ov = document.getElementById("ovOrder"), who = document.getElementById("ordWho"), input = document.getElementById("ordText");
  const bSend = document.getElementById("ordSend"), bGo = document.getElementById("ordGo"), bMic = document.getElementById("ordMic");
  const res = document.getElementById("ordResult"), say = document.getElementById("ordSay"), code = document.getElementById("ordCode");
  const mode = document.getElementById("ordMode"), keyIn = document.getElementById("ordKey");
  let after = null, name = "", busy = false;
  const hasKey = () => { try { return !!localStorage.getItem("evcfg:apikey"); } catch (e) { return false; } };
  function paintMode(extra) { mode.textContent = (hasKey() ? "AI：Claude（" + AI_MODEL + "）" : "AI：おてほんモード（ことばの手がかりで書きかえ）") + (extra ? " ─ " + extra : ""); }
  const chips = document.getElementById("ordChips");
  ORDER_CHIPS.forEach((c) => { const b = document.createElement("button"); b.type = "button"; b.textContent = c; b.onclick = () => { input.value = c; send(); }; chips.appendChild(b); });
  function open(opt) {
    name = opt.name || ""; after = opt.after || null;
    who.textContent = name ? name + "隊長の注文" : "AIに注文";
    bGo.textContent = opt.go || "この注文で出撃";
    input.value = ""; res.hidden = true; paintMode();
    ["ovTitle", "ovClear", "ovOver", "ovMap", "ovTurn"].forEach((id) => { const el = document.getElementById(id); if (el) el.hidden = true; });
    ov.hidden = false;
    setTimeout(() => input.focus(), 50);
  }
  async function send() {
    const text = input.value.trim();
    if (!text || busy) return;
    busy = true; bSend.disabled = true; bSend.textContent = "AIが考えています…";
    const cur = Order.all();
    let r = await orderAI(text, cur), note = "";
    if (!r) { if (hasKey()) note = "AIにつながらなかったので、おてほんモードで書きかえた"; r = orderOffline(text, cur); }
    busy = false; bSend.disabled = false; bSend.textContent = "AIにたのむ";
    res.hidden = false;
    if (!r || !Object.keys(r.changes).length) {
      say.textContent = (r && r.say) || "ごめんね、その注文はまだできないよ。ほかの注文をしてみてね";
      code.textContent = "// 書きかえた設定はありません";
      paintMode(note); return;
    }
    const next = Object.assign(cur, r.changes);
    Order.set(next);
    say.textContent = r.say || "書きかえたよ！";
    code.textContent = Object.keys(r.changes).map((k) => k + " = " + fmtOrderVal(k, r.changes[k]) + ";   // " + ORDER_LABEL[k]).join("\n");
    try {
      const log = JSON.parse(localStorage.getItem("ev:order.log") || "[]");
      log.push({ name, text, say: say.textContent });
      localStorage.setItem("ev:order.log", JSON.stringify(log.slice(-12)));
    } catch (e) {}
    paintMode(note);
  }
  bSend.addEventListener("click", send);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") send(); });
  bGo.addEventListener("click", () => { ov.hidden = true; const f = after; after = null; if (f) f(); else ovTitle.hidden = false; });
  // 声で注文（Chrome の音声認識。使えない端末ではボタンを出さない）
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) bMic.hidden = true;
  else bMic.addEventListener("click", () => {
    const rec = new SR(); rec.lang = "ja-JP"; rec.interimResults = true; rec.maxAlternatives = 1;
    bMic.classList.add("ord-mic-on"); bMic.textContent = "きいてるよ";
    rec.onresult = (e) => { input.value = Array.from(e.results).map((x) => x[0].transcript).join(""); };
    rec.onend = () => { bMic.classList.remove("ord-mic-on"); bMic.textContent = "話す"; if (input.value.trim()) send(); };
    rec.onerror = () => { bMic.classList.remove("ord-mic-on"); bMic.textContent = "話す"; };
    try { rec.start(); } catch (e) {}
  });
  document.getElementById("ordKeySave").addEventListener("click", () => {
    try { const v = keyIn.value.trim(); if (v) localStorage.setItem("evcfg:apikey", v); else localStorage.removeItem("evcfg:apikey"); } catch (e) {}
    keyIn.value = ""; paintMode(hasKey() ? "キーを保存した" : "おてほんモードにした");
  });
  document.getElementById("ordReset").addEventListener("click", () => {
    Order.set(Object.assign({}, ORDER_DEFAULT)); try { localStorage.removeItem("ev:order.log"); } catch (e) {}
    res.hidden = false; say.textContent = "注文を、ぜんぶ元にもどした"; code.textContent = "";
  });
  return { open };
})();

const Team = (() => {
  const rd = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : v; } catch (e) { return d; } };
  let team = []; try { team = JSON.parse(rd("ev:team", "[]")) || []; } catch (e) {}
  const n = team.length, on = n >= 2;
  let turn = Math.min(n - 1, Math.max(0, parseInt(rd("ev:turn", "0"), 10) || 0)), phase = rd("ev:phase", "play");
  const nm = (i) => (team[i] && team[i].name ? team[i].name : (i + 1) + "人目の");
  /** 次へ進むボタンの文字（null なら3人組の流れは終わり・ふつうに遊ぶ） */
  function label() {
    if (!on || phase === "done") return null;
    if (phase === "play") return turn + 1 < n ? "つぎは " + nm(turn + 1) + "隊長の番" : "みんなでAIに注文しよう";
    return turn + 1 < n ? "つぎは " + nm(turn + 1) + "隊長の注文" : "ゲーム完成！";
  }
  const KEEP = ["ev:team", "ev:turn", "ev:phase", "ev:hero", "ev:hero.name", "ev:story.seen", "ev:story.mute", "ev:order", "ev:order.log", "ev:auto"];
  function advance() {
    if (phase === "play") { if (turn + 1 < n) turn++; else { phase = "order"; turn = 0; } }
    else if (turn + 1 < n) turn++;
    else { phase = "done"; try { localStorage.setItem("ev:phase", "done"); } catch (e) {} showDone(); return; }
    try {
      // 前の子の続き・記録は消す（3人とも1面から）。チーム・注文・紙芝居を見たかは残す
      const ks = []; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.indexOf("ev:") === 0 && KEEP.indexOf(k) < 0) ks.push(k); }
      ks.forEach((k) => localStorage.removeItem(k));
      localStorage.setItem("ev:turn", String(turn)); localStorage.setItem("ev:phase", phase);
      localStorage.setItem("ev:hero", team[turn].url); localStorage.setItem("ev:hero.name", team[turn].name || "");
      localStorage.setItem("ev:auto", "1");
    } catch (e) {}
    location.reload();
  }
  /** 結果画面のボタンを3人組用に。押したら true（ふつうの動きを止める） */
  function take() { if (!label()) return false; advance(); return true; }
  function decorate(kind) {
    const l = label();
    const bOrder = document.getElementById("btnOrderClear");
    if (kind === "clear") {
      if (l) { document.getElementById("btnNext").textContent = l; document.getElementById("btnMapClear").hidden = true; }
      bOrder.hidden = !!l;
    } else {
      document.getElementById("btnRetryStage").textContent = l || "もう一度";
      document.getElementById("btnRetry").hidden = !!l;
    }
  }
  function showDone() {
    const list = document.getElementById("doneList"); list.innerHTML = "";
    let log = []; try { log = JSON.parse(localStorage.getItem("ev:order.log") || "[]"); } catch (e) {}
    log.forEach((x) => { const li = document.createElement("li"); li.textContent = (x.name ? x.name + "隊長：" : "") + "「" + x.text + "」"; list.appendChild(li); });
    if (!log.length) { const li = document.createElement("li"); li.textContent = "注文はなかったよ。つぎはAIにたのんでみてね"; list.appendChild(li); }
    ["ovClear", "ovOver", "ovWin"].forEach((id) => { document.getElementById(id).hidden = true; });
    document.getElementById("ovDone").hidden = false;
  }
  /** 読み込み直したあと：今の番の子の出撃カード、または注文の画面を出す（音を鳴らすため、出撃はボタンを押してから） */
  function autostart() {
    if (!on || rd("ev:auto", "") !== "1") return;
    try { localStorage.removeItem("ev:auto"); } catch (e) {}
    ovTitle.hidden = true;
    if (phase === "order") { OrderUI.open({ name: team[turn].name, after: () => startNode(1) }); return; }
    document.getElementById("turnEyebrow").textContent = (turn + 1) + "人目 / " + n + "人";
    document.getElementById("turnPic").src = team[turn].url;
    document.getElementById("turnName").textContent = nm(turn) + "隊長の番！";
    document.getElementById("ovTurn").hidden = false;
  }
  document.getElementById("turnGo").addEventListener("click", () => { document.getElementById("ovTurn").hidden = true; startNode(1); });
  document.getElementById("doneNext").addEventListener("click", () => { location.href = "index.html"; });
  document.getElementById("doneMore").addEventListener("click", () => { document.getElementById("ovDone").hidden = true; showMap(); });
  document.getElementById("btnOrder").addEventListener("click", () => OrderUI.open({ name: HERO_NAME, after: showMap, go: "この注文でマップへ" }));
  document.getElementById("btnOrderClear").addEventListener("click", () => {
    const node = mapRun ? mapRun.node : 1;
    OrderUI.open({ name: HERO_NAME, after: () => startNode(node), go: "この注文でもう一度" });
  });
  return { on, take, decorate, autostart };
})();
/* 動作確認用（?evdebug のときだけ、外から面のクリア・全滅を起こせる） */
if (location.search.includes("evdebug")) window.__ev = { startNode, stageClear, gameOver, Order, setCount, st: () => ({ state, stage, speed: crowd.speed, count: crowd.count }) };

"""
rep('  <div class="ov" id="ovTitle">', TEAM_HTML + '  <div class="ov" id="ovTitle">')
rep("  .ov{\n", TEAM_CSS + "  .ov{\n")
rep('<button class="btn ghost" id="btnMapClear">マップへ</button>',
    '<button class="btn ghost" id="btnMapClear">マップへ</button>\n        <button class="btn ghost" id="btnOrderClear">AIに注文</button>')
rep("function boot() {\n  resize();\n  best = loadBest();\n  setupDemo();\n  refreshTitle();",
    TEAM_JS + "function boot() {\n  resize();\n  best = loadBest();\n  setupDemo();\n  refreshTitle();\n  Team.autostart();")
rep('document.getElementById("btnNext").addEventListener("click", () => {\n  if (Talk.due(stage))',
    'document.getElementById("btnNext").addEventListener("click", () => {\n  if (Team.take()) return;   // 3人組：つぎの子の番・注文へ\n  if (Talk.due(stage))')
rep('document.getElementById("btnRetryStage").addEventListener("click", () => { if (mapRun) startNode(mapRun.node); else showMap(); });',
    'document.getElementById("btnRetryStage").addEventListener("click", () => { if (Team.take()) return; if (mapRun) startNode(mapRun.node); else showMap(); });')
rep("  document.getElementById(\"btnMapClear\").hidden = false;\n  ovClear.hidden = false;\n  Result.prepareClear();",
    "  document.getElementById(\"btnMapClear\").hidden = false;\n  ovClear.hidden = false;\n  Result.prepareClear();\n  Team.decorate(\"clear\");")
rep("  ovOver.hidden = false;\n  Result.show(ovOver, { stage });",
    "  ovOver.hidden = false;\n  Result.show(ovOver, { stage });\n  Team.decorate(\"over\");")

# --- 長崎クイズ（問題と画面は quiz.py） ---
sys.path.insert(0, HERE)
import quiz
html = quiz.apply(html, False)

with io.open(DST, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print("書き出し:", DST, len(html), "bytes")


# ============================================================
# スタンドアロン版（別リポジトリで GitHub Pages に置く用）
#   python event/build.py --out ../41_nagasaki_quest_event
# 素材を assets/ 直下にまとめて、../ を使わない形にする。webp と mp3 だけ持っていく
# ============================================================
if "--out" in sys.argv:
    import shutil, glob
    out = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])
    os.makedirs(out, exist_ok=True)
    sa = html
    sa = sa.replace('"../assets/', '"assets/').replace("url(../assets/", "url(assets/").replace("'../assets/", "'assets/")
    sa = sa.replace("'assets/ancient-valley.png'", "'assets/ancient-valley.webp'")   # 背景が読めないときの予備絵。webp だけ持っていく
    # 感想ページは ad-games 側にしかないので、リンクを外す
    sa = sa.replace('<a class="howto-link" href="../feedback.html?game=event">感想を送る</a>', '')
    sa = sa.replace('<a class="btn ghost" href="../feedback.html?game=event">💬 感想・改善案を送る</a>', '')
    assert "../" not in sa, "../ が残っている"
    with io.open(os.path.join(out, "million_march.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sa)
    idx = io.open(os.path.join(HERE, "index.html"), encoding="utf-8").read().replace('url("../assets/', 'url("assets/')
    with io.open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(idx)
    shutil.copy(os.path.join(HERE, "sample_doodle.png"), out)
    root = os.path.join(HERE, "..", "assets")
    def put(src_glob, sub):
        d = os.path.join(out, "assets", sub); os.makedirs(d, exist_ok=True)
        n = 0
        for f in glob.glob(src_glob):
            shutil.copy(f, d); n += 1
        print("  assets/%s: %d" % (sub, n))
    put(os.path.join(root, "prepared", "*.png"), "prepared")          # SpriteKit は png を読む
    put(os.path.join(root, "v2", "*.webp"), "v2")
    put(os.path.join(root, "v2g", "*.webp"), "v2g")
    put(os.path.join(root, "evolve", "*.webp"), "evolve")
    put(os.path.join(root, "level-units", "*.webp"), "level-units")
    put(os.path.join(root, "bgm", "*.mp3"), "bgm")
    put(os.path.join(root, "icons", "million-1*.png"), "icons")
    put(os.path.join(root, "ancient-valley.webp"), "")
    put(os.path.join(root, "backgrounds", "map_unknown.webp"), "backgrounds")
    put(os.path.join(HERE, "assets", "backgrounds", "*.webp"), "backgrounds")
    put(os.path.join(HERE, "assets", "items", "*.webp"), "items")
    put(os.path.join(HERE, "assets", "story", "*.mp3"), "story")
    with io.open(os.path.join(out, ".nojekyll"), "w") as f: f.write("")
    print("スタンドアロン版:", out)
