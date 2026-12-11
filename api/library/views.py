"""Django API views for MyLibrary."""

import json
from datetime import date

import requests

from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Book, ReadingRecord
from .open_library_service import search_open_library


# ==================================================
# HELPER FUNCTIONS
# ==================================================


def error_response(message, status=400):
    """Return a descriptive JSON error response."""

    return JsonResponse(
        {"error": message},
        status=status,
    )


def parse_json_body(request):
    """Parse a JSON request body."""

    try:
        data = json.loads(request.body)

    except (ValueError, UnicodeDecodeError):
        return None, error_response("Invalid JSON request body.")

    if not isinstance(data, dict):
        return None, error_response(
            "Request body must be a JSON object."
        )

    return data, None


def validate_search(query, limit):
    """Validate a book search or import request."""

    if not isinstance(query, str) or not query.strip():
        return "A search query is required."

    if len(query) > 200:
        return "Search query must not exceed 200 characters."

    if type(limit) is not int or not 1 <= limit <= 20:
        return "Limit must be an integer between 1 and 20."

    return None


# ==================================================
# BOOK LIST AND DETAIL ENDPOINTS
# ==================================================


def book_list(request):
    """GET /api/books/ — list imported books."""

    if request.method != "GET":
        return error_response("Method not allowed.", 405)

    books = Book.objects.all().order_by("title")

    return JsonResponse({
        "books": [book.to_dict() for book in books]
    })


def book_detail(request, book_id):
    """GET /api/books/<id>/ — retrieve a single book."""

    if request.method != "GET":
        return error_response("Method not allowed.", 405)

    try:
        book = Book.objects.get(pk=book_id)

    except Book.DoesNotExist:
        return error_response("Book not found.", 404)

    return JsonResponse({
        "book": book.to_dict()
    })


# ==================================================
# LIVE OPEN LIBRARY SEARCH
# ==================================================


def book_search(request):
    """GET /api/books/search/ — search Open Library."""

    if request.method != "GET":
        return error_response("Method not allowed.", 405)

    query = request.GET.get("q", "")

    try:
        limit = int(request.GET.get("limit", 10))

    except (ValueError, TypeError):
        return error_response("Limit must be an integer.")

    validation_error = validate_search(query, limit)

    if validation_error:
        return error_response(validation_error)

    try:
        books = search_open_library(
            query=query.strip(),
            limit=limit,
        )

    except requests.exceptions.Timeout:
        return error_response(
            "Open Library request timed out.",
            503,
        )

    except requests.exceptions.ConnectionError:
        return error_response(
            "Could not connect to Open Library.",
            503,
        )

    except requests.exceptions.RequestException:
        return error_response(
            "Open Library API is currently unavailable.",
            503,
        )

    except ValueError:
        return error_response(
            "Open Library returned invalid data.",
            503,
        )

    return JsonResponse({
        "query": query,
        "count": len(books),
        "books": books,
    })


# ==================================================
# BOOK IMPORT ENDPOINT
# ==================================================


@csrf_exempt
def book_import(request):
    """POST /api/books/import/ — import external books."""

    if request.method != "POST":
        return error_response("Method not allowed.", 405)

    data, error = parse_json_body(request)

    if error is not None:
        return error

    query = data.get("q", "")
    limit = data.get("limit", 10)

    validation_error = validate_search(query, limit)

    if validation_error:
        return error_response(validation_error)

    try:
        books = search_open_library(
            query=query.strip(),
            limit=limit,
        )

    except requests.exceptions.Timeout:
        return error_response(
            "Open Library request timed out.",
            503,
        )

    except requests.exceptions.ConnectionError:
        return error_response(
            "Could not connect to Open Library.",
            503,
        )

    except requests.exceptions.RequestException:
        return error_response(
            "Open Library API is currently unavailable.",
            503,
        )

    except ValueError:
        return error_response(
            "Open Library returned invalid data.",
            503,
        )

    created_count = 0
    existing_count = 0

    for book_data in books:

        book, created = Book.objects.get_or_create(
            open_library_id=book_data["open_library_id"],
            defaults={
                "title": book_data["title"],
                "author": book_data["author"],
                "first_publish_year": (
                    book_data["first_publish_year"]
                ),
                "edition_count": book_data["edition_count"],
                "detail_url": book_data["detail_url"],
            },
        )

        if created:
            created_count += 1
        else:
            existing_count += 1

    return JsonResponse({
        "query": query,
        "created": created_count,
        "existing": existing_count,
    })


