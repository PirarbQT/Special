# tools.py
from __future__ import annotations

import os
import uuid
import asyncio
from typing import List, Tuple, Dict, Optional

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import google.generativeai as genai
import edge_tts
from moviepy.editor import AudioFileClip, concatenate_audioclips


# ==============================
# ENV + Gemini Setup
# ==============================

load_dotenv()

def _configure_gemini():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GOOGLE_API_KEY in .env")
    genai.configure(api_key=api_key)

def _pick_working_model() -> str:
    """
    เลือกโมเดลที่รองรับ generateContent จริง
    """
    _configure_gemini()

    preferred = os.getenv("GEMINI_MODEL", "").strip()

    # ดึงรายชื่อโมเดลที่ใช้ generateContent ได้
    available = []
    for m in genai.list_models():
        if "generateContent" in getattr(m, "supported_generation_methods", []):
            available.append(m.name.replace("models/", ""))

    # 1) ถ้า user ระบุ model ใน .env และใช้ได้
    if preferred and preferred in available:
        return preferred

    # 2) fallback ลองชื่อที่มักมี
    fallback = [
        "gemini-1.5-flash-latest",
        "gemini-1.5-pro-latest",
        "gemini-1.0-pro",
        "gemini-pro",
    ]

    for name in fallback:
        if name in available:
            return name

    # 3) ถ้าไม่มีเลย
    if available:
        return available[0]

    raise RuntimeError("No Gemini model available for generateContent.")

def tool_gemini_generate(prompt: str) -> str:
    model_name = _pick_working_model()
    model = genai.GenerativeModel(model_name)
    resp = model.generate_content(prompt)
    return (resp.text or "").strip()


# ==============================
# Tool: Web Scrape
# ==============================

def tool_web_scrape(url: str, timeout: int = 12) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")

    # ลบ script/style
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator=" ")
    text = " ".join(text.split())
    return text


# ==============================
# Tool: TTS (edge-tts with fallback)
# ==============================

VOICE_A = "th-TH-PremwadeeNeural"
VOICE_B = "th-TH-NiwatNeural"

async def _tts_one_edge(text: str, voice: str, out_path: str):
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(out_path)

def _tts_one_gtts(text: str, out_path: str, lang: str = "th"):
    # fallback online
    from gtts import gTTS
    tts = gTTS(text=text, lang=lang)
    tts.save(out_path)

def tool_tts(dialogues: List[Tuple[str, str]], out_dir: str) -> List[str]:
    """
    dialogues = [("A","text"), ("B","text")]
    จะพยายามใช้ edge-tts ก่อน ถ้าโดน 403 จะ fallback เป็น gTTS
    """
    os.makedirs(out_dir, exist_ok=True)
    files: List[str] = []

    # 1) try edge-tts
    try:
        async def run_all_edge():
            tasks = []
            for i, (speaker, text) in enumerate(dialogues, start=1):
                voice = VOICE_A if speaker == "A" else VOICE_B
                out_path = os.path.join(out_dir, f"line_{i:03d}_{speaker}.mp3")
                files.append(out_path)
                tasks.append(_tts_one_edge(text, voice, out_path))
            await asyncio.gather(*tasks)

        asyncio.run(run_all_edge())
        return files

    except Exception as e:
        # 2) fallback gTTS (สร้างใหม่ทับไฟล์เดิม)
        files = []
        for i, (speaker, text) in enumerate(dialogues, start=1):
            out_path = os.path.join(out_dir, f"line_{i:03d}_{speaker}.mp3")
            files.append(out_path)

            # lang เลือกแบบง่าย: ถ้ามีตัวอักษรอังกฤษเยอะให้ en ไม่งั้น th
            lang = "en" if sum(c.isascii() for c in text) / max(len(text), 1) > 0.8 else "th"
            _tts_one_gtts(text, out_path, lang=lang)

        return files

# ==============================
# Tool: Mix Audio
# ==============================

def tool_audio_mix(mp3_files: List[str], out_path: str) -> str:
    clips = [AudioFileClip(p) for p in mp3_files]
    final = concatenate_audioclips(clips)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final.write_audiofile(out_path, fps=44100, logger=None)

    for c in clips:
        c.close()
    final.close()

    return out_path


# ==============================
# Tool: Memory (Simple JSON)
# ==============================

def tool_memory_save(run_id: str, data: Dict):
    os.makedirs("memory", exist_ok=True)
    path = os.path.join("memory", f"{run_id}.json")

    import json
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            old = json.load(f)
    else:
        old = {}

    old.update(data)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, indent=2)

def tool_memory_load(run_id: str) -> Optional[Dict]:
    path = os.path.join("memory", f"{run_id}.json")
    if not os.path.exists(path):
        return None
    import json
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ==============================
# Utility
# ==============================

def new_run_id() -> str:
    return uuid.uuid4().hex[:10]