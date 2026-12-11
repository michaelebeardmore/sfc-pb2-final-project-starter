"""Database models for MyLibrary."""

from django.db import models


class Book(models.Model):
    """A book imported from the Open Library API."""

    open_library_id = models.CharField(
        max_length=30,
        unique=True,
    )
    title = models.CharField(max_length=500)
    author = models.TextField(default="Unknown")
    first_publish_year = models.IntegerField(
        null=True,
        blank=True,
    )
    edition_count = models.IntegerField(default=0)
    detail_url = models.CharField(max_length=500)

    def __str__(self):
        return f"{self.title} — {self.author}"

    def to_dict(self):
        return {
            "id": self.pk,
            "open_library_id": self.open_library_id,
            "title": self.title,
            "author": self.author,
            "first_publish_year": self.first_publish_year,
            "edition_count": self.edition_count,
            "detail_url": self.detail_url,
        }


class ReadingRecord(models.Model):
    """A user's personal reading record."""

    book_open_library_id = models.CharField(max_length=30)
    status = models.CharField(
        max_length=20,
        default="unread",
    )
    rating = models.IntegerField(default=0)
    date_started = models.CharField(
        max_length=10,
        default="",
        blank=True,
    )
    date_finished = models.CharField(
        max_length=10,
        default="",
        blank=True,
    )
    notes = models.TextField(default="", blank=True)

    def __str__(self):
        return f"{self.book_open_library_id} — {self.status}"

    def to_dict(self):
        return {
            "id": self.pk,
            "book_open_library_id": self.book_open_library_id,
            "status": self.status,
            "rating": self.rating,
            "date_started": self.date_started,
            "date_finished": self.date_finished,
            "notes": self.notes,
        }