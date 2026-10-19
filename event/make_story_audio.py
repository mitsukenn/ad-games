# -*- coding: utf-8 -*-
"""オープニングのナレーションを Gemini の読み上げ（TTS）で作る。
   story.md の表の「ナレーション」列を1場面ずつ読み、event/assets/story/01.mp3 … に保存する。
   API キーは 29_Nanobanana_操作/.env の GEMINI_API_KEY。

   python event/make_story_audio.py
"""
import io, os, re, sys, struct, subprocess, wave

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(HERE, "..", "..", "29_Nanobanana_操作", ".env")
OUT = os.path.join(HERE, "assets", "story")
os.makedirs(OUT, exist_ok=True)

key = ""
for line in io.open(ENV, encoding="utf-8"):
    if line.startswith("GEMINI_API_KEY="):
        key = line.split("=", 1)[1].strip().strip('"')
if not key:
    sys.exit("GEMINI_API_KEY が見つかりません")

lines = []
for line in io.open(os.path.join(HERE, "story.md"), encoding="utf-8"):
    m = re.match(r"^\|\s*(\d+)\s*\|[^|]*\|\s*(.+?)\s*\|\s*$", line)
    if m:
        lines.append((int(m.group(1)), m.group(2)))
if not lines:
    sys.exit("story.md に場面がありません")

from google import genai
from google.genai import types
client = genai.Client(api_key=key)

VOICE = "Kore"   # 落ち着いた女性の声。子ども向けの語りなので、はっきり・ゆっくり

for no, text in lines:
    wav_path = os.path.join(OUT, "%02d.wav" % no)
    mp3_path = os.path.join(OUT, "%02d.mp3" % no)
    if os.path.exists(mp3_path):
        print("スキップ（済）:", mp3_path); continue
    prompt = "子どもに語りかける紙芝居のナレーターとして、やさしく、はっきり、少しゆっくり読んでください。\n" + text
    res = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE))),
        ),
    )
    pcm = res.candidates[0].content.parts[0].inline_data.data   # 24kHz 16bit mono の PCM
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-codec:a", "libmp3lame", "-b:a", "64k", mp3_path])
    if r.returncode == 0:
        os.remove(wav_path)
        print("作成:", mp3_path, os.path.getsize(mp3_path) // 1024, "KB")
    else:
        print("mp3 変換に失敗（wav のまま）:", wav_path)
