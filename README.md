# MachinaOne Research Assistant MVP

## Introduction

MachinaOne Research Assistant is an API-first service for turning a research topic into an evidence-grounded report about public conversations and product activity. A client can request data from Reddit, Product Hunt, or both, then receive a structured analysis and a ready-to-view HTML report. The service is built for applications and workflows that need research results in a consistent format rather than a manually assembled collection of search results.

For each research request, MachinaOne retrieves source records through **ScrapeAtlas's REST APIs**, converts the provider-specific payloads into a common item format, and analyzes the resulting evidence with **CoreWeave-hosted W&B Inference** through its OpenAI-compatible API. The report can include an executive summary, key findings, themes, pain points, opportunities, products, limitations, and recommended follow-up questions. Findings are tied to evidence IDs so that consumers can trace analysis back to the records and source URLs that support it.

The service exposes two main workflows:

- **Create a report:** `POST /research/create` accepts a topic and source options, then returns report metadata, per-source status and coverage, normalized records, analysis, and a self-contained `report_html` document.
- **Ask a follow-up:** `POST /research/ask` answers a question using a report supplied by the client. This lets an application add conversational exploration without having to re-run data collection for every question.

MachinaOne is **stateless**: it does not keep reports or conversation history in a database. The client is responsible for saving the report JSON and sending the relevant `topic`, `analysis`, and `items` back with follow-up questions. This keeps the API simple to deploy and makes data ownership explicit. It also means a follow-up request cannot use a report that the client has not included in its request.

The service is intentionally bounded and evidence-focused. It analyzes records returned by the configured sources; it does not claim that those records represent an entire market or community. Partial source coverage is surfaced in the response, and unsupported claims should not be inferred from missing data. The current implementation requests a single Product Hunt page and caps each source request at 20 records.

There is no generic web scraping, browser automation, Scrapy, Playwright, or local database. ScrapeAtlas is responsible for source retrieval, while the inference service is responsible for synthesis; the assistant does not independently browse the web.

![MachinaOne research workflow from topic submission through data collection, normalization, analysis, and report generation](asset/Research-Assistant-Workflow.png)

## Architecture

1. `POST /research/create` receives a topic.
2. Reddit retrieval calls `POST https://api.scrapeatlas.com/v1/search`.
3. Product Hunt retrieval calls `GET https://api.scrapeatlas.com/v1/producthunt/search`.
4. Platform responses are normalized into a common research item schema.
5. CoreWeave/W&B Inference analyzes the bounded evidence set.
6. The API returns JSON plus an HTML report.
7. `POST /research/ask` accepts the report payload and a question. Since storage is stateless, the client sends the report back.

High-level component flow:

![High-level architecture showing the client, FastAPI service, ScrapeAtlas source searches, data normalization, LLM inference, and report generation](asset/High-Level-Architecture.png)

The diagram is conceptual; inbound API authentication is not currently implemented by this MVP.

## Requirements

- Python 3.12+
- ScrapeAtlas customer API key
- W&B Inference API key (CoreWeave-backed inference)
- A W&B team/project if required by your account for inference usage attribution

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Windows: copy .env.example .env
# Fill in SCRAPEATLAS_API_KEY and COREWEAVE_API_KEY.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000/docs.

## Create a research report

The Swagger UI exposes the request body and lets you execute a report-creation request interactively:

![Swagger UI request editor for POST /research/create](asset/Research-Create.png)

```bash
curl -X POST http://localhost:8000/research/create \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "AI agent frameworks developer challenges",
    "sources": ["reddit", "producthunt"],
    "max_results_per_source": 10,
    "reddit_time_window": "month",
    "reddit_sort": "relevance",
    "producthunt_type": "all",
    "include_raw_data": false
  }'
```

The response contains:
- `research_id`, `status`, `generated_at`
- per-source ScrapeAtlas request IDs and coverage metadata
- `analysis` with summary, findings, themes, pain points and opportunities
- `items` with normalized source records and source URLs
- `report_html` containing a complete HTML report

