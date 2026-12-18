import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from app.schemas import (
    APIErrorResponse,
    ResearchAskRequest,
    ResearchAskResponse,
    ResearchRequest,
    ResearchResponse,
)
from app.scrapeatlas.client import ScrapeAtlasClient, ScrapeAtlasError
from app.services.normalize import normalize_reddit, normalize_producthunt
from app.services.llm import ResearchLLM
from app.services.report import build_html
from app.config import get_settings

router = APIRouter(prefix="/research")

@router.post("/create", response_model=ResearchResponse, tags=["Research"])
async def create_research(request: ResearchRequest):
    settings = get_settings()
    try:
        atlas = ScrapeAtlasClient()
        raw, source_meta, normalized = {}, {}, []
        if "reddit" in request.sources:
            raw["reddit"] = await atlas.reddit_search(
                request.topic, request.max_results_per_source,
                request.reddit_sort, request.reddit_time_window
            )
            normalized.extend(normalize_reddit(raw["reddit"], settings.max_content_chars_per_item))
            source_meta["reddit"] = {
                "status": raw["reddit"].get("status"),
                "request_id": raw["reddit"].get("requestId"),
                "coverage": raw["reddit"].get("coverage")
            }
        if "producthunt" in request.sources:
            raw["producthunt"] = await atlas.producthunt_search(
                request.topic, request.producthunt_type, request.max_results_per_source
            )
            normalized.extend(normalize_producthunt(raw["producthunt"], settings.max_content_chars_per_item))
            source_meta["producthunt"] = {
                "status": raw["producthunt"].get("status"),
                "request_id": raw["producthunt"].get("requestId"),
                "coverage": raw["producthunt"].get("coverage")
            }
        if not normalized:
            raise ScrapeAtlasError(
                "ScrapeAtlas returned no normalizable records. Inspect source status and coverage.",
                status_code=424, details={"sources": source_meta}
            )
        analysis = await ResearchLLM().analyze(request.topic, [x.model_dump(exclude={"raw"}) for x in normalized])
        research_id = "res_" + uuid.uuid4().hex[:12]
        items = [x.model_dump(exclude={"raw": not request.include_raw_data}) for x in normalized]
        report = build_html(request.topic, analysis, items, research_id)
        partial = any(str(v.get("status", "")).lower() == "partial" for v in source_meta.values())
        return ResearchResponse(
            research_id=research_id, topic=request.topic,
            status="partial" if partial else "completed",
            generated_at=datetime.now(timezone.utc).isoformat(),
            sources=source_meta, item_count=len(items), analysis=analysis,
            items=normalized, report_html=report
        )
    except ScrapeAtlasError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": str(exc), **exc.details}) from exc

@router.post(
    "/ask",
    tags=["Research Q&A"],
    summary="Ask a question about a research report",
    description=(
        "Answers using only context supplied in the request. Pass the report from "
        "`/research/create`, or a saved subset containing `topic`, `analysis`, and "
        "`items`. Reports are not stored. The answer is concise Markdown and cites "
        "supporting records with evidence IDs."
    ),
    response_model=ResearchAskResponse,
    responses={
        502: {
            "model": APIErrorResponse,
            "description": "The CoreWeave inference service failed to answer the question.",
        },
        503: {
            "model": APIErrorResponse,
            "description": "The CoreWeave API key is not configured.",
        },
    },
)
async def ask_research(request: ResearchAskRequest):
    try:
        answer = await ResearchLLM().answer(request.question, request.research)
        return {"answer": answer, "stateless": True}
    except ScrapeAtlasError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"message": str(exc), **exc.details}) from exc
