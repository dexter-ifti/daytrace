"""A synthetic application window. Its title must never reach the database."""

import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402

app = Gtk.Application(application_id=sys.argv[1])
app.connect(
    "activate",
    lambda a: Gtk.ApplicationWindow(application=a, title="Synthetic private title").present(),
)
app.run([])
