"""Automated client tests for MyLibrary."""

from unittest.mock import patch

import pytest
import requests

import api_client
import main


SAMPLE_BOOK = {
    "id": 1,
    "open_library_id": "OL27482W",
    "title": "The Hobbit",
    "author": "J.R.R. Tolkien",
    "first_publish_year": 1937,
    "edition_count": 483,
    "detail_url": "https://openlibrary.org/works/OL27482W",
}

SAMPLE_RECORD = {
    "id": 1,
    "book_open_library_id": "OL27482W",
    "status": "reading",
    "rating": 0,
    "date_started": "2026-12-11",
    "date_finished": "",
    "notes": "Test reading record.",
}


# ==================================================
# API CLIENT TESTS
# ==================================================


class TestAPIClient:

    @patch("api_client.requests.get")
    def test_get_books(self, mock_get):
        mock_get.return_value.json.return_value = {
            "books": [SAMPLE_BOOK]
        }

        assert api_client.get_books() == [SAMPLE_BOOK]

    @patch("api_client.requests.get")
    def test_get_book(self, mock_get):
        mock_get.return_value.json.return_value = {
            "book": SAMPLE_BOOK
        }

        assert api_client.get_book(1) == SAMPLE_BOOK

    @patch("api_client.requests.get")
    def test_search_books(self, mock_get):
        mock_get.return_value.json.return_value = {
            "books": [SAMPLE_BOOK]
        }

        result = api_client.search_books("tolkien", 5)

        assert result == [SAMPLE_BOOK]

        mock_get.assert_called_once_with(
            f"{api_client.API_BASE_URL}/books/search/",
            params={"q": "tolkien", "limit": 5},
            timeout=30,
        )

    @patch("api_client.requests.post")
    def test_import_books(self, mock_post):
        mock_post.return_value.json.return_value = {
            "created": 1,
            "existing": 0,
        }

        result = api_client.import_books("tolkien", 5)

        assert result["created"] == 1
        assert result["existing"] == 0

    @patch("api_client.requests.get")
    def test_get_reading_records(self, mock_get):
        mock_get.return_value.json.return_value = {
            "records": [SAMPLE_RECORD]
        }

        result = api_client.get_reading_records()

        assert result == [SAMPLE_RECORD]

    @patch("api_client.requests.get")
    def test_get_reading_record(self, mock_get):
        mock_get.return_value.json.return_value = {
            "record": SAMPLE_RECORD
        }

        result = api_client.get_reading_record(1)

        assert result == SAMPLE_RECORD

    @patch("api_client.requests.post")
    def test_create_reading_record(self, mock_post):
        mock_post.return_value.json.return_value = {
            "record": SAMPLE_RECORD
        }

        data = {
            "book_open_library_id": "OL27482W",
            "status": "reading",
        }

        result = api_client.create_reading_record(data)

        assert result == SAMPLE_RECORD

        mock_post.assert_called_once_with(
            f"{api_client.API_BASE_URL}/reading/",
            json=data,
            timeout=5,
        )

    @patch("api_client.requests.patch")
    def test_update_reading_record(self, mock_patch):
        updated = {
            **SAMPLE_RECORD,
            "status": "completed",
            "rating": 5,
        }

        mock_patch.return_value.json.return_value = {
            "record": updated
        }

        result = api_client.update_reading_record(
            1,
            {"status": "completed", "rating": 5},
        )

        assert result["status"] == "completed"
        assert result["rating"] == 5

    @patch("api_client.requests.delete")
    def test_delete_reading_record(self, mock_delete):
        mock_delete.return_value.status_code = 204

        assert api_client.delete_reading_record(1) is True

        mock_delete.assert_called_once_with(
            f"{api_client.API_BASE_URL}/reading/1/",
            timeout=5,
        )


# ==================================================
# CLI COMMAND TESTS
# ==================================================


