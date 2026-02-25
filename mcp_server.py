# mcp_server.py
from __future__ import annotations

import os
import sys
import json
from typing import Any, Dict, List

from mcp.server.fastmcp import FastMCP

# import tools เดิมของคุณ (local implementations)
import tools  # ใช้ tools.py ที่คุณมีอยู่ตอนนี้

mcp = FastMCP("podcast-tools")

# ✅ ห้าม print() ลง stdout ใน stdio server
def _log(msg: str):
    print(msg, file=sys.stderr)


@mcp.tool()
async def web_scrape(url: str) -> str:
    """Scrape web page text from a URL."""
    _log(f"[MCP] web_scrape url={url}")
    return tools.tool_web_scrape(url)


@mcp.tool()
async def gemini_generate(prompt: str) -> str:
    """Generate text using Gemini with auto model selection."""
    _log(f"[MCP] gemini_generate prompt_chars={len(prompt)}")
    return tools.tool_gemini_generate(prompt)


@mcp.tool()
async def memory_save(run_id: str, data_json: str) -> bool:
    """Save memory as JSON string. data_json must be a JSON-encoded object."""
    _log(f"[MCP] memory_save run_id={run_id}")
    data: Dict[str, Any] = json.loads(data_json)
    tools.tool_memory_save(run_id, data)
    return True


@mcp.tool()
async def memory_load(run_id: str) -> str:
    """Load memory and return JSON string (or empty JSON {})."""
    _log(f"[MCP] memory_load run_id={run_id}")
    data = tools.tool_memory_load(run_id) or {}
    return json.dumps(data, ensure_ascii=False)


def main():
    # stdio transport ตามตัวอย่างเอกสาร MCP
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()