"""Functions for communicating with the MyLibrary Django API."""

import requests


API_BASE_URL = "http://localhost:8000/api"


def get_books():
    """Retrieve all imported books."""

    response = requests.get(
        f"{API_BASE_URL}/books/",
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["books"]


def get_book(book_id):
    """Retrieve an individual book."""

    response = requests.get(
        f"{API_BASE_URL}/books/{book_id}/",
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["book"]


def search_books(query, limit=10):
    """Search Open Library through the Django API."""

    response = requests.get(
        f"{API_BASE_URL}/books/search/",
        params={"q": query, "limit": limit},
        timeout=30,
    )

    response.raise_for_status()
    return response.json()["books"]


def import_books(query, limit=10):
    """Import books into the local database."""

    response = requests.post(
        f"{API_BASE_URL}/books/import/",
        json={"q": query, "limit": limit},
        timeout=30,
    )

    response.raise_for_status()
    return response.json()


def get_reading_records():
    """Retrieve all reading records."""

    response = requests.get(
        f"{API_BASE_URL}/reading/",
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["records"]


def get_reading_record(record_id):
    """Retrieve an individual reading record."""

    response = requests.get(
        f"{API_BASE_URL}/reading/{record_id}/",
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["record"]


def create_reading_record(data):
    """Create a reading record."""

    response = requests.post(
        f"{API_BASE_URL}/reading/",
        json=data,
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["record"]


def update_reading_record(record_id, data):
    """Update an existing reading record."""

    response = requests.patch(
        f"{API_BASE_URL}/reading/{record_id}/",
        json=data,
        timeout=5,
    )

    response.raise_for_status()
    return response.json()["record"]


def delete_reading_record(record_id):
    """Delete an existing reading record."""

    response = requests.delete(
        f"{API_BASE_URL}/reading/{record_id}/",
        timeout=5,
    )

    response.raise_for_status()
    return response.status_code == 204