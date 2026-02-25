from __future__ import annotations
from typing import Dict, Any

from guardrails import limit_text, basic_content_check, validate_script_format
from mcp_client import mcp_web_scrape, mcp_gemini_generate


class ResearchAgent:
    name = "ResearchAgent"

    def run(self, input_mode: str, user_input: str) -> Dict[str, Any]:
        """
        input_mode: 'url' or 'text'
        returns: {research_text, source}
        """
        if input_mode == "url":
            text = mcp_web_scrape(user_input)  # ✅ MCP tool call
            return {"research_text": limit_text(text, 6000), "source": user_input}
        else:
            return {"research_text": limit_text(user_input, 6000), "source": "user_text"}


class WriterAgent:
    name = "WriterAgent"

    def run(self, research_text: str, style_mode: str, revision_hint: str = "") -> Dict[str, Any]:
        """
        style_mode: 'thai' / 'eng' / 'mix'
        returns: {script}
        """
        lang_rule = {
            "thai": "เขียนเป็นภาษาไทยทั้งหมด",
            "eng": "Write in English only",
            "mix": "เขียนแบบผสม ไทย/อังกฤษ (คำเทคนิคอังกฤษได้)",
        }.get(style_mode, "เขียนเป็นภาษาไทย")

        hint = f"\n\nข้อแนะนำในการแก้ไขจาก Analyzer:\n{revision_hint}\n" if revision_hint else ""

        prompt = f"""
คุณคือผู้ช่วยสร้างบทสนทนาแบบพอดแคสต์ 2 คน (Host A และ Host B)
กติกา:
- ต้องมีบรรทัดขึ้นต้นด้วย 'Host A:' หรือ 'Host B:' ทุกบรรทัด
- สลับพูดกันไปมาอย่างเป็นธรรมชาติ
- ความยาวประมาณ 1.5 - 3 นาที
- ห้ามใส่หัวข้อ/markdown/ตัวเลขลิสต์ แสดงเป็นบทพูดล้วน
- {lang_rule}

เนื้อหาอ้างอิง:
{research_text}

{hint}

เริ่มเขียนบทพูดเดี๋ยวนี้:
""".strip()

        script = mcp_gemini_generate(prompt)  # ✅ MCP tool call
        return {"script": script}


class AnalyzerAgent:
    name = "AnalyzerAgent"

    def run(self, script: str) -> Dict[str, Any]:
        ok, reason = basic_content_check(script)
        if not ok:
            return {
                "pass": False,
                "reason": reason,
                "revision_hint": "ลบ/หลีกเลี่ยงข้อมูลอ่อนไหว เช่น รหัสผ่าน/เลขบัญชี/OTP",
            }

        ok2, reason2 = validate_script_format(script)
        if not ok2:
            return {
                "pass": False,
                "reason": reason2,
                "revision_hint": "ทำให้ทุกบรรทัดขึ้นต้นด้วย Host A: หรือ Host B: และเพิ่มจำนวนบรรทัดให้ยาวขึ้น พร้อมสลับพูดกัน",
            }

        if len(script) < 400:
            return {
                "pass": False,
                "reason": "บทสั้นเกินไป",
                "revision_hint": "เพิ่มเนื้อหาให้ครอบคลุมมากขึ้น โดยยังคงรูปแบบ Host A/B",
            }

        return {"pass": True, "reason": "ok", "revision_hint": ""}


class SummarizerAgent:
    name = "SummarizerAgent"

    def run(self, script: str) -> Dict[str, Any]:
        prompt = f"""
สรุปบทสนทนานี้ให้สั้น กระชับ เป็น bullet 5-7 ข้อ (ภาษาไทย)
ห้ามเกิน 120 คำ
บทสนทนา:
{script}
""".strip()

        summary = mcp_gemini_generate(prompt)  # ✅ MCP tool call
        return {"summary": summary}