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

# --- ランキング・プレイ回数は送らない（本体の集計に混ざるため） ---
rep_re(r'const RANKING_API = "[^"]+";', 'const RANKING_API = "";', 1)

# --- 名前（事業名が決まるまで仮） ---
rep("<title>Million March</title>", "<title>ぼくの隊長（試作）</title>")
rep("<h1>Million March</h1>", "<h1>ぼくの隊長</h1>")
rep('<meta name="apple-mobile-web-app-title" content="Million March">', '<meta name="apple-mobile-web-app-title" content="ぼくの隊長">')

# --- 落書きの隊長 ---
HERO = r'''
/* ===== 落書きの隊長（イベント用）=====
   event/index.html で取り込んだ落書き（白を抜いた PNG の dataURL）を localStorage から読み、
   先頭の兵と「隊長」の段の兵を、その絵で描く。2コマ目は少し傾けて歩いているように見せる */
const Hero = (() => {
  let frames = null, aspect = 1;
  const url = (() => { try { return localStorage.getItem("ev:hero") || ""; } catch (e) { return ""; } })();
  if (url) {
    const img = new Image();
    img.onload = () => {
      const w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) return;
      aspect = w / h;
      frames = [1, 2].map((f) => {
        const c = document.createElement("canvas");
        c.width = Math.round(w * 1.2); c.height = Math.round(h * 1.1);
        const g = c.getContext("2d");
        g.translate(c.width / 2, c.height);
        if (f === 2) { g.rotate(0.07); g.scale(1.04, 0.96); }
        // 白いふちどり：白く塗った同じ形を8方向にずらして敷き、その上に絵を置く（暗い地面でも黒い線が見える）
        const sil = document.createElement("canvas"); sil.width = w; sil.height = h;
        const sg = sil.getContext("2d");
        sg.drawImage(img, 0, 0); sg.globalCompositeOperation = "source-in"; sg.fillStyle = "#fff"; sg.fillRect(0, 0, w, h);
        const o = Math.max(2, Math.round(Math.max(w, h) * 0.018));
        for (let a = 0; a < 8; a++) g.drawImage(sil, -w / 2 + Math.cos(a * Math.PI / 4) * o, -h + Math.sin(a * Math.PI / 4) * o, w, h);
        g.drawImage(img, -w / 2, -h, w, h);
        return c;
      });
    };
    img.src = url;
  }
  const ok = () => !!frames;
  /** 足元合わせ：下端中央を (x, y) に置き、高さ h で描く */
  function foot(ctx, x, y, h, frame) {
    if (!frames) return false;
    const c = frames[frame === 2 ? 1 : 0], w = (h * c.width) / c.height;
    ctx.drawImage(c, x - w / 2, y - h, w, h);
    return true;
  }
  return { ok, foot, has: !!url };
})();

'''
rep("/** 追加素材（XSprites）→ 既存素材（SpriteKit）の順で描く */", HERO + "/** 追加素材（XSprites）→ 既存素材（SpriteKit）の順で描く */")

# 先頭の兵に印をつける（placeCrowd は units[0] を最前列に置く）
rep("    flag: i % 53 === 11,  // 大軍になったら旗を掲げる兵\n",
    "    flag: i % 53 === 11,  // 大軍になったら旗を掲げる兵\n    lead: i === 0,        // 先頭の兵（落書きの隊長を描く）\n")

# 描くとき：味方の先頭と「隊長」の段は落書きで。武器は重ねない
rep("  const sid = SP.first(ids);\n  if (sid && SP.foot(ctx, sid, p.x, feet, h * 1.08)) {",
    "  if (ally && (u.lead || r === 1) && Hero.ok()) {\n"
    "    Hero.foot(ctx, p.x, feet, h * 1.08 * (u.lead ? 2.4 : 1.25), frame);\n"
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
    "const themeFor = (st) => (st > 10 ? EXTRA_THEMES[(st - 11) % EXTRA_THEMES.length] : STAGE_THEMES[themeIndex(st)]);")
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
    with io.open(os.path.join(out, ".nojekyll"), "w") as f: f.write("")
    print("スタンドアロン版:", out)
