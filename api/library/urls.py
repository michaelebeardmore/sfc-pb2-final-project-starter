"""URL routes for the MyLibrary API."""

from django.urls import path

from . import views


urlpatterns = [
    path(
        "books/",
        views.book_list,
        name="book_list",
    ),

    path(
        "books/search/",
        views.book_search,
        name="book_search",
    ),

    path(
        "books/import/",
        views.book_import,
        name="book_import",
    ),

    path(
        "books/<int:book_id>/",
        views.book_detail,
        name="book_detail",
    ),

    path(
        "reading/",
        views.reading_collection,
        name="reading_collection",
    ),

    path(
        "reading/<int:record_id>/",
        views.reading_detail,
        name="reading_detail",
    ),
]