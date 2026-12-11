"""MyLibrary — Personal Library Management System."""

import argparse

import requests

from api_client import (
    get_books,
    get_book,
    search_books,
    import_books,
    get_reading_records,
    get_reading_record,
    create_reading_record,
    update_reading_record,
    delete_reading_record,
)

from display import (
    display_books,
    display_reading_records,
)


VALID_STATUSES = (
    "unread",
    "reading",
    "completed",
    "abandoned",
)


# ==================================================
# BOOK COMMANDS
# ==================================================


def show_books():
    """Display imported books."""

    display_books(get_books())


def show_book(book_id):
    """Display one imported book."""

    display_books([get_book(book_id)])


def show_search(query, limit):
    """Search Open Library."""

    print(f"\nSearching Open Library for '{query}'...")

    books = search_books(query, limit)

    display_books(books)


def show_import(query, limit):
    """Import books into MyLibrary."""

    print(f"\nImporting books for '{query}'...")

    result = import_books(query, limit)

    print("\nImport completed successfully.")
    print("=" * 40)
    print(f"New books created:     {result['created']}")
    print(f"Existing books skipped: {result['existing']}")
    print("=" * 40)


# ==================================================
# READING RECORD COMMANDS
# ==================================================


def show_reading_records():
    """Display all reading records."""

    display_reading_records(get_reading_records())


def show_reading_record(record_id):
    """Display an individual reading record."""

    record = get_reading_record(record_id)

    display_reading_records([record])


def parse_rating(value):
    """Validate a reading rating."""

    try:
        rating = int(value)

    except ValueError:
        raise ValueError(
            "Rating must be an integer between 0 and 5."
        )

    if not 0 <= rating <= 5:
        raise ValueError(
            "Rating must be between 0 and 5."
        )

    return rating


def show_reading_create():
    """Interactively create a reading record."""

    books = get_books()

    if not books:
        print("\nYour library is empty.")
        print("Import books before creating a reading record.")
        return

    print("\nAvailable books:")
    print("=" * 65)

    for book in books:

        print(
            f"{book['open_library_id']} | "
            f"{book['title']} | "
            f"{book['author']}"
        )

    print("=" * 65)

    book_id = input(
        "Enter Open Library book ID: "
    ).strip()

    valid_ids = [
        book["open_library_id"] for book in books
    ]

    if book_id not in valid_ids:
        print("Invalid book ID.")
        return

    print("\nReading statuses:")
    print("unread, reading, completed, abandoned")

    status = input(
        "Enter reading status [unread]: "
    ).strip().lower() or "unread"

    if status not in VALID_STATUSES:
        print("Invalid reading status.")
        return

    rating_input = input(
        "Enter rating (0-5) [0]: "
    ).strip() or "0"

    rating = parse_rating(rating_input)

    date_started = input(
        "Date started (YYYY-MM-DD, optional): "
    ).strip()

    date_finished = input(
        "Date finished (YYYY-MM-DD, optional): "
    ).strip()

    notes = input(
        "Reading notes (optional): "
    ).strip()

    data = {
        "book_open_library_id": book_id,
        "status": status,
        "rating": rating,
        "date_started": date_started,
        "date_finished": date_finished,
        "notes": notes,
    }

    record = create_reading_record(data)

    print("\nReading record successfully created!")

    display_reading_records([record])


def show_reading_update(record_id):
    """Interactively update a reading record."""

    record = get_reading_record(record_id)

    print("\nCurrent reading record:")

    display_reading_records([record])

    print("\nPress Enter to keep an existing value.")
    print("Enter '-' to clear dates or notes.")

    changes = {}

    status = input(
        f"New status [{record['status']}]: "
    ).strip().lower()

    if status:

        if status not in VALID_STATUSES:
            print("Invalid reading status.")
            return

        changes["status"] = status

    rating = input(
        f"New rating [{record['rating']}]: "
    ).strip()

    if rating:
        changes["rating"] = parse_rating(rating)

    date_started = input(
        f"Date started [{record['date_started']}]: "
    ).strip()

    if date_started:
        changes["date_started"] = (
            "" if date_started == "-" else date_started
        )

    date_finished = input(
        f"Date finished [{record['date_finished']}]: "
    ).strip()

    if date_finished:
        changes["date_finished"] = (
            "" if date_finished == "-" else date_finished
        )

    notes = input(
        f"Notes [{record['notes']}]: "
    ).strip()

    if notes:
        changes["notes"] = (
            "" if notes == "-" else notes
        )

    if not changes:
        print("\nNo changes requested.")
        return

    updated_record = update_reading_record(
        record_id,
        changes,
    )

    print("\nReading record successfully updated!")

    display_reading_records([updated_record])


