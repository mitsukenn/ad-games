/**
 * AIゲーム実験室（広告ゲーム） オンラインランキング用 Google Apps Script
 * ------------------------------------------------------------
 * 【使い方】
 * 1. Googleドライブで新しいスプレッドシートを作る（名前は「広告ゲーム_ランキング」など）
 *    ※テトリスパズルのスプレッドシートとは別にする
 * 2. メニュー「拡張機能」→「Apps Script」を開く
 * 3. 既存のコードを消して、このファイルの中身を全部貼り付けて保存
 *    （SPREADSHEET_ID は空のままでOK。そのスプレッドシートに書き込みます）
 * 4. 右上「デプロイ」→「新しいデプロイ」→ 種類の選択（歯車）で「ウェブアプリ」
 *      次のユーザーとして実行: 自分
 *      アクセスできるユーザー: 全員          ← ここ重要（ゲームから読み書きするため）
 * 5. 「デプロイ」→ 承認を求められたら許可
 * 6. 表示される「ウェブアプリのURL」(https://script.google.com/macros/s/××××/exec) をコピー
 * 7. geigeki_road.html の  const RANKING_API = "";  にそのURLを貼り付ける
 *
 * ※コードを更新したときは「デプロイ」→「デプロイを管理」→ 鉛筆マーク →
 *   バージョン「新バージョン」→ デプロイ、とすればURLは変わりません。
 *
 * 【シート構成】
 *   records … 日時 / 日付 / ゲーム / なまえ / ステージ / 兵力 / 撃破 / 端末ID
 *   無ければ自動で作られます。1回のプレイ結果を1行ずつ足していきます。
 *   plays  … ゲーム / 名前 / プレイ回数 / 最後に遊ばれた日時
 *   AIゲーム実験室の全ゲーム（別リポジトリのゲームも）が、遊び始めるたびに1回ずつ数える。2026-09-27 から数え始めた。
 *   feedback … 日時 / ゲーム / 種類 / おもしろさ / 内容 / なまえ / 端末
 *
 * 【順位の決め方】
 *   到達ステージが高い順 → 同じなら最高兵力が多い順 → 同じなら撃破数が多い順。
 *   ステージ 11 は「全10ステージ制覇」（またはエクストラ1面で力尽きた）の意味。
 *   12 以降はエクストラステージ（EX2, EX3…）で力尽きた＝その手前の EX まで突破。
 *   兵力は上限なく増えるので、兵力だけで比べると新しい人が絶対に追いつけなくなる。
 *   そのため「どこまで進んだか」を一番の基準にしている。
 *
 * 【API】（game は "geigeki" など。省略時は geigeki）
 *   GET  ?view=week&game=geigeki&uid=xxx  … 今週の順位（月曜0時〜・日本時間。1人1件・その週のベスト）
 *   GET  ?view=month&game=geigeki&uid=xxx … 今月の順位（1日〜。1人1件・その月のベスト）
 *   GET  ?view=year&game=geigeki&uid=xxx  … 今年の順位（1月1日〜。1人1件・その年のベスト）
 *   GET  ?view=today …… 古いゲーム画面のために残している（今日のベスト）
 *   POST {game, name, stage, army, kills, uid, view} … 記録を登録。view（week/month/year・省略時は week）の順位を返す
 *   どの返事にも players（これまでにランキング登録したことのある人数＝端末IDの数・全期間）が入る。
 *   GET  ?view=players … { players: { geigeki: 人数, million: 人数, all: 全ゲームで重複なしの人数 } }（トップページ用）
 *   POST {type: "play", game} … プレイ回数を1つ増やす（同じ人でも毎回数える）。game は PLAY_GAMES のどれか
 *   GET  ?view=plays …… { plays: { geigeki: 回数, million: 回数, …, all: 合計 } }
 *   POST {type: "feedback", game, kind, stars, text, name, device} … 感想・改善案を feedback シートに1件足す（feedback.html から）
 *   uid を付けると、上位に入っていなくても自分の順位が me に入って返る。
 */

