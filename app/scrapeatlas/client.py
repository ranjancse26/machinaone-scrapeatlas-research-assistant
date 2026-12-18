import httpx
from app.config import get_settings

class ScrapeAtlasError(Exception):
    def __init__(self, message: str, *, status_code: int = 502, details=None):
        super().__init__(message)
        self.status_code = status_code
        self.details = details or {}

class ScrapeAtlasClient:
    def __init__(self):
        self.settings = get_settings()
        if not self.settings.scrapeatlas_api_key:
            raise ScrapeAtlasError("SCRAPEATLAS_API_KEY is not configured", status_code=503)

    async def _request(self, method: str, path: str, *, params=None, json_body=None):
        headers = {"x-api-key": self.settings.scrapeatlas_api_key}
        timeout = httpx.Timeout(self.settings.scrapeatlas_timeout_seconds, connect=15.0)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method, self.settings.scrapeatlas_base_url.rstrip("/") + path,
                    headers=headers, params=params, json=json_body
                )
        except httpx.TimeoutException as exc:
            raise ScrapeAtlasError("ScrapeAtlas request timed out", status_code=504) from exc
        except httpx.HTTPError as exc:
            raise ScrapeAtlasError(f"ScrapeAtlas connection error: {exc}", status_code=502) from exc

        try:
            payload = response.json()
        except ValueError:
            payload = {"message": response.text[:1000]}

        if response.status_code >= 400:
            # Pass through a useful but bounded error summary; never expose request headers.
            raise ScrapeAtlasError(
                f"ScrapeAtlas returned HTTP {response.status_code}",
                status_code=502 if response.status_code >= 500 else 424,
                details={"upstream_status": response.status_code, "response": payload}
            )
        status = str(payload.get("status", "")).lower() if isinstance(payload, dict) else ""
        if status in {"failed", "challenged"}:
            raise ScrapeAtlasError(
                f"ScrapeAtlas retrieval status: {status}",
                status_code=502,
                details={"request_id": payload.get("requestId"), "status": status,
                         "failure": payload.get("failure"), "coverage": payload.get("coverage")}
            )
        return payload

    async def reddit_search(self, query: str, max_posts: int, sort: str, time_window: str):
        # Official ScrapeAtlas Reddit Search Discussions contract.
        return await self._request(
            "POST", "/v1/search",
            json_body={
                "query": query,
                "subreddits": [],
                "sort": sort,
                "timeWindow": time_window,
                "maxPosts": min(max_posts, 50)
            }
        )

    async def producthunt_search(self, query: str, result_type: str, limit: int):
        # Official ScrapeAtlas Product Hunt Search contract.
        params = {"query": query, "type": result_type, "limit": min(limit, 20)}
        return await self._request("GET", "/v1/producthunt/search", params=params)