def show_reading_delete(record_id):
    """Delete a reading record after confirmation."""

    record = get_reading_record(record_id)

    display_reading_records([record])

    confirmation = input(
        f"Delete reading record {record_id}? (y/n): "
    ).strip().lower()

    if confirmation not in ("y", "yes"):
        print("Deletion cancelled.")
        return

    if delete_reading_record(record_id):
        print(
            f"\nReading record {record_id} "
            "successfully deleted."
        )


# ==================================================
# CLI ARGUMENT CONFIGURATION
# ==================================================


def build_parser():
    """Create the CLI command parser."""

    parser = argparse.ArgumentParser(
        description="MyLibrary - Personal Library Manager"
    )

    commands = parser.add_subparsers(
        dest="command"
    )

    commands.add_parser(
        "books",
        help="List imported books",
    )

    book_parser = commands.add_parser(
        "book",
        help="View an individual book",
    )

    book_parser.add_argument(
        "id",
        type=int,
    )

    search_parser = commands.add_parser(
        "search",
        help="Search Open Library",
    )

    search_parser.add_argument("query")

    search_parser.add_argument(
        "--limit",
        type=int,
        default=10,
    )

    import_parser = commands.add_parser(
        "import",
        help="Import books into the library",
    )

    import_parser.add_argument("query")

    import_parser.add_argument(
        "--limit",
        type=int,
        default=10,
    )

    commands.add_parser(
        "reading",
        help="List reading records",
    )

    view_parser = commands.add_parser(
        "reading-view",
        help="View an individual reading record",
    )

    view_parser.add_argument(
        "id",
        type=int,
    )

    commands.add_parser(
        "reading-create",
        help="Create a reading record",
    )

    update_parser = commands.add_parser(
        "reading-update",
        help="Update a reading record",
    )

    update_parser.add_argument(
        "id",
        type=int,
    )

    delete_parser = commands.add_parser(
        "reading-delete",
        help="Delete a reading record",
    )

    delete_parser.add_argument(
        "id",
        type=int,
    )

    commands.add_parser(
        "help",
        help="Display available commands",
    )

    return parser


# ==================================================
# MAIN ENTRY POINT AND ERROR HANDLING
# ==================================================


def run(args=None):
    """Main MyLibrary entry point."""

    print("MyLibrary — Personal Library Manager")
    print("=" * 45)

    parser = build_parser()

    arguments = parser.parse_args(args)

    if arguments.command in (None, "help"):
        parser.print_help()
        return

    try:

        if arguments.command in ("search", "import"):

            if not arguments.query.strip():
                print("A search query is required.")
                return

            if not 1 <= arguments.limit <= 20:
                print("Limit must be between 1 and 20.")
                return

        if arguments.command == "books":
            show_books()

        elif arguments.command == "book":
            show_book(arguments.id)

        elif arguments.command == "search":
            show_search(
                arguments.query,
                arguments.limit,
            )

        elif arguments.command == "import":
            show_import(
                arguments.query,
                arguments.limit,
            )

        elif arguments.command == "reading":
            show_reading_records()

        elif arguments.command == "reading-view":
            show_reading_record(arguments.id)

        elif arguments.command == "reading-create":
            show_reading_create()

        elif arguments.command == "reading-update":
            show_reading_update(arguments.id)

        elif arguments.command == "reading-delete":
            show_reading_delete(arguments.id)

    except requests.exceptions.Timeout:
        print("\nThe API request timed out. Try again.")

    except requests.exceptions.ConnectionError:
        print("\nCould not connect to the MyLibrary API.")
        print("Make sure the Django server is running.")

    except requests.exceptions.HTTPError as error:

        response = error.response

        if response is not None:

            try:
                message = response.json().get(
                    "error",
                    str(error),
                )

            except ValueError:
                message = str(error)

            print(f"\nAPI error: {message}")

        else:
            print(f"\nAPI error: {error}")

    except requests.exceptions.RequestException as error:
        print(f"\nRequest failed: {error}")

    except ValueError as error:
        print(f"\nInvalid input: {error}")

    except (KeyError, TypeError):
        print("\nThe API returned an unexpected response.")

    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled.")


if __name__ == "__main__":
    run()