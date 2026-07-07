import os
from typing import Optional, Union

import requests
from qwen_agent.tools.base import BaseTool, register_tool

YDC_API_KEY = os.environ.get("YDC_API_KEY", "")
YOUCOM_RESEARCH_URL = "https://api.you.com/v1/research"
YOUCOM_RESEARCH_EFFORT = os.environ.get("YOUCOM_RESEARCH_EFFORT", "standard")


@register_tool("youcom_research", allow_overwrite=True)
class YoucomResearch(BaseTool):
    name = "youcom_research"
    description = (
        "Runs multi-step research via the You.com Research API. "
        "Given a research question, it performs multiple searches, reads sources, "
        "and returns a synthesized answer with inline citations and source URLs."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The research question or complex query requiring in-depth investigation.",
            },
        },
        "required": ["query"],
    }

    def __init__(self, cfg: Optional[dict] = None):
        super().__init__(cfg)

    def call(self, params: Union[str, dict], **kwargs) -> str:
        try:
            query = params["query"]
        except (KeyError, TypeError):
            return "[youcom_research] Invalid request: provide a JSON object with a 'query' field."

        api_key = YDC_API_KEY
        if not api_key:
            # MINIMAL: no silent fallback — caller must set the key or switch backends
            return "[youcom_research] YDC_API_KEY not set. Export YDC_API_KEY to use this tool."

        try:
            response = requests.post(
                YOUCOM_RESEARCH_URL,
                headers={"X-API-Key": api_key, "Content-Type": "application/json"},
                json={"input": query, "research_effort": YOUCOM_RESEARCH_EFFORT},
                timeout=120,
            )
            response.raise_for_status()
        except requests.RequestException as e:
            return f"[youcom_research] Request failed: {e}"

        data = response.json()
        output = data.get("output", {})
        content = output.get("content", "")
        sources = output.get("sources", [])

        # Format sources as a numbered list
        source_lines = []
        for idx, src in enumerate(sources, 1):
            url = src.get("url", "")
            title = src.get("title", url)
            source_lines.append(f"{idx}. [{title}]({url})")

        result = content
        if source_lines:
            result += "\n\n## Sources\n" + "\n".join(source_lines)

        return result or "[youcom_research] No content returned."
