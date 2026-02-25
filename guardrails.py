from __future__ import annotations
import re
from typing import Tuple


FORBIDDEN_HINTS = [
    "เลขบัตรประชาชน", "รหัสผ่าน", "password", "otp", "one-time password",
    "บัญชีธนาคาร", "เลขบัญชี", "บัตรเครดิต", "cvv"
]

def limit_text(text: str, max_chars: int = 6000) -> str:
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars]

def basic_content_check(text: str) -> Tuple[bool, str]:
    low = text.lower()
    for k in FORBIDDEN_HINTS:
        if k.lower() in low:
            return False, f"พบข้อความที่อาจเป็นข้อมูลอ่อนไหว: {k}"
    return True, "ok"

def validate_script_format(script: str) -> Tuple[bool, str]:
    # ต้องมี Host A/B และมีบทพูดอย่างน้อย 6 บรรทัด
    if "Host A:" not in script or "Host B:" not in script:
        return False, "รูปแบบไม่ถูกต้อง: ต้องมี 'Host A:' และ 'Host B:'"
    lines = [ln.strip() for ln in script.splitlines() if ln.strip()]
    if len(lines) < 6:
        return False, "บทพูดสั้นเกินไป (น้อยกว่า 6 บรรทัด)"
    return True, "ok"

def parse_dialogues(script: str):
    """
    คืน list[tuple[speaker, text]]
    speaker: 'A' หรือ 'B'
    """
    dialogues = []
    for raw in script.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("Host A:"):
            dialogues.append(("A", line.replace("Host A:", "", 1).strip()))
        elif line.startswith("Host B:"):
            dialogues.append(("B", line.replace("Host B:", "", 1).strip()))
    return dialogues