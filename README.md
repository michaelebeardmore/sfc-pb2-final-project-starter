# MyLibrary

## What It Does

MyLibrary is a Python command-line application that allows
users to search for books, import them into a personal digital
library, and manage their reading progress. Users can create,
view, update, and delete personal reading records, including
reading statuses, ratings, dates, and notes.

## API Used

[Open Library API](https://openlibrary.org/dev/docs/api/search)

MyLibrary retrieves book titles, authors, original publication
years, edition counts, and unique Open Library work identifiers.
This data is transformed into a consistent format and imported
into a local SQLite database, allowing users to build and manage
their personal libraries without creating duplicate book records.

## Setup

### API Server

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py runserver
```

The Django API runs at http://localhost:8000/.

Leave the API server running while using the client.

### Client

Open a second terminal from the repository root.

```bash
cd client
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

### Client Commands

| Command | Description |
|---------|-------------|
| `python main.py books` | List all imported books |
| `python main.py book 1` | View a book by its local database ID |
| `python main.py search "Tolkien" --limit 5` | Search Open Library |
| `python main.py import "Tolkien" --limit 5` | Import books into the database |
| `python main.py reading` | List all reading records |
| `python main.py reading-view 1` | View an individual reading record |
| `python main.py reading-create` | Create a personal reading record |
| `python main.py reading-update 1` | Update an existing reading record |
| `python main.py reading-delete 1` | Delete a reading record |
| `python main.py --help` | Display available commands |

Replace the example numeric IDs with actual database record IDs.

## Data Model

MyLibrary uses two Django models stored in a SQLite database:
Book and ReadingRecord.

### Book

The Book model stores book information imported from the
Open Library API.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| open_library_id | CharField | Unique Open Library work identifier |
| title | CharField | Title of the book |
| author | TextField | Author or authors of the book |
| first_publish_year | IntegerField | Original publication year, if available |
| edition_count | IntegerField | Number of editions |
| detail_url | CharField | URL to the book's Open Library page |

Book data is transformed before being stored. Author lists are
converted into readable strings, unique work identifiers are
extracted, and book detail URLs are constructed.

The import endpoint uses Django's `get_or_create()` method
and a unique Open Library identifier to prevent duplicate
book records.

### ReadingRecord

The ReadingRecord model stores personal reading information
created and managed by the user.

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| book_open_library_id | CharField | Identifier of the associated book |
| status | CharField | Current reading status |
| rating | IntegerField | Personal rating between 0 and 5 |
| date_started | CharField | Date the user began reading |
| date_finished | CharField | Date the user finished reading |
| notes | TextField | Personal reading notes |

Valid reading statuses include:

- unread
- reading
- completed
- abandoned

A rating of 0 represents an unrated book. Dates use the
YYYY-MM-DD format and may be left empty.

### Model Relationship

ReadingRecord is associated with Book through the
`book_open_library_id` field, which references the unique
`open_library_id` stored in the Book model.

This association allows users to maintain personal reading
records for imported books. The API validates that the
associated book exists before accepting a new reading record.
The association is managed through application validation
rather than a formal Django ForeignKey.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/books/ | Returns all imported books |
| GET | /api/books/:id/ | Returns an individual imported book |
| GET | /api/books/search/ | Searches Open Library and returns transformed book data |
| POST | /api/books/import/ | Imports books and prevents duplicate records |
| GET | /api/reading/ | Returns all personal reading records |
| POST | /api/reading/ | Creates a new reading record |
| GET | /api/reading/:id/ | Returns an individual reading record |
| PATCH | /api/reading/:id/ | Updates an existing reading record |
| DELETE | /api/reading/:id/ | Deletes an existing reading record |

### Search and Import Parameters

- `q`: Required search query
- `limit`: Optional result limit between 1 and 20
- Default limit: 10

Example search endpoint:

`GET /api/books/search/?q=tolkien&limit=5`

Example import request body:

```json
{
    "q": "tolkien",
    "limit": 5
}
```

### HTTP Status Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Successful request |
| 201 | Reading record successfully created |
| 204 | Reading record successfully deleted |
| 400 | Invalid user input |
| 404 | Resource not found |
| 405 | HTTP method not allowed |
| 503 | External API unavailable |

The application handles external API failures, connection
errors, timeouts, invalid input, and missing resources.
The CLI displays helpful error messages instead of raw
Python tracebacks for anticipated errors.

## Running Tests

### API Tests

```bash
cd api
source .venv/bin/activate
python -m pytest -v
```

The backend test suite covers:

- External API integration
- Data transformation
- Book list and detail endpoints
- Book imports
- Duplicate prevention
- Reading record CRUD operations
- Input validation
- External API failures and error handling

### Client Tests

```bash
cd client
source .venv/bin/activate
python -m pytest -v
```

The client test suite covers:

- Communication with the Django API
- Book search and import commands
- Book display functionality
- Reading record creation, retrieval, updating, and deletion
- Input validation
- Connection errors and timeouts
- Missing resources

All external HTTP requests are mocked during automated
testing. Neither test suite requires a live external API
connection or a running Django server.
