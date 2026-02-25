from __future__ import annotations

import os
from typing import Any, Dict

from logger import TraceLogger
from guardrails import limit_text, parse_dialogues
from tools import (
    new_run_id,
    tool_tts,
    tool_audio_mix,
)
from mcp_client import (
    mcp_memory_save,
)
from agents import ResearchAgent, WriterAgent, AnalyzerAgent, SummarizerAgent


def run_workflow(
    *,
    input_mode: str,      # 'url' or 'text'
    user_input: str,
    style_mode: str,      # 'thai'/'eng'/'mix'
    make_audio: bool = True,
) -> Dict[str, Any]:
    trace = TraceLogger()
    run_id = new_run_id()

    os.makedirs("outputs", exist_ok=True)

    # --- 0) Input guard ---
    user_input = user_input.strip()
    if not user_input:
        raise ValueError("Empty input")

    trace.log(step="INPUT_READY", agent="Orchestrator", status="ok", detail=f"run_id={run_id}", tool=None)

    # --- 1) Research Agent ---
    ra = ResearchAgent()
    trace.log(step="RESEARCH_START", agent=ra.name, status="ok", detail=f"mode={input_mode}", tool=None)

    try:
        research_out = ra.run(input_mode=input_mode, user_input=user_input)
        trace.log(
            step="RESEARCH_DONE",
            agent=ra.name,
            status="ok",
            detail=f"source={research_out['source']}, chars={len(research_out['research_text'])}",
            tool="mcp.web_scrape" if input_mode == "url" else None,  # ชื่อ tool ให้ดูเป็น MCP
        )
    except Exception as e:
        trace.log(step="RESEARCH_DONE", agent=ra.name, status="error", detail=str(e), tool="mcp.web_scrape")
        raise

    # --- save memory (via MCP) ---
    trace.log(step="MEMORY_SAVE", agent="Orchestrator", status="ok", detail="state=RESEARCH_DONE", tool="mcp.memory_save")
    mcp_memory_save(run_id, {"state": "RESEARCH_DONE", **research_out})

    # --- 2) Writer + Analyzer (retry 1) ---
    wa = WriterAgent()
    aa = AnalyzerAgent()

    revision_hint = ""
    script = ""
    for attempt in [1, 2]:
        trace.log(
            step="DRAFT_START",
            agent=wa.name,
            status="ok",
            detail=f"attempt={attempt}",
            tool="mcp.gemini_generate",
        )
        w_out = wa.run(research_text=research_out["research_text"], style_mode=style_mode, revision_hint=revision_hint)
        script = limit_text(w_out["script"], 12000)
        trace.log(step="DRAFT_DONE", agent=wa.name, status="ok", detail=f"chars={len(script)}", tool="mcp.gemini_generate")

        trace.log(step="ANALYZE_START", agent=aa.name, status="ok", detail="validating script", tool=None)
        a_out = aa.run(script)
        if a_out["pass"]:
            trace.log(step="ANALYZED_OK", agent=aa.name, status="ok", detail="passed", tool=None)
            break

        revision_hint = a_out["revision_hint"]
        trace.log(step="ANALYZED_FAIL", agent=aa.name, status="warn", detail=a_out["reason"], tool=None)

        if attempt == 2:
            raise ValueError(f"Script validation failed: {a_out['reason']}")

    trace.log(step="MEMORY_SAVE", agent="Orchestrator", status="ok", detail="state=DRAFT_SCRIPT_DONE", tool="mcp.memory_save")
    mcp_memory_save(run_id, {"state": "DRAFT_SCRIPT_DONE", "script": script})

    # --- 3) Summary ---
    sa = SummarizerAgent()
    trace.log(step="SUMMARY_START", agent=sa.name, status="ok", detail="summarizing", tool="mcp.gemini_generate")
    s_out = sa.run(script)
    summary = s_out["summary"]
    trace.log(step="SUMMARY_DONE", agent=sa.name, status="ok", detail=f"chars={len(summary)}", tool="mcp.gemini_generate")

    trace.log(step="MEMORY_SAVE", agent="Orchestrator", status="ok", detail="state=SUMMARY_READY", tool="mcp.memory_save")
    mcp_memory_save(run_id, {"state": "SUMMARY_READY", "summary": summary, "script": script})

    # --- 4) Audio Production (local tools) ---
    mp3_path = None
    if make_audio:
        try:
            dialogues = parse_dialogues(script)
            if not dialogues:
                raise ValueError("No dialogues parsed from script")

            out_dir = os.path.join("outputs", run_id)
            trace.log(step="TTS_START", agent="VoiceProducerAgent", status="ok", detail=f"lines={len(dialogues)}", tool="tool_tts")
            files = tool_tts(dialogues, out_dir=out_dir)
            trace.log(step="TTS_DONE", agent="VoiceProducerAgent", status="ok", detail=f"clips={len(files)}", tool="tool_tts")

            mp3_path = os.path.join(out_dir, "final_podcast.mp3")
            trace.log(step="MIX_START", agent="VoiceProducerAgent", status="ok", detail="mixing", tool="tool_audio_mix")
            tool_audio_mix(files, out_path=mp3_path)
            trace.log(step="AUDIO_READY", agent="VoiceProducerAgent", status="ok", detail=f"mp3={mp3_path}", tool="tool_audio_mix")

        except Exception as e:
            trace.log(step="AUDIO_FAILED", agent="VoiceProducerAgent", status="warn", detail=str(e), tool="tool_tts")
            mp3_path = None

    return {
        "run_id": run_id,
        "summary": summary,
        "script": script,
        "mp3_path": mp3_path,
        "trace": trace.to_dict_list(),
    }