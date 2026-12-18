from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from app.config import get_settings
from app.routes.research import router

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Stateless research assistant powered by ScrapeAtlas Reddit and Product Hunt APIs "
        "and CoreWeave OpenAI-compatible inference. Returns structured JSON and an HTML report."
    ),
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)
app.include_router(router)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home():
    return """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MachinaOne Research Assistant</title><style>
body{font:16px system-ui;background:#f8fafc;color:#172033;margin:0;padding:40px}
main{max-width:760px;margin:auto;background:white;border:1px solid #e2e8f0;border-radius:18px;padding:32px}
a{color:#2563eb}code{background:#f1f5f9;padding:3px 6px;border-radius:5px}
</style></head><body><main><h1>MachinaOne Research Assistant</h1>
<p>Research public Reddit discussions and Product Hunt products using ScrapeAtlas, then analyze them with CoreWeave inference.</p>
<p><a href="/docs">Open API documentation</a> · <a href="/openapi.json">OpenAPI schema</a></p>
<p>POST <code>/research/create</code> to create a report. POST <code>/research/ask</code> to ask a question against a report you provide.</p>
</main></body></html>"""

@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name, "storage": "stateless"}
