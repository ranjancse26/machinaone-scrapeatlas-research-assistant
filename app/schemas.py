from typing import Literal, Any
from pydantic import BaseModel, Field, HttpUrl

class ResearchRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=200, examples=["AI agent frameworks"])
    sources: list[Literal["reddit", "producthunt"]] = Field(default=["reddit", "producthunt"], min_length=1)
    max_results_per_source: int = Field(default=15, ge=1, le=20)
    reddit_time_window: Literal["day", "week", "month", "year", "all"] = "month"
    reddit_sort: Literal["relevance", "new", "top"] = "relevance"
    producthunt_type: Literal["all", "products", "launches", "discussions"] = "all"
    include_raw_data: bool = False

class ResearchItem(BaseModel):
    source: str
    item_type: str = "unknown"
    title: str = ""
    text: str = ""
    url: str | None = None
    author: str | None = None
    published_at: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] | None = None

class ResearchAskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000,
        description="Question to answer using only the supplied research context.",
        examples=["What are the three most common developer pain points?"])
    research: dict[str, Any] = Field(
        description="Report from /research/create or a saved subset containing topic, analysis, and items. Reports are not stored.",
        json_schema_extra={"properties": {
            "topic": {"type": "string", "description": "Research topic."},
            "analysis": {"type": "object", "description": "Report analysis, including summary, findings, themes, pain points, opportunities, products, limitations, and next questions.", "properties": {
                "executive_summary": {"type": "string"},
                "key_findings": {"type": "array", "items": {"type": "object", "properties": {"finding": {"type": "string"}, "evidence_ids": {"type": "array", "items": {"type": "string"}}, "confidence": {"type": "string", "enum": ["high", "medium", "low"]}}}},
                "themes": {"type": "array", "items": {"type": "object", "properties": {"theme": {"type": "string"}, "description": {"type": "string"}, "evidence_ids": {"type": "array", "items": {"type": "string"}}}}},
                "pain_points": {"type": "array", "items": {"type": "object", "properties": {"pain_point": {"type": "string"}, "evidence_ids": {"type": "array", "items": {"type": "string"}}}}},
                "opportunities": {"type": "array", "items": {"type": "object", "properties": {"opportunity": {"type": "string"}, "rationale": {"type": "string"}, "evidence_ids": {"type": "array", "items": {"type": "string"}}}}},
                "products": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}, "description": {"type": "string"}, "url": {"type": "string", "nullable": True}, "evidence_ids": {"type": "array", "items": {"type": "string"}}}}},
                "limitations": {"type": "array", "items": {"type": "string"}}, "recommended_next_questions": {"type": "array", "items": {"type": "string"}},
            }, "additionalProperties": True},
            "items": {"type": "array", "description": "Normalized source records.", "items": {"type": "object", "properties": {"source": {"type": "string", "enum": ["reddit", "producthunt"]}, "item_type": {"type": "string"}, "title": {"type": "string"}, "text": {"type": "string"}, "url": {"type": "string", "nullable": True, "format": "uri"}, "author": {"type": "string", "nullable": True}, "published_at": {"type": "string", "nullable": True}, "metrics": {"type": "object", "additionalProperties": True}}}},
        }, "examples": [{"topic": "AI agent frameworks developer challenges", "analysis": {"executive_summary": "Developers report integration challenges.", "key_findings": [{"finding": "Integration complexity is recurring.", "evidence_ids": ["S1"], "confidence": "medium"}], "themes": [], "pain_points": [], "opportunities": [], "products": [], "limitations": [], "recommended_next_questions": []}, "items": [{"source": "reddit", "item_type": "post", "title": "Framework integration challenges", "text": "Supporting source excerpt.", "url": "https://www.reddit.com/r/example/comments/123/", "author": "example_user", "published_at": "2026-01-15T12:00:00Z", "metrics": {"score": 12}}]}]},
    )


class ResearchAskResponse(BaseModel):
    answer: str = Field(description="Concise Markdown answer grounded in the supplied report.", examples=["Integration complexity is a recurring pain point [S1]."])
    stateless: bool = Field(description="Always true; reports are not stored.", examples=[True])


class APIErrorDetail(BaseModel):
    message: str = Field(description="Human-readable error description.")
    model_config = {"extra": "allow"}


class APIErrorResponse(BaseModel):
    detail: APIErrorDetail

class ResearchResponse(BaseModel):
    research_id: str
    topic: str
    status: str
    generated_at: str
    sources: dict[str, Any]
    item_count: int
    analysis: dict[str, Any]
    items: list[ResearchItem]
    report_html: str
