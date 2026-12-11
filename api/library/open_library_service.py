"""External Open Library API service for MyLibrary."""

import os
import requests

from django.core.cache import cache


OPEN_LIBRARY_URL = "https://openlibrary.org/search.json"


def transform_book(raw_book):
    """Transform an Open Library record into local book data."""

    key = raw_book.get("key") or ""
    open_library_id = key.split("/")[-1]

    authors = raw_book.get("author_name") or []
    author = ", ".join(authors) if authors else "Unknown"

    return {
        "open_library_id": open_library_id,
        "title": (raw_book.get("title") or "Untitled")[:500],
        "author": author,
        "first_publish_year": raw_book.get("first_publish_year"),
        "edition_count": raw_book.get("edition_count") or 0,
        "detail_url": (
            f"https://openlibrary.org/works/{open_library_id}"
        ),
    }


def search_open_library(query, limit=10):
    """Search Open Library and return transformed book records."""

    cache_key = f"open_library:{query}:{limit}"
    cached_books = cache.get(cache_key)

    if cached_books is not None:
        return cached_books

    params = {
        "q": query,
        "limit": limit,
        "fields": (
            "key,title,author_name,"
            "first_publish_year,edition_count"
        ),
    }

    contact = os.environ.get("OPEN_LIBRARY_CONTACT", "")

    headers = {
        "User-Agent": (
            f"MyLibrary/1.0 ({contact})"
            if contact else "MyLibrary/1.0"
        ),
        "Accept": "application/json",
    }

    response = requests.get(
        OPEN_LIBRARY_URL,
        params=params,
        headers=headers,
        timeout=20,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Invalid Open Library response.")

    raw_books = data.get("docs")

    if not isinstance(raw_books, list):
        raise ValueError("Invalid Open Library book data.")

    books = []

    for raw_book in raw_books:
        if not isinstance(raw_book, dict):
            continue

        if not raw_book.get("key"):
            continue

        book = transform_book(raw_book)
        books.append(book)

    cache.set(cache_key, books, timeout=60)

    return books