// 空なら、このスクリプトを作ったスプレッドシートに書き込む
var SPREADSHEET_ID = '';
var SHEET_NAME = 'records';
// ランキングに返す件数
var TOP_N = 20;
// ありえない値を弾く簡易チェック
var MAX_STAGE = 99;          // エクストラステージは終わりがないので余裕を持たせる
var MAX_ARMY = 1e15;
var MAX_KILLS = 1e12;
var GAMES = ['geigeki', 'million', 'nagasaki'];   // nagasaki = 長崎クエスト（event/）
// プレイ回数を数えるゲーム（ランキングの無いゲームも含む）と、シートに出す名前
var PLAY_GAMES = { geigeki: '迎撃ロード', million: 'Million March', power: 'パワータワー', snow: 'スノーグリル', tetris: 'テトリスパズル' };
var PLAY_SHEET = 'plays';
var FEEDBACK_SHEET = 'feedback';
var FEEDBACK_GAMES = { lab: '実験室全体', event: 'ぼくの隊長（イベント）' };   // PLAY_GAMES に加えて選べるもの
var FEEDBACK_KINDS = ['感想', '改善案', '不具合'];
var FEEDBACK_MAX = 600;

function getSheet_() {
  var ss = SPREADSHEET_ID ? SpreadsheetApp.openById(SPREADSHEET_ID) : SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    sh.appendRow(['日時', '日付', 'ゲーム', 'なまえ', 'ステージ', '兵力', '撃破', '端末ID']);
    sh.setFrozenRows(1);
  }
  return sh;
}

/** プレイ回数のシート。ゲームごとに1行（無ければ作る） */
function getPlaySheet_() {
  var ss = SPREADSHEET_ID ? SpreadsheetApp.openById(SPREADSHEET_ID) : SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(PLAY_SHEET);
  if (!sh) {
    sh = ss.insertSheet(PLAY_SHEET);
    sh.appendRow(['ゲーム', '名前', 'プレイ回数', '最後に遊ばれた日時']);
    sh.setFrozenRows(1);
    Object.keys(PLAY_GAMES).forEach(function (g) { sh.appendRow([g, PLAY_GAMES[g], 0, '']); });
  }
  return sh;
}

/** プレイ回数を1つ増やす */
function addPlay_(game) {
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sh = getPlaySheet_();
    var last = sh.getLastRow();
    var ids = last < 2 ? [] : sh.getRange(2, 1, last - 1, 1).getValues().map(function (r) { return String(r[0]); });
    var i = ids.indexOf(game);
    if (i === -1) { sh.appendRow([game, PLAY_GAMES[game], 1, new Date()]); return; }
    var cell = sh.getRange(i + 2, 3);
    cell.setValue((Number(cell.getValue()) || 0) + 1);
    sh.getRange(i + 2, 4).setValue(new Date());
  } finally {
    lock.releaseLock();
  }
}

/** ゲームごとのプレイ回数と合計 */
function playsAll_() {
  var sh = getPlaySheet_();
  var last = sh.getLastRow();
  var out = { all: 0 };
  Object.keys(PLAY_GAMES).forEach(function (g) { out[g] = 0; });
  if (last < 2) return out;
  sh.getRange(2, 1, last - 1, 3).getValues().forEach(function (r) {
    var g = String(r[0]), n = Number(r[2]) || 0;
    if (!PLAY_GAMES.hasOwnProperty(g)) return;
    out[g] = n; out.all += n;
  });
  return out;
}

/** 感想・改善案を1件足す。シートの数式として動かないよう、= + - @ で始まる文字は頭に ' を付ける */
function addFeedback_(body) {
  var game = String(body.game || '');
  var gameName = PLAY_GAMES[game] || FEEDBACK_GAMES[game];
  if (!gameName) return 'invalid game';
  var text = cleanText_(body.text, FEEDBACK_MAX);
  if (text.length < 2) return 'empty';
  var kind = FEEDBACK_KINDS.indexOf(body.kind) === -1 ? '感想' : body.kind;
  var stars = Math.floor(Number(body.stars));
  stars = stars >= 1 && stars <= 5 ? stars : '';
  var name = cleanText_(body.name, 12).replace(/\n/g, ' ');
  var device = cleanText_(body.device, 60).replace(/\n/g, ' ');
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var ss = SPREADSHEET_ID ? SpreadsheetApp.openById(SPREADSHEET_ID) : SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName(FEEDBACK_SHEET);
    if (!sh) {
      sh = ss.insertSheet(FEEDBACK_SHEET);
      sh.appendRow(['日時', 'ゲーム', '種類', 'おもしろさ', '内容', 'なまえ', '端末']);
      sh.setFrozenRows(1);
    }
    sh.appendRow([new Date(), gameName, kind, stars, text, name, device]);
  } finally {
    lock.releaseLock();
  }
  return '';
}
function cleanText_(v, max) {
  var t = String(v || '').replace(/\r\n?/g, '\n').replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, '').trim().slice(0, max);
  return /^[=+\-@]/.test(t) ? "'" + t : t;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/** 日本時間の「今日」を YYYY-MM-DD で返す */
