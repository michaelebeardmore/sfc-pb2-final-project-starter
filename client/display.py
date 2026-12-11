"""Display functions for the MyLibrary CLI."""


def display_books(books):
    """Display a collection of books."""

    if not books:
        print("\nNo books found.")
        return

    print(f"\n{len(books)} book(s) found.")
    print("=" * 65)

    for book in books:

        if "id" in book:
            print(f"Local ID:        {book['id']}")

        print(f"Open Library ID: {book['open_library_id']}")
        print(f"Title:           {book['title']}")
        print(f"Author:          {book['author']}")
        print(
            f"Published:       "
            f"{book['first_publish_year'] or 'Unknown'}"
        )
        print(f"Editions:        {book['edition_count']}")
        print(f"URL:             {book['detail_url']}")

        print("-" * 65)


def display_reading_records(records):
    """Display a collection of personal reading records."""

    if not records:
        print("\nNo reading records found.")
        return

    print(f"\n{len(records)} reading record(s) found.")
    print("=" * 65)

    for record in records:

        rating = record["rating"]

        rating_text = (
            f"{rating}/5" if rating else "Unrated"
        )

        print(f"Record ID:       {record['id']}")
        print(f"Book ID:         {record['book_open_library_id']}")
        print(f"Status:          {record['status']}")
        print(f"Rating:          {rating_text}")
        print(
            f"Date started:    "
            f"{record['date_started'] or 'Not set'}"
        )
        print(
            f"Date finished:   "
            f"{record['date_finished'] or 'Not set'}"
        )
        print(f"Notes:           {record['notes'] or 'None'}")

        print("-" * 65)