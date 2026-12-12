"""Picture helpers.

Riad photos are stored in the database table `riad_photos` (path relative to static/).
The home page slideshow shows the files in static/img/hero/ if that folder has photos,
otherwise all photos of static/img/photos/.
"""
import os

from flask import current_app, g, url_for

from .db import get_db

EXTS = (".jpg", ".jpeg", ".png", ".webp")


def _files(*parts):
    folder = os.path.join(current_app.static_folder, *parts)
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(EXTS))


def hero_images():
    hero = _files("img", "hero")
    if hero:
        return [url_for("static", filename=f"img/hero/{f}") for f in hero]
    return [url_for("static", filename=f"img/photos/{f}") for f in _files("img", "photos")]


def _photo_rows():
    if "riad_photo_rows" not in g:
        rows = {}
        for p in get_db().query("SELECT * FROM riad_photos ORDER BY riad_id, sort_order, id"):
            rows.setdefault(p["riad_id"], []).append(p)
        g.riad_photo_rows = rows
    return g.riad_photo_rows


def riad_photo_rows(riad_id):
    return _photo_rows().get(riad_id, [])


def riad_photos(riad, count=None):
    """Photo URLs of a riad, from the riad_photos table (fallback: the drawn riad illustration)."""
    urls = [url_for("static", filename=p["path"]) for p in riad_photo_rows(riad["id"])]
    if riad.get("image"):
        urls.insert(0, url_for("static", filename=riad["image"]))
    if not urls:
        urls = [url_for("art.riad_art", riad_id=riad["id"])]
    return urls[:count] if count else urls
