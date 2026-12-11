"""Automated backend tests for MyLibrary."""

import json
from unittest.mock import patch

import pytest
import requests

from django.core.cache import cache

from library.models import Book, ReadingRecord
from library.open_library_service import transform_book


pytestmark = pytest.mark.django_db


# ==================================================
# TEST FIXTURES
# ==================================================


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def raw_book():
    return {
        "key": "/works/OL27482W",
        "title": "The Hobbit",
        "author_name": ["J.R.R. Tolkien"],
        "first_publish_year": 1937,
        "edition_count": 483,
    }


@pytest.fixture
def sample_book():
    return Book.objects.create(
        open_library_id="OL27482W",
        title="The Hobbit",
        author="J.R.R. Tolkien",
        first_publish_year=1937,
        edition_count=483,
        detail_url="https://openlibrary.org/works/OL27482W",
    )


@pytest.fixture
def reading_data(sample_book):
    return {
        "book_open_library_id": sample_book.open_library_id,
        "status": "reading",
        "rating": 0,
        "date_started": "2026-12-11",
        "notes": "Initial reading notes.",
    }


# ==================================================
# DATA TRANSFORMATION TESTS
# ==================================================


class TestTransformation:

    def test_transform_book(self, raw_book):
        result = transform_book(raw_book)

        assert result["open_library_id"] == "OL27482W"
        assert result["title"] == "The Hobbit"
        assert result["author"] == "J.R.R. Tolkien"
        assert result["first_publish_year"] == 1937
        assert result["edition_count"] == 483

        assert result["detail_url"] == (
            "https://openlibrary.org/works/OL27482W"
        )

    def test_multiple_authors(self, raw_book):
        raw_book["author_name"] = [
            "Author One",
            "Author Two",
        ]

        result = transform_book(raw_book)

        assert result["author"] == "Author One, Author Two"

    def test_missing_optional_fields(self):
        result = transform_book({
            "key": "/works/OL123W",
            "title": "Test Book",
        })

        assert result["author"] == "Unknown"
        assert result["first_publish_year"] is None
        assert result["edition_count"] == 0


# ==================================================
# BOOK ENDPOINT TESTS
# ==================================================


class TestBookEndpoints:

    def test_empty_library(self, client):
        response = client.get("/api/books/")

        assert response.status_code == 200
        assert response.json()["books"] == []

    def test_list_books(self, client, sample_book):
        response = client.get("/api/books/")

        assert response.status_code == 200
        assert len(response.json()["books"]) == 1
        assert response.json()["books"][0]["title"] == "The Hobbit"

    def test_book_detail(self, client, sample_book):
        response = client.get(
            f"/api/books/{sample_book.pk}/"
        )

        assert response.status_code == 200

        assert response.json()["book"]["title"] == (
            "The Hobbit"
        )

    def test_missing_book(self, client):
        response = client.get("/api/books/99999/")

        assert response.status_code == 404

    @patch("library.open_library_service.requests.get")
    def test_live_search(self, mock_get, client, raw_book):

        mock_get.return_value.json.return_value = {
            "docs": [raw_book]
        }

        response = client.get(
            "/api/books/search/?q=tolkien&limit=5"
        )

        assert response.status_code == 200

        data = response.json()

        assert data["count"] == 1

        assert data["books"][0]["open_library_id"] == (
            "OL27482W"
        )

        assert data["books"][0]["author"] == (
            "J.R.R. Tolkien"
        )

        assert Book.objects.count() == 0

        mock_get.assert_called_once()

    def test_missing_search_query(self, client):
        response = client.get("/api/books/search/")

        assert response.status_code == 400

    @pytest.mark.parametrize(
        "limit",
        ["abc", "0", "21"],
    )
    def test_invalid_search_limit(self, client, limit):
        response = client.get(
            f"/api/books/search/?q=tolkien&limit={limit}"
        )

        assert response.status_code == 400


# ==================================================
# IMPORT ENDPOINT TESTS
# ==================================================


