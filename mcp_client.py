# mcp_client.py
from __future__ import annotations

import asyncio
import json
import sys
from contextlib import AsyncExitStack
from typing import Any, Dict

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def _call_tool_async(tool_name: str, args: Dict[str, Any]) -> Any:
    """
    เปิด MCP server เป็น child process ผ่าน stdio แล้ว call tool 1 ครั้ง
    (ง่ายสุด, แน่นอนว่าทำงาน แต่จะช้ากว่าแบบ persistent session)
    """
    server_params = StdioServerParameters(
        command=sys.executable,     # ใช้ python ตัวเดียวกับ venv
        args=["mcp_server.py"],     # path ไป server script
        env=None,
    )

    async with AsyncExitStack() as stack:
        stdio_transport = await stack.enter_async_context(stdio_client(server_params))
        read, write = stdio_transport
        session = await stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        result = await session.call_tool(tool_name, args)
        # result.content เป็น list; ส่วนมากจะเป็น text ตัวเดียว
        return result


def call_mcp_tool(tool_name: str, args: Dict[str, Any]) -> Any:
    return asyncio.run(_call_tool_async(tool_name, args))


# helpers เฉพาะงานคุณ
def mcp_web_scrape(url: str) -> str:
    res = call_mcp_tool("web_scrape", {"url": url})
    return res.content[0].text  # type: ignore


def mcp_gemini_generate(prompt: str) -> str:
    res = call_mcp_tool("gemini_generate", {"prompt": prompt})
    return res.content[0].text  # type: ignore


def mcp_memory_save(run_id: str, data: Dict[str, Any]) -> None:
    call_mcp_tool("memory_save", {"run_id": run_id, "data_json": json.dumps(data, ensure_ascii=False)})


def mcp_memory_load(run_id: str) -> Dict[str, Any]:
    res = call_mcp_tool("memory_load", {"run_id": run_id})
    txt = res.content[0].text  # type: ignore
    return json.loads(txt) if txt else {}