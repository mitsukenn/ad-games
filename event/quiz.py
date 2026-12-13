HTML = r'''  <div class="ov" id="ovQuiz" hidden>
    <div class="tablet">
      <div class="eyebrow">長崎クイズ</div>
      <h2 id="qzTitle">正解すると、仲間が1.5倍！</h2>
      <p class="talk-theme" id="qzText"></p>
      <div class="qz-choices" id="qzChoices"></div>
      <p class="lede" id="qzNote" hidden></p>
      <div class="btn-row"><button class="btn" id="qzNext" hidden>つぎのステージへ</button></div>
      <button class="howto-link" id="qzSkip">クイズをとばす</button>
    </div>
  </div>

'''
CSS = r'''  .qz-choices{display:grid; gap:10px; margin:6px auto 12px; max-width:460px}
  .qz-choices button{font:inherit; font-size:clamp(18px,2.6vw,24px); font-weight:700; padding:13px 14px; border-radius:10px; border:2px solid rgba(255,233,184,.45); background:rgba(255,255,255,.07); color:#ffe9b8; cursor:pointer}
  .qz-choices button:focus-visible{outline:3px solid var(--gold); outline-offset:2px}
  .qz-choices button:disabled{cursor:default; opacity:.45}
  .qz-choices button.ok{opacity:1; background:#2f7d4a; border-color:#8fe0aa; color:#fff}
  .qz-choices button.ng{opacity:1; background:#7d2f2f; border-color:#e09a8f; color:#fff}
'''
JS = r'''/* ===== 長崎クイズ =====
   1面おき（1・3・5・7・9面のあと。2・4・6・8面のあとはトークタイム）に1問。正解すると、つぎの出撃の兵力が1.5倍（宝物庫と同じ上乗せ）。
   まちがえても減らない。出した問題は覚えて、ひととおり出るまで同じ問題は出さない。
   問題は [問い, 正解, ちがう答え, ちがう答え, ひとこと] */
const QUIZ = [
  ["眼鏡橋は、川にうつると何に見える？", "めがね", "ハート", "星", "2つのアーチが中島川にうつって、めがねの形に見えるよ。"],
  ["カステラは、どこの国の人から伝わった？", "ポルトガル", "アメリカ", "エジプト", "400年以上前に、ポルトガルの人が長崎に伝えたといわれているよ。"],
  ["出島は、どんな形の島だった？", "おうぎ（せんす）の形", "まんまる", "三角形", "海をうめ立てて作った、おうぎの形の島だよ。"],
  ["江戸時代、出島で日本と貿易をしていたヨーロッパの国は？", "オランダ", "イタリア", "スペイン", "オランダの人が出島でくらして、品物や学問を伝えたよ。"],
  ["長崎ランタンフェスティバルは、何をお祝いするお祭りがもと？", "中国のお正月", "クリスマス", "七夕", "中国のお正月「春節」をお祝いする行事が始まりだよ。"],
  ["軍艦島では、昔なにをほっていた？", "石炭", "金", "ダイヤモンド", "海の底から石炭をほって、たくさんの人がくらしていたよ。"],
  ["軍艦島の、本当の名前は？", "端島（はしま）", "出島（でじま）", "佐渡島（さどがしま）", "形が軍艦ににているので、軍艦島とよばれるようになったよ。"],
  ["長崎くんちは、どの神社のお祭り？", "諏訪神社", "伊勢神宮", "出雲大社", "長崎の諏訪神社の秋のお祭りだよ。"],
  ["長崎くんちは、何月にある？", "10月", "4月", "7月", "毎年10月7日から9日まで。龍踊（じゃおどり）も人気だよ。"],
  ["坂本龍馬が、長崎で仲間と作った集まりは？", "亀山社中", "新選組", "白虎隊", "船で荷物を運ぶ、会社のような集まりだったよ。"],
  ["ちゃんぽんが生まれた町は？", "長崎", "札幌", "東京", "長崎の中華料理のお店で生まれたといわれているよ。"],
  ["長崎県が日本一なのは、どれ？", "島の数", "山の高さ", "湖の大きさ", "1,479の島があって、日本でいちばん多いよ（2023年の発表）。"],
  ["グラバー園に家がのこる、グラバーさんの国は？", "イギリス", "ブラジル", "インド", "長崎で商売をして、船や石炭の仕事にもかかわったよ。"],
  ["大浦天主堂は、今の日本にのこる中で、いちばん古い何？", "教会", "お城", "学校", "1864年にできた教会で、国宝だよ。"],
  ["軍艦島に、日本で初めて建ったのは？", "コンクリートの高いアパート", "遊園地", "動物園", "1916年にできた、鉄筋コンクリートの高いアパートだよ。"],
  ["軍艦島に人がいちばん多かったころ、何人くらい住んでいた？", "約5,300人", "約50人", "約5万人", "小さな島に、1960年ごろは約5,300人がくらしていたよ。"],
  ["長崎くんちで、同じ町がおどりを出すのは何年に1回？", "7年に1回", "毎年", "50年に1回", "町ごとに順番が決まっていて、7年に1回まわってくるよ。"],
  ["「くんち」という名前は、何からきたといわれている？", "9日（くにち）", "くじら", "くつした", "旧暦の9月9日のお祭りだったので、「くにち」が「くんち」になったといわれているよ。"],
  ["ちゃんぽんは、だれのために考えられたといわれている？", "中国から来た学生", "おすもうさん", "お殿さま", "安くて栄養があって、おなかいっぱいになるように考えられたんだって。"],
  ["出島は、はじめはどこの国の人のために作られた？", "ポルトガル", "オランダ", "アメリカ", "ポルトガルの人のために作られて、そのあとオランダの人がくらしたよ。"],
  ["長崎県にある1,479の島のうち、人が住んでいるのは？", "約70", "約700", "1,479ぜんぶ", "人が住んでいる島は、20に1つくらいなんだ。"],
];
const Quiz = (() => {
  const $ = (id) => document.getElementById(id), BONUS = 1.5;
  let after = null;
  const due = () => !inBonus && !!mapRun && mapRun.kind === "stage" && stage % 2 === 1 && stage < FINAL_STAGE;
  function pick() {
    let used = store.get("quiz.used", []); if (!Array.isArray(used) || used.length >= QUIZ.length) used = [];
    const rest = QUIZ.map((_, i) => i).filter((i) => used.indexOf(i) < 0), i = rest[Math.floor(Math.random() * rest.length)];
    store.set("quiz.used", used.concat(i));
    return QUIZ[i];
  }
  function show() {
    const q = pick(), box = $("qzChoices");
    $("qzTitle").textContent = "正解すると、仲間が1.5倍！"; $("qzText").textContent = q[0];
    $("qzNote").hidden = $("qzNext").hidden = true; $("qzSkip").hidden = false;
    const cs = [q[1], q[2], q[3]];
    for (let i = 2; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [cs[i], cs[j]] = [cs[j], cs[i]]; }
    box.innerHTML = "";
    cs.forEach((c) => { const b = document.createElement("button"); b.type = "button"; b.textContent = c; b.addEventListener("click", () => answer(q, b)); box.appendChild(b); });
    $("ovQuiz").hidden = false;
  }
  function answer(q, btn) {
    const ok = btn.textContent === q[1];
    $("qzChoices").querySelectorAll("button").forEach((b) => { b.disabled = true; if (b.textContent === q[1]) b.classList.add("ok"); });
    if (ok) {
      MAP.boost = MAP.boost ? { k: MAP.boost.k * BONUS, pk: MAP.boost.pk | 0 } : { k: BONUS, pk: 0 }; saveMap();
      $("qzTitle").textContent = "せいかい！ 仲間が1.5倍！"; Snd.great(); vib(60);
    } else { btn.classList.add("ng"); $("qzTitle").textContent = "おしい！ 答えは「" + q[1] + "」"; }
    $("qzNote").textContent = q[4];
    $("qzNote").hidden = $("qzNext").hidden = false; $("qzSkip").hidden = true; $("qzNext").focus();
  }
  function close() { $("ovQuiz").hidden = true; const f = after; after = null; if (f) f(); }
  $("qzNext").addEventListener("click", close); $("qzSkip").addEventListener("click", close);
  /** クイズを出す番なら出してから、そうでなければすぐ、f を呼ぶ */
  function then(f) { if (!due()) { f(); return; } after = f; ovClear.hidden = true; show(); }
  return { then };
})();

'''
def apply(s, booth):
    def r(a,b):
        nonlocal s
        assert s.count(a)==1,(s.count(a),a[:70]); s=s.replace(a,b)
    r('  <div class="ov" id="ovTalk" hidden>', HTML+'  <div class="ov" id="ovTalk" hidden>')
    r('  .talk-theme{', CSS+'  .talk-theme{')
    N='document.getElementById("btnNext").addEventListener("click", () => {\n  if (Team.take()) return;   // 3人組：つぎの子の番・注文へ\n'
    r(N, JS+N+'  Quiz.then(goNext);\n});\nfunction goNext() {\n')
    r('  startNode(stage + 1);\n});\ndocument.getElementById("btnMapClear")','  startNode(stage + 1);\n}\ndocument.getElementById("btnMapClear")')
    if booth: r('catch (e) {} startNode(st); });\n  $("btnRelayOver")','catch (e) {} Quiz.then(() => startNode(st)); });\n  $("btnRelayOver")')
    return s