class TestBookImport:

    @patch("library.open_library_service.requests.get")
    def test_import_creates_books(
        self, mock_get, client, raw_book
    ):
        mock_get.return_value.json.return_value = {
            "docs": [raw_book]
        }

        response = client.post(
            "/api/books/import/",
            data=json.dumps({
                "q": "tolkien",
                "limit": 5,
            }),
            content_type="application/json",
        )

        assert response.status_code == 200
        assert response.json()["created"] == 1
        assert response.json()["existing"] == 0
        assert Book.objects.count() == 1

        book = Book.objects.get(
            open_library_id="OL27482W"
        )

        assert book.title == "The Hobbit"

    @patch("library.open_library_service.requests.get")
    def test_import_prevents_duplicates(
        self, mock_get, client, raw_book
    ):
        mock_get.return_value.json.return_value = {
            "docs": [raw_book]
        }

        body = json.dumps({
            "q": "tolkien",
            "limit": 5,
        })

        first = client.post(
            "/api/books/import/",
            data=body,
            content_type="application/json",
        )

        # Force the second import to fetch the data again.
        cache.clear()

        second = client.post(
            "/api/books/import/",
            data=body,
            content_type="application/json",
        )

        assert first.status_code == 200
        assert first.json()["created"] == 1

        assert second.status_code == 200
        assert second.json()["created"] == 0
        assert second.json()["existing"] == 1

        assert Book.objects.count() == 1
        assert mock_get.call_count == 2

    def test_import_missing_query(self, client):
        response = client.post(
            "/api/books/import/",
            data=json.dumps({}),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert Book.objects.count() == 0

    def test_import_rejects_get(self, client):
        response = client.get("/api/books/import/")

        assert response.status_code == 405


# ==================================================
# READING RECORD CRUD TESTS
# ==================================================


class TestReadingCRUD:

    def test_complete_reading_lifecycle(
        self, client, reading_data
    ):

        # CREATE
        response = client.post(
            "/api/reading/",
            data=json.dumps(reading_data),
            content_type="application/json",
        )

        assert response.status_code == 201

        record_id = response.json()["record"]["id"]

        assert ReadingRecord.objects.count() == 1

        # LIST
        response = client.get("/api/reading/")

        assert response.status_code == 200
        assert len(response.json()["records"]) == 1

        # READ
        response = client.get(
            f"/api/reading/{record_id}/"
        )

        assert response.status_code == 200

        assert response.json()["record"]["status"] == (
            "reading"
        )

        # UPDATE
        response = client.patch(
            f"/api/reading/{record_id}/",
            data=json.dumps({
                "status": "completed",
                "rating": 5,
                "date_finished": "2026-12-11",
                "notes": "Excellent book.",
            }),
            content_type="application/json",
        )

        assert response.status_code == 200

        # VERIFY UPDATE
        response = client.get(
            f"/api/reading/{record_id}/"
        )

        assert response.status_code == 200

        record = response.json()["record"]

        assert record["status"] == "completed"
        assert record["rating"] == 5
        assert record["notes"] == "Excellent book."
        assert record["date_finished"] == "2026-12-11"

        assert record["book_open_library_id"] == (
            reading_data["book_open_library_id"]
        )

        # DELETE
        response = client.delete(
            f"/api/reading/{record_id}/"
        )

        assert response.status_code == 204
        assert ReadingRecord.objects.count() == 0

        # VERIFY DELETION
        response = client.get(
            f"/api/reading/{record_id}/"
        )

        assert response.status_code == 404

    def test_empty_reading_list(self, client):
        response = client.get("/api/reading/")

        assert response.status_code == 200
        assert response.json()["records"] == []


# ==================================================
# VALIDATION TESTS
# ==================================================


class TestValidation:

    def test_missing_required_field(self, client):
        response = client.post(
            "/api/reading/",
            data=json.dumps({"status": "reading"}),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert "book_open_library_id" in response.json()["error"]

    @pytest.mark.parametrize(
        "changes",
        [
            {"book_open_library_id": "fake123"},
            {"status": "invalid"},
            {"rating": 10},
            {"rating": -1},
            {"rating": "five"},
            {"date_started": "invalid-date"},
            {"notes": 123},
        ],
    )
    def test_invalid_reading_data(
        self, client, reading_data, changes
    ):
        reading_data.update(changes)

        response = client.post(
            "/api/reading/",
            data=json.dumps(reading_data),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert "error" in response.json()
        assert ReadingRecord.objects.count() == 0

    def test_invalid_json(self, client):
        response = client.post(
            "/api/reading/",
            data="{invalid json}",
            content_type="application/json",
        )

        assert response.status_code == 400

    def test_invalid_patch(self, client, reading_data):

        created = client.post(
            "/api/reading/",
            data=json.dumps(reading_data),
            content_type="application/json",
        )

        assert created.status_code == 201

        record_id = created.json()["record"]["id"]

        response = client.patch(
            f"/api/reading/{record_id}/",
            data=json.dumps({"rating": 99}),
            content_type="application/json",
        )

        assert response.status_code == 400

        record = ReadingRecord.objects.get(pk=record_id)

        assert record.rating == 0

    def test_missing_reading_record(self, client):
        response = client.get("/api/reading/99999/")

        assert response.status_code == 404

    def test_update_missing_record(self, client):
        response = client.patch(
            "/api/reading/99999/",
            data=json.dumps({"rating": 5}),
            content_type="application/json",
        )

        assert response.status_code == 404

    def test_delete_missing_record(self, client):
        response = client.delete("/api/reading/99999/")

        assert response.status_code == 404


# ==================================================
# EXTERNAL API FAILURE TESTS
# ==================================================


class TestExternalAPIErrors:

    @pytest.mark.parametrize(
        "exception",
        [
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ],
    )
    @patch("library.open_library_service.requests.get")
    def test_search_failure(
        self, mock_get, client, exception
    ):
        mock_get.side_effect = exception(
            "Open Library unavailable"
        )

        response = client.get(
            "/api/books/search/?q=tolkien"
        )

        assert response.status_code == 503
        assert "error" in response.json()

    @pytest.mark.parametrize(
        "exception",
        [
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ],
    )
    @patch("library.open_library_service.requests.get")
    def test_import_failure(
        self, mock_get, client, exception
    ):
        mock_get.side_effect = exception(
            "Open Library unavailable"
        )

        response = client.post(
            "/api/books/import/",
            data=json.dumps({"q": "tolkien"}),
            content_type="application/json",
        )

        assert response.status_code == 503
        assert Book.objects.count() == 0

    @patch("library.open_library_service.requests.get")
    def test_invalid_external_response(
        self, mock_get, client
    ):
        mock_get.return_value.json.return_value = {
            "invalid": "response"
        }

        response = client.get(
            "/api/books/search/?q=tolkien"
        )

        assert response.status_code == 503