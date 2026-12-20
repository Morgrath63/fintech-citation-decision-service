"""Collect, deduplicate, and archive citations for a research note."""

from __future__ import annotations

import base64
import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An envelope-level response from Infrai that the caller should handle."""

    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class Citation:
    title: str
    url: str
    source: str
    relevance: float


def dedupe_citations(citations: list[Citation]) -> list[Citation]:
    """Keep the highest-scoring citation for each canonical URL."""
    chosen: dict[str, Citation] = {}
    for citation in citations:
        current = chosen.get(citation.url)
        if current is None or citation.relevance > current.relevance:
            chosen[citation.url] = citation
    return sorted(chosen.values(), key=lambda item: (-item.relevance, item.url))


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc", api_key: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(4):
            retry_after = 2**attempt
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError:
                if attempt == 3:
                    raise
                time.sleep(retry_after)
                continue
            if status == 429 and attempt < 3:
                time.sleep(retry_after)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def search(self, query: str, max_results: int = 5) -> list[dict[str, Any]]:
        data = self._request(
            "POST",
            "/v1/web/search",
            {"query": query, "max_results": max_results, "include_domains": [], "exclude_domains": []},
        )["data"]
        return data["results"]

    def scrape(self, url: str) -> dict[str, Any]:
        return self._request("POST", "/v1/web/scrape", {"url": url, "format": "markdown"})["data"]

    def archive(self, bucket: str, key: str, document: dict[str, Any]) -> dict[str, Any]:
        data_base64 = base64.b64encode(json.dumps(document, sort_keys=True).encode("utf-8")).decode("ascii")
        return self._request("PUT", f"/v1/storage/object/put/{bucket}/{key}", {"data_base64": data_base64})


def collect_note(client: InfraiClient, topic: str, bucket: str = "research-notes") -> dict[str, Any]:
    """Run one observable workflow and return the audit record."""
    results = client.search(topic)
    citations = dedupe_citations(
        [Citation(item["title"], item["url"], item.get("source", "web"), float(item.get("relevance", 0))) for item in results]
    )
    decision = "review" if any(c.relevance < 0.6 for c in citations) else "publish"
    record = {"id": str(uuid.uuid4()), "topic": topic, "citations": [c.__dict__ for c in citations], "decision": decision, "notification": {"event": "citation_collected", "auditable": True}}
    client.archive(bucket, f"{record['id']}.json", record)
    return record