function todayKey_() {
  return Utilities.formatDate(new Date(), 'Asia/Tokyo', 'yyyy-MM-dd');
}
/** 日本時間の「今週の月曜」を YYYY-MM-DD で返す */
function weekStartKey_() {
  var now = new Date();
  var dow = Number(Utilities.formatDate(now, 'Asia/Tokyo', 'u'));   // 1=月曜 … 7=日曜
  return Utilities.formatDate(new Date(now.getTime() - (dow - 1) * 86400000), 'Asia/Tokyo', 'yyyy-MM-dd');
}
/** 日本時間の「今月1日」を YYYY-MM-DD で返す */
function monthStartKey_() {
  return todayKey_().slice(0, 8) + '01';
}
/** 日本時間の「今年1月1日」を YYYY-MM-DD で返す */
function yearStartKey_() {
  return todayKey_().slice(0, 5) + '01-01';
}
/** 期間の名前から、集計を始める日を返す（知らない名前は今週） */
function viewStart_(view) {
  if (view === 'month') return monthStartKey_();
  if (view === 'year') return yearStartKey_();
  if (view === 'today') return todayKey_();
  return weekStartKey_();
}

function cleanGame_(v) {
  var g = String(v || 'geigeki');
  return GAMES.indexOf(g) === -1 ? 'geigeki' : g;
}
function cleanUid_(v) {
  return String(v || '').replace(/[^\w-]/g, '').slice(0, 32);
}
/** 名前の整形（改行やタブを詰めて12文字まで） */
function cleanName_(v) {
  var name = String(v || 'ななし').replace(/[\r\n\t]/g, ' ').trim().slice(0, 12);
  return name || 'ななし';
}

/** 良い記録ほど前に来る並び順 */
function better_(a, b) {
  if (b.stage !== a.stage) return b.stage - a.stage;
  if (b.army !== a.army) return b.army - a.army;
  return b.kills - a.kills;
}

/** 指定ゲームの、fromDay（YYYY-MM-DD）以降の記録を読む */
function readRows_(game, fromDay) {
  var sh = getSheet_();
  var last = sh.getLastRow();
  if (last < 2) return [];
  return sh.getRange(2, 1, last - 1, 8).getValues().map(function (row) {
    var day = row[1];
    if (day instanceof Date) day = Utilities.formatDate(day, 'Asia/Tokyo', 'yyyy-MM-dd');
    return {
      day: String(day),
      game: String(row[2]),
      name: String(row[3]),
      stage: Number(row[4]) || 0,
      army: Number(row[5]) || 0,
      kills: Number(row[6]) || 0,
      uid: String(row[7]),
    };
  }).filter(function (r) { return r.game === game && r.day >= fromDay; });
}

/** これまでにランキング登録したことのある人数（端末IDの数・全期間）をゲームごとに数える。
 *  all は全ゲーム合わせて重複なしの人数（2つのゲームで同じ端末は1人） */
function playersAll_() {
  var sh = getSheet_();
  var last = sh.getLastRow();
  var seen = {}, count = { all: 0 }, seenAll = {};
  GAMES.forEach(function (g) { seen[g] = {}; count[g] = 0; });
  if (last < 2) return count;
  sh.getRange(2, 3, last - 1, 6).getValues().forEach(function (row) {
    var g = String(row[0]), uid = String(row[5]);
    if (!seen[g] || !uid || seen[g][uid]) return;
    seen[g][uid] = true;
    count[g]++;
    if (!seenAll[uid]) { seenAll[uid] = true; count.all++; }
  });
  return count;
}