# ==================================================
# READING RECORD VALIDATION
# ==================================================


def validate_reading_record(data, creating=False):
    """Validate user-managed reading records."""

    allowed_fields = (
        "book_open_library_id",
        "status",
        "rating",
        "date_started",
        "date_finished",
        "notes",
    )

    for field in data:
        if field not in allowed_fields:
            return f"Unknown field: {field}"

    if creating and "book_open_library_id" not in data:
        return "Missing required field: book_open_library_id"

    if "book_open_library_id" in data:
        book_id = data["book_open_library_id"]

        if not isinstance(book_id, str) or not book_id.strip():
            return "A valid Open Library book ID is required."

        if not Book.objects.filter(
            open_library_id=book_id
        ).exists():
            return f"Book '{book_id}' does not exist."

    if "status" in data:

        valid_statuses = (
            "unread",
            "reading",
            "completed",
            "abandoned",
        )

        if data["status"] not in valid_statuses:
            return (
                "Status must be unread, reading, "
                "completed, or abandoned."
            )

    if "rating" in data:
        rating = data["rating"]

        if type(rating) is not int or not 0 <= rating <= 5:
            return "Rating must be an integer between 0 and 5."

    for field in ("date_started", "date_finished"):

        if field in data:
            value = data[field]

            if not isinstance(value, str):
                return f"{field} must be a string."

            if value:
                try:
                    parsed_date = date.fromisoformat(value)

                    if parsed_date.isoformat() != value:
                        raise ValueError

                except ValueError:
                    return (
                        f"{field} must use YYYY-MM-DD format."
                    )

    if "notes" in data:
        if not isinstance(data["notes"], str):
            return "Notes must be a string."

    return None


# ==================================================
# READING RECORD COLLECTION — GET AND POST
# ==================================================


@csrf_exempt
def reading_collection(request):
    """List or create reading records."""

    if request.method == "GET":

        records = ReadingRecord.objects.all().order_by("id")

        return JsonResponse({
            "records": [
                record.to_dict() for record in records
            ]
        })

    if request.method == "POST":

        data, error = parse_json_body(request)

        if error is not None:
            return error

        validation_error = validate_reading_record(
            data,
            creating=True,
        )

        if validation_error:
            return error_response(validation_error)

        record = ReadingRecord.objects.create(
            book_open_library_id=data["book_open_library_id"],
            status=data.get("status", "unread"),
            rating=data.get("rating", 0),
            date_started=data.get("date_started", ""),
            date_finished=data.get("date_finished", ""),
            notes=data.get("notes", ""),
        )

        return JsonResponse(
            {"record": record.to_dict()},
            status=201,
        )

    return error_response("Method not allowed.", 405)


# ==================================================
# READING RECORD DETAIL — GET, PATCH AND DELETE
# ==================================================


@csrf_exempt
def reading_detail(request, record_id):
    """Retrieve, update, or delete a reading record."""

    if request.method not in ("GET", "PATCH", "DELETE"):
        return error_response("Method not allowed.", 405)

    try:
        record = ReadingRecord.objects.get(pk=record_id)

    except ReadingRecord.DoesNotExist:
        return error_response(
            "Reading record not found.",
            404,
        )

    if request.method == "GET":

        return JsonResponse({
            "record": record.to_dict()
        })

    if request.method == "PATCH":

        data, error = parse_json_body(request)

        if error is not None:
            return error

        validation_error = validate_reading_record(data)

        if validation_error:
            return error_response(validation_error)

        for field in data:
            setattr(record, field, data[field])

        record.save()

        return JsonResponse({
            "record": record.to_dict()
        })

    if request.method == "DELETE":

        record.delete()

        return HttpResponse(status=204)