`status` is `partial` when a source reports partial coverage. An empty normalized result set is treated as an upstream/data-contract error rather than inventing an analysis.

Example report-creation request and response in Swagger UI:

![Example POST /research/create request and generated research report response](asset/Research-Create-Request.png)

## Ask a follow-up question

Send the returned `research` object (or a saved subset containing `topic`, `analysis`, and `items`) to:

```bash
curl -X POST http://localhost:8000/research/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the three most common developer pain points?",
    "research": {
      "topic": "AI agent frameworks developer challenges",
      "analysis": {},
      "items": []
    }
  }'
```

Replace the empty analysis/items with the values from `/research/create`.

Example follow-up request and answer in Swagger UI:

![Example POST /research/ask request and answer response](asset/Research-Create-Response.png)

## Environment variables

| Variable | Purpose |
|---|---|
| `SCRAPEATLAS_API_KEY` | ScrapeAtlas `x-api-key` |
| `SCRAPEATLAS_BASE_URL` | Defaults to `https://api.scrapeatlas.com` |
| `COREWEAVE_API_KEY` | W&B Inference API key |
| `COREWEAVE_BASE_URL` | Defaults to `https://api.inference.wandb.ai/v1` |
| `COREWEAVE_MODEL` | Defaults to `meta-llama/Llama-3.1-8B-Instruct` |
| `COREWEAVE_PROJECT` | Optional `team/project` usage attribution header |
| `SCRAPEATLAS_TIMEOUT_SECONDS` | ScrapeAtlas request timeout |
| `LLM_TIMEOUT_SECONDS` | Inference timeout |
| `CORS_ORIGINS` | Comma-separated origins; `*` for open development access |

## Deploy to Railway

1. Push this folder to a GitHub repository.
2. In Railway, create a new project and deploy from that repository.
3. Railway detects the included `Dockerfile`.
4. Add the environment variables from `.env.example` in Railway service Variables.
5. Set `SCRAPEATLAS_API_KEY`, `COREWEAVE_API_KEY`, and (where needed) `COREWEAVE_PROJECT`.
6. Generate a Railway public domain.
7. Verify `/health`, then open `/docs`.

The Docker command binds to Railway's injected `$PORT`. The Railway health check is `/health`.

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |
| GET | `/openapi.json` | OpenAPI 3.1 schema generated by FastAPI |
| POST | `/research/create` | Scrape + normalize + LLM analysis + HTML |
| POST | `/research/ask` | Stateless Q&A over client-supplied report |

## Error handling

- ScrapeAtlas HTTP failures, `failed` and `challenged` statuses are surfaced as API errors.
- `partial` results remain usable and their `coverage` metadata is preserved.
- ScrapeAtlas timeouts return HTTP 504.
- Missing API keys return HTTP 503.
- CoreWeave inference errors return HTTP 502.
- Source data is treated as untrusted input. The analysis prompt explicitly rejects embedded instructions and requires evidence IDs.
- Secrets are never returned in API responses.

## Important notes

- ScrapeAtlas request fields and endpoint paths are based on its published endpoint references. See links below.
- ScrapeAtlas may return partial results, hidden metrics, null fields or upstream challenges. The normalizer deliberately tolerates missing fields.
- ScrapeAtlas's Product Hunt search supports up to 20 records per page; this MVP requests one page and does not yet follow cursors.
- Reddit's search endpoint accepts up to 50 posts; this MVP caps requests at 20 by default.
- Normalization is defensive because platform payloads can evolve. Before production billing, validate the normalized field mapping against live responses from your own ScrapeAtlas account.
- No persistent storage is used. Reports disappear from server memory after the response; clients must retain the JSON report if they want follow-up Q&A.

## Official API references

- [ScrapeAtlas Reddit search discussions](https://scrapeatlas.com/docs/platforms/reddit/search/)
- [ScrapeAtlas Product Hunt search](https://scrapeatlas.com/docs/platforms/producthunt/search/)
- [ScrapeAtlas API documentation](https://scrapeatlas.com/docs/)
- [W&B Inference / CoreWeave](https://wandb.ai/site/inference/)
