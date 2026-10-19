# event/ — イベント用「ぼくの隊長」（試作）

2026年12月13日 NAGASAKI TIME EXPO（長崎JC・中央公園）のブース用。子どもが紙に描いた落書きが、Million March の先頭と「隊長」の段の兵になる。

本体の5ゲームは触らない（2026-09-28 の凍結方針）。ここだけで閉じる。企画メモは `030_JC/74人財/040_事業/20261213_地域事業/`。

## ファイル

| ファイル | 中身 |
|---|---|
| `index.html` | 取り込みページ。写真（またはサンプル）→ 紙の白を透明にして切り出し → `localStorage["ev:hero"]` に PNG の dataURL → `million_march.html` へ |
| `build.py` | `../million_march.html` から `million_march.html` を生成する。置き換えは件数を確かめて当てる。**手で直さず、build.py を直して再生成する** |
| `million_march.html` | 生成物。素材パスは `../assets/`、保存キーは `ev:` 始まり、ランキングは送らない |
| `sample_doodle.png` | 動作確認用の見本（影つきの紙に太い線）。会場でカメラが使えないときの逃げ道にもなる |

```bash
python event/build.py
```

## 仕組み

- 白抜き：写真ごとに「紙の白」を明るさの92%点で決め、そこから相対的に抜く（影や照明の差に強い）
- 隊長：`Hero` が dataURL を読み、白いふちどりを焼き込んだ2コマ（2コマ目は少し傾ける）を作る。`drawUnit` で味方の先頭（`u.lead`）と rank 1 を Hero で描き、武器は重ねない
- 取り込みのたびに `ev:` のキーを全部消す（会場のタブレットで前の子の軍が引き継がれないように）
- 落書きが無いまま `million_march.html` を開くと `index.html` へ戻す（`?nohero` で止められる）

## まだ無いもの（企画メモの順に足す）

- QRで持ち帰り（GAS に画像を預けて `?p=<id>` で開く）、12/31 の期限
- 高学年向け（迎撃ロードのボスを落書きに）、中学生向け（注文で設定を書き換え）
- かるた42枚を拾う要素、7月のキャラ（許可待ち）

## 背景（2026-10-19 追加）

`assets/backgrounds/` に長崎の風景8枚（ChatGPT で制作、元PNGは `assets/backgrounds_src/`、1536×1024 → webp）。1〜10面は5景色（眼鏡橋の朝／夕焼けの出島／稲佐山の夜景／軍艦島の夕日／天空のグラバー園）、11面以降はランタンの夜・くんちの秋・坂の街と路面電車を順に巡る（`EXTRA_THEMES`）。マップの帯も同じ絵。

## 本体との切り分け

- Google アナリティクスは送らない（`ga-disable` を常に立てる）。ランキング・プレイ回数も送らない（`RANKING_API = ""`）
- 感想は `../feedback.html?game=event`。**GAS 側（`ranking-gas.js` の `FEEDBACK_GAMES`）に `event` を足してあるので、Apps Script に貼り直して再デプロイするまで、イベント版からの感想は「invalid game」で弾かれる**
- 元PNG（`assets/backgrounds_src/`、約20MB）は `.gitignore` で除外。公開に乗るのは webp だけ

## まだ確かめていないこと

- 本物のカメラ（タブレット・スマホの `capture="environment"`）での取り込み。確認したのはサンプル画像だけ
- 兵力150超で「隊長」の段が落書きになるところ、11面以降（`EXTRA_THEMES`）の背景
- 幅320px（390pxと800pxは確認済み）

## 別リポジトリで公開する（GitHub Pages）

まちのAI屋さんのサイト（machino-ai.jp）とは別の場所に置くため、`--out` でスタンドアロン版を書き出す。素材は `assets/` 直下にまとめ、`../` を使わない。感想リンクは外す。

```bash
python event/build.py --out ../41_nagasaki_quest_event   # → mitsukenn/boku-no-taicho（machino-ai.jp/boku-no-taicho/）に push
```

注意：`mitsukenn` アカウントのプロジェクトは、ユーザーサイトの独自ドメイン設定により **machino-ai.jp/<リポジトリ名>/** で公開される（mitsukenn.github.io/ad-games/ → machino-ai.jp にリダイレクトされるのと同じ）。machino-ai.jp を使わない URL にするなら、別の GitHub 組織（Organization）か別アカウントで公開する。

## 2026-10-19 追加分

- **タイトル「長崎クエスト」**（委員会の了承待ちだが、本人の指示で先行）
- **長崎のアイテム**：道の端に落ちている（2ゲートに1つ）。拾うと兵力+8%（最低+3）、クリア画面に「集めた長崎のもの」。絵は `assets/items/`（ChatGPT で制作 → `make_items.py` で白抜き・256px webp。元PNGは `assets/items_src/`、git 管理外）。カステラ・ちゃんぽん・皿うどん・角煮まんじゅう・トルコライス・ミルクセーキ
- **オープニングの紙芝居**：背景7場面＋ナレーション。台本は `story.md`、音声は `make_story_audio.py`（Gemini TTS・Kore の声・本人の許可あり）で `assets/story/01〜07.mp3`。子ども1人につき1回（`ev:story.seen`）。「とばす」あり。タイトルの「ものがたり」で見直せる
- 落書きの隊長を大きく（先頭は兵の3.2倍）、白ふちどりを太く、足元に金の光の輪
- **隊長の名前**：index.html で入力（8文字まで・`ev:hero.name`）。タイトル「〇〇隊長、準備はいいか。」、出撃時「〇〇隊長、出撃！」、隊の結成「〇〇の隊長 結成!」、制圧・全滅・制覇の見出し、紙芝居の最後の場面（文字だけ。音声は「きみ」のまま）
- **トークタイム**：2・4・6・8面をクリアして「次のステージへ」を押すと、長崎の未来を考えるお題（7本・`TALKS`）とヒントを出す。「3分はかる」で時計が動き、「話したら、つぎのステージへ」で進む。ボーナス面・エンドレスでは出さない。**実際に2面をクリアしての流れは未確認**（画面と時計は確認済み）