/** 同じ端末はベストの1件だけ残して並べる */
function bestPerUid_(rows) {
  var byUid = {};
  rows.forEach(function (r) {
    var cur = byUid[r.uid];
    if (!cur || better_(r, cur) < 0) byUid[r.uid] = r;
    else if (cur) cur.name = r.name;             // 表示名は最新のものにする
  });
  var list = Object.keys(byUid).map(function (k) { return byUid[k]; });
  list.sort(better_);
  return list;
}

/** fromDay 以降のランキング（全員分・順位つき）。1人1件のベスト記録を「到達ステージ → 最大兵力 → 撃破数」で並べる */
function bestSince_(game, fromDay) {
  var list = bestPerUid_(readRows_(game, fromDay));
  return list.map(function (r, i) {
    return { rank: i + 1, name: r.name, stage: r.stage, army: r.army, kills: r.kills, uid: r.uid };
  });
}

/** 上位だけを返し、uid があれば自分の順位も添える（端末IDは自分のものだけ返す） */
function pack_(view, all, uid, game) {
  var me = null;
  var entries = all.slice(0, TOP_N).map(function (e) {
    var o = shallow_(e);
    o.mine = !!uid && e.uid === uid;
    delete o.uid;
    return o;
  });
  if (uid) {
    for (var i = 0; i < all.length; i++) {
      if (all[i].uid === uid) { me = shallow_(all[i]); delete me.uid; break; }
    }
  }
  return { view: view, total: all.length, entries: entries, me: me, players: playersAll_()[game] || 0 };
}
function shallow_(o) {
  var r = {};
  for (var k in o) r[k] = o[k];
  return r;
}

function doGet(e) {
  try {
    var p = (e && e.parameter) || {};
    if (p.view === 'players') return json_({ players: playersAll_() });
    if (p.view === 'plays') return json_({ plays: playsAll_() });
    var game = cleanGame_(p.game);
    var uid = cleanUid_(p.uid);
    var view = ['month', 'year', 'today'].indexOf(p.view) === -1 ? 'week' : p.view;
    return json_(pack_(view, bestSince_(game, viewStart_(view)), uid, game));
  } catch (err) {
    return json_({ entries: [], error: String(err) });
  }
}

/** 記録の登録： POST（本文はJSON、Content-Type は text/plain にしてプリフライトを避ける） */
function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents);
    if (body.type === 'play') {                      // プレイ回数（記録の登録ではない）
      var pg = String(body.game || '');
      if (!PLAY_GAMES.hasOwnProperty(pg)) return json_({ ok: false, error: 'invalid game' });
      addPlay_(pg);
      return json_({ ok: true });
    }
    if (body.type === 'feedback') {                  // 感想・改善案
      var err = addFeedback_(body);
      return json_(err ? { ok: false, error: err } : { ok: true });
    }
    var game = cleanGame_(body.game);
    var uid = cleanUid_(body.uid);
    if (!uid) return json_({ ok: false, error: 'invalid uid' });

    var stage = Math.floor(Number(body.stage));
    var army = Math.floor(Number(body.army));
    var kills = Math.floor(Number(body.kills));
    if (!isFinite(stage) || stage < 1 || stage > MAX_STAGE) return json_({ ok: false, error: 'invalid stage' });
    if (!isFinite(army) || army < 0 || army > MAX_ARMY) return json_({ ok: false, error: 'invalid army' });
    if (!isFinite(kills) || kills < 0 || kills > MAX_KILLS) return json_({ ok: false, error: 'invalid kills' });

    // 日付はサーバー側で決める（過去の日に入れ直せないように）
    var lock = LockService.getScriptLock();
    lock.waitLock(10000);
    try {
      getSheet_().appendRow([new Date(), todayKey_(), game, cleanName_(body.name), stage, army, kills, uid]);
    } finally {
      lock.releaseLock();
    }
    var view = ['month', 'year'].indexOf(body.view) === -1 ? 'week' : body.view;
    var res = pack_(view, bestSince_(game, viewStart_(view)), uid, game);
    res.ok = true;
    return json_(res);
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}
