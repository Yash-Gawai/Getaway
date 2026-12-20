"""HTTP API for the Android app. The app never holds third-party keys."""
from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import data_loader
from app.engine.search import search
from app.models import SearchResponse, TripRequest
from app.providers.serpapi import SerpApiClient, SerpApiFares, SerpApiHotels

app = FastAPI(title="Getaway API", version="0.1.0")
# The v7 prototype calls this over Wi-Fi: appassets.androidplatform.net is the APK WebView, 8765 the local preview server.
# Narrow on purpose, so other web pages can't spend the search quota.
app.add_middleware(CORSMiddleware, allow_origins=["http://appassets.androidplatform.net", "http://localhost:8765"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@lru_cache
def _deps():
    client = SerpApiClient()
    return data_loader.load(), SerpApiFares(client), SerpApiHotels(client)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/v1/search", response_model=SearchResponse)
def search_trips(req: TripRequest) -> SearchResponse:
    data, fares, hotels = _deps()
    return search(req, data, fares, hotels)