class TestCLI:

    def test_help_command(self, capsys):
        main.run(["help"])

        output = capsys.readouterr().out

        assert "MyLibrary" in output
        assert "reading-create" in output
        assert "reading-update" in output
        assert "reading-delete" in output

    @patch("main.get_books", return_value=[SAMPLE_BOOK])
    def test_books_command(self, mock_books, capsys):
        main.run(["books"])

        output = capsys.readouterr().out

        assert "The Hobbit" in output
        assert "J.R.R. Tolkien" in output

    @patch("main.get_books", return_value=[])
    def test_empty_library(self, mock_books, capsys):
        main.run(["books"])

        assert "No books found" in capsys.readouterr().out

    @patch("main.get_book", return_value=SAMPLE_BOOK)
    def test_book_command(self, mock_book, capsys):
        main.run(["book", "1"])

        mock_book.assert_called_once_with(1)

        assert "The Hobbit" in capsys.readouterr().out

    @patch("main.search_books", return_value=[SAMPLE_BOOK])
    def test_search_command(self, mock_search, capsys):
        main.run(["search", "tolkien", "--limit", "5"])

        mock_search.assert_called_once_with("tolkien", 5)

        assert "The Hobbit" in capsys.readouterr().out

    @patch(
        "main.import_books",
        return_value={"created": 1, "existing": 0},
    )
    def test_import_command(self, mock_import, capsys):
        main.run(["import", "tolkien"])

        output = capsys.readouterr().out

        assert "Import completed successfully" in output

    @patch(
        "main.get_reading_records",
        return_value=[SAMPLE_RECORD],
    )
    def test_reading_command(self, mock_records, capsys):
        main.run(["reading"])

        assert "OL27482W" in capsys.readouterr().out

    @patch("main.get_reading_records", return_value=[])
    def test_empty_reading_list(self, mock_records, capsys):
        main.run(["reading"])

        output = capsys.readouterr().out

        assert "No reading records found" in output

    @patch(
        "main.get_reading_record",
        return_value=SAMPLE_RECORD,
    )
    def test_reading_view(self, mock_record, capsys):
        main.run(["reading-view", "1"])

        mock_record.assert_called_once_with(1)

        assert "OL27482W" in capsys.readouterr().out

    @patch("main.get_books", return_value=[SAMPLE_BOOK])
    @patch(
        "main.create_reading_record",
        return_value=SAMPLE_RECORD,
    )
    def test_reading_create(
        self, mock_create, mock_books, capsys
    ):
        inputs = [
            "OL27482W",
            "reading",
            "0",
            "2026-12-11",
            "",
            "Test reading record.",
        ]

        with patch("builtins.input", side_effect=inputs):
            main.run(["reading-create"])

        mock_create.assert_called_once_with({
            "book_open_library_id": "OL27482W",
            "status": "reading",
            "rating": 0,
            "date_started": "2026-12-11",
            "date_finished": "",
            "notes": "Test reading record.",
        })

        assert (
            "successfully created"
            in capsys.readouterr().out
        )

    @patch(
        "main.get_reading_record",
        return_value=SAMPLE_RECORD,
    )
    @patch(
        "main.update_reading_record",
        return_value={
            **SAMPLE_RECORD,
            "status": "completed",
            "rating": 5,
        },
    )
    def test_reading_update(
        self, mock_update, mock_record, capsys
    ):
        inputs = [
            "completed",
            "5",
            "",
            "",
            "",
        ]

        with patch("builtins.input", side_effect=inputs):
            main.run(["reading-update", "1"])

        mock_update.assert_called_once_with(
            1,
            {"status": "completed", "rating": 5},
        )

        assert (
            "successfully updated"
            in capsys.readouterr().out
        )

    @patch(
        "main.get_reading_record",
        return_value=SAMPLE_RECORD,
    )
    @patch("main.delete_reading_record", return_value=True)
    def test_reading_delete(
        self, mock_delete, mock_record, capsys
    ):
        with patch("builtins.input", return_value="y"):
            main.run(["reading-delete", "1"])

        mock_delete.assert_called_once_with(1)

        assert (
            "successfully deleted"
            in capsys.readouterr().out
        )

    @patch(
        "main.get_reading_record",
        return_value=SAMPLE_RECORD,
    )
    @patch("main.delete_reading_record")
    def test_cancel_deletion(
        self, mock_delete, mock_record, capsys
    ):
        with patch("builtins.input", return_value="n"):
            main.run(["reading-delete", "1"])

        mock_delete.assert_not_called()

        assert "Deletion cancelled" in capsys.readouterr().out


# ==================================================
# ERROR HANDLING TESTS
# ==================================================


class TestErrors:

    def test_invalid_search_limit(self, capsys):
        main.run(["search", "tolkien", "--limit", "100"])

        output = capsys.readouterr().out

        assert "Limit must be between 1 and 20" in output

    def test_empty_search_query(self, capsys):
        main.run(["search", ""])

        assert (
            "A search query is required"
            in capsys.readouterr().out
        )

    @pytest.mark.parametrize("rating", ["abc", "-1", "10"])
    def test_invalid_rating(self, rating):
        with pytest.raises(ValueError):
            main.parse_rating(rating)

    @patch(
        "main.get_books",
        side_effect=requests.exceptions.ConnectionError,
    )
    def test_connection_error(self, mock_books, capsys):
        main.run(["books"])

        output = capsys.readouterr().out

        assert "Could not connect" in output
        assert "Traceback" not in output

    @patch(
        "main.get_books",
        side_effect=requests.exceptions.Timeout,
    )
    def test_timeout(self, mock_books, capsys):
        main.run(["books"])

        output = capsys.readouterr().out

        assert "timed out" in output
        assert "Traceback" not in output

    @patch("main.get_reading_record")
    def test_missing_record(self, mock_record, capsys):
        response = requests.Response()
        response.status_code = 404
        response._content = (
            b'{"error":"Reading record not found."}'
        )

        mock_record.side_effect = (
            requests.exceptions.HTTPError(
                response=response
            )
        )

        main.run(["reading-view", "99999"])

        output = capsys.readouterr().out

        assert "Reading record not found" in output
        assert "Traceback" not in output