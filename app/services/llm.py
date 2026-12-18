import json
from openai import AsyncOpenAI
from app.config import get_settings
from app.scrapeatlas.client import ScrapeAtlasError
from app.services.prompts import RESEARCH_SYSTEM_PROMPT, ASK_SYSTEM_PROMPT

class ResearchLLM:
    def __init__(self):
        s = get_settings()
        if not s.coreweave_api_key:
            raise ScrapeAtlasError("COREWEAVE_API_KEY is not configured", status_code=503)
        headers = {}
        if s.coreweave_project:
            headers["OpenAI-Project"] = s.coreweave_project
        self.client = AsyncOpenAI(
            base_url=s.coreweave_base_url,
            api_key=s.coreweave_api_key,
            default_headers=headers or None,
            timeout=s.llm_timeout_seconds,
            max_retries=1
        )
        self.model = s.coreweave_model

    async def analyze(self, topic: str, items: list[dict]) -> dict:
        compact = []
        remaining = get_settings().max_total_context_chars
        for index, item in enumerate(items, start=1):
            row = {
                "evidence_id": f"S{index}",
                "source": item["source"],
                "title": item["title"],
                "text": item["text"],
                "url": item.get("url"),
                "metrics": item.get("metrics", {})
            }
            blob = json.dumps(row, ensure_ascii=False)
            if len(blob) > remaining:
                break
            compact.append(row)
            remaining -= len(blob)
        user_prompt = (
            f"Research topic: {topic}\n"
            f"Records ({len(compact)} of {len(items)} included):\n"
            f"{json.dumps(compact, ensure_ascii=False)}"
        )
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": RESEARCH_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2,
                max_tokens=2500,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception as exc:
            raise ScrapeAtlasError(f"CoreWeave research analysis failed: {exc}", status_code=502) from exc

    async def answer(self, question: str, research: dict) -> str:
        compact = {
            "topic": research.get("topic"),
            "analysis": research.get("analysis"),
            "items": research.get("items", [])[:40]
        }
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": ASK_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Research context:\n{json.dumps(compact, ensure_ascii=False)[:30000]}\n\nQuestion: {question}"}
                ],
                temperature=0.2,
                max_tokens=1200
            )
            return response.choices[0].message.content or "No answer returned."
        except Exception as exc:
            raise ScrapeAtlasError(f"CoreWeave Q&A failed: {exc}", status_code=502) from exc
