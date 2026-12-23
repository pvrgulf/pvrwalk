
from pathlib import Path
from html import escape
from urllib.parse import quote
import json
import re

from PIL import Image, ImageOps


# =========================================
# SETTINGS
# =========================================

GALLERY_ROOT = Path(__file__).resolve().parent

THUMBNAIL_FOLDER = "thumbnails"

THUMBNAIL_WIDTH = 480

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".webm", ".ogv"}

GENERATED_MARKER = "<!-- CAMBO-WALKS-GENERATED-GALLERY -->"
MAINTENANCE_INDEX = GALLERY_ROOT / "maintenance-index.json"
CATEGORY_ORDER_FILE = GALLERY_ROOT / "category-order.json"


# =========================================
# GENERAL HELPERS
# =========================================

def natural_sort_key(value):
    """Sort filenames naturally, so photo-2 comes before photo-10."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", str(value))
    ]


def caption_from_filename(filename):
    """Create a readable caption from a photograph filename."""
    caption = Path(filename).stem

    caption = caption.replace("-", " ")
    caption = caption.replace("_", " ")

    caption = re.sub(r"\s+", " ", caption)

    return caption.strip().capitalize()


def display_title(folder_name):
    """Create a basic title from a folder name."""
    title = folder_name.replace("-", " ")
    title = title.replace("_", " ")

    return title.title()


def relative_url(path):
    """Return a browser-safe relative URL."""
    return quote(path.as_posix(), safe="/")


# =========================================
# READ GALLERY SETTINGS
# =========================================

def read_gallery_settings(folder):
    """
    Read optional title, description and cover from gallery.json.
    Use the folder name if the file or title is absent.
    """

    json_file = folder / "gallery.json"

    settings = {
        "title": display_title(folder.name),
        "description": "",
        "cover": ""
    }

    if not json_file.exists():
        return settings

    try:
        with json_file.open("r", encoding="utf-8-sig") as file:
            data = json.load(file)

    except (json.JSONDecodeError, OSError) as error:
        raise ValueError(
            f"Problem reading {json_file}:\n{error}"
        )

    if not isinstance(data, dict):
        raise ValueError(
            f"{json_file} must contain a JSON object."
        )

    if isinstance(data.get("title"), str) and data["title"].strip():
        settings["title"] = data["title"].strip()

    if isinstance(data.get("description"), str):
        settings["description"] = data["description"].strip()

    if isinstance(data.get("cover"), str):
        settings["cover"] = data["cover"].strip()

    return settings


def default_category(folder_name):
    name = folder_name.lower()
    if any(word in name for word in ("spring", "summer", "autumn", "winter", "flower")):
        return "Seasonal Gardens"
    if any(word in name for word in ("wildlife", "bird", "animal")):
        return "Wildlife"
    if any(word in name for word in ("walk", "morag", "snap")):
        return "Walks and Snapshots"
    return "Garden Features"


def ensure_gallery_config(folder, photos):
    """Keep one editable gallery.json beside each gallery's photographs."""
    path = folder / "gallery.json"
    existed = path.exists()
    settings = read_gallery_settings(folder)
    if existed:
        with path.open("r", encoding="utf-8-sig") as file:
            data = json.load(file)
    else:
        data = {}

    data.setdefault("title", settings["title"])
    data.setdefault("description", settings["description"])
    data.setdefault("category", default_category(folder.name))
    data.setdefault("cover", photos[0].name if photos else "")
    data.setdefault("_needsReview", not existed)

    known = {}
    prior_order = []
    for item in data.get("photos", []):
        if isinstance(item, dict):
            filename = item.get("file") or item.get("src")
            if filename:
                filename = Path(filename).name
                if filename not in known:
                    prior_order.append(filename)
                    known[filename] = item
    prior_files = set(known)
    current_files = {image.name for image in photos}
    photos_changed = bool(existed and prior_files and prior_files != current_files)
    is_new_gallery = not existed
    current = {}
    new_photos = False
    for image in photos:
        detail = known.get(image.name)
        image_stat = image.stat()
        file_stamp = f"{image_stat.st_size}:{image_stat.st_mtime_ns}"
        if detail is None:
            title = caption_from_filename(image.name)
            detail = {"file": image.name, "title": title, "alt": title, "description": "", "_fileStamp": file_stamp}
            new_photos = True
        else:
            old_stamp = detail.get("_fileStamp")
            if old_stamp and old_stamp != file_stamp:
                photos_changed = True
            detail["file"] = image.name
            detail.setdefault("title", caption_from_filename(image.name))
            detail.setdefault("alt", detail.get("title", image.name))
            detail.setdefault("description", "")
            detail["_fileStamp"] = file_stamp
        current[image.name] = detail

    ordered_names = [name for name in prior_order if name in current]
    ordered_names.extend(name for name in current if name not in ordered_names)
    data["photos"] = [current[name] for name in ordered_names]
    if new_photos or photos_changed:
        data["_needsReview"] = True
        if not is_new_gallery:
            data["_maintenanceStatus"] = "photos-changed"
    if is_new_gallery:
        data["_maintenanceStatus"] = "new"
    if photos and data.get("cover") not in {image.name for image in photos}:
        data["cover"] = photos[0].name

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return data


# =========================================
# THUMBNAIL MANAGEMENT
# =========================================

def make_thumbnail(source, destination):
    """Create a proportionally sized thumbnail."""

    destination.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source) as image:

        image = ImageOps.exif_transpose(image)

        image.thumbnail((THUMBNAIL_WIDTH, THUMBNAIL_WIDTH * 2))

        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGB")

        image.save(
            destination,
            quality=85,
            optimize=True
        )


def clean_old_thumbnails(folder, photos):
    """
    Remove thumbnails whose original photographs
    are no longer present in the gallery.
    """

    thumbnail_dir = folder / THUMBNAIL_FOLDER

    if not thumbnail_dir.exists():
        return

    current_names = {photo.name for photo in photos}

    for item in thumbnail_dir.iterdir():

        if item.is_file() and item.name not in current_names:

            print(f"  Removing old thumbnail: {item.name}")

            item.unlink()

        elif item.is_dir():

            print(f"  Removing unexpected thumbnail subfolder: {item.name}")

            import shutil
            shutil.rmtree(item)

    # Remove the thumbnail directory if it is now empty.
    if thumbnail_dir.exists() and not any(thumbnail_dir.iterdir()):
        thumbnail_dir.rmdir()


def update_thumbnails(folder, photos):
    """Create missing or outdated thumbnails."""

    thumbnail_dir = folder / THUMBNAIL_FOLDER

    thumbnail_dir.mkdir(exist_ok=True)

    for photo in photos:

        thumbnail = thumbnail_dir / photo.name

        needs_update = (
            not thumbnail.exists()
            or thumbnail.stat().st_mtime < photo.stat().st_mtime
        )

        if needs_update:

            print(f"  Creating thumbnail: {photo.name}")

            make_thumbnail(photo, thumbnail)


# =========================================
# CREATE INDIVIDUAL GALLERY PAGE
# =========================================

def gallery_page(folder, photos, settings, gallery_data):

    title = settings["title"]
    description = settings["description"]

    cards = []

    details = {item["file"]: item for item in gallery_data["photos"]}
    for photo in photos:

        thumbnail = Path(THUMBNAIL_FOLDER) / photo.name

        info = details[photo.name]
        caption = info.get("title", caption_from_filename(photo.name))
        photo_description = info.get("description", "")
        alt = info.get("alt", caption)
        lightbox_caption = caption + (" — " + photo_description if photo_description else "")

        original_url = relative_url(Path(photo.name))

        thumbnail_url = relative_url(thumbnail)

        cards.append(f"""
        <a class="gallery-photo zoom"
           href="{original_url}"
           data-gallery="{escape(folder.name, quote=True)}"
           data-caption="{escape(lightbox_caption, quote=True)}">

            <img src="{thumbnail_url}"
                 alt="{escape(alt, quote=True)}"
                 loading="lazy">

            <span class="photo-caption">{escape(caption)}</span>
            {f'<small class="photo-description">{escape(photo_description)}</small>' if photo_description else ''}

        </a>
        """)

    for video in gallery_data.get("videos", []):
        if not isinstance(video, dict):
            continue
        filename = video.get("file", "")
        video_path = folder / filename if isinstance(filename, str) else None
        if (not isinstance(filename, str) or not filename or Path(filename).name != filename or video_path is None
                or Path(filename).suffix.lower() not in VIDEO_EXTENSIONS or not video_path.is_file()):
            continue
        caption = video.get("title")
        caption = caption.strip() if isinstance(caption, str) and caption.strip() else caption_from_filename(filename)
        photo_description = video.get("description", "")
        photo_description = photo_description if isinstance(photo_description, str) else ""
        video_url = relative_url(Path(filename))
        cards.append(f"""
        <a class="gallery-photo gallery-video"
           href="{video_url}"
           data-media-player="video"
           data-media-title="{escape(caption, quote=True)}">

            <span class="gallery-video-preview" aria-hidden="true"><span>▶</span><small>VIDEO</small></span>
            <span class="photo-caption">{escape(caption)}</span>
            {f'<small class="photo-description">{escape(photo_description)}</small>' if photo_description else ''}

        </a>
        """)

    description_html = (
        f'<p class="gallery-description">{escape(description)}</p>'
        if description else ""
    )

    page = f"""<!doctype html>
{GENERATED_MARKER}
<html lang="en">

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <title>{escape(title)} — Cambo Walks</title>

    <link rel="stylesheet" href="../gallery.css?v=7">
    <link rel="stylesheet" href="../../assets/css/lightbox.css?v=2">
</head>

<body>

    <main class="gallery-page">

        <header class="gallery-header">

            <h1>{escape(title)}</h1>

            <a href="../index.html" class="gallery-back" id="gallery-back">
                Back to Galleries
            </a>

        </header>

        {description_html}

        <section class="photo-grid">

            {''.join(cards)}

        </section>

    </main>

    <script src="../../assets/js/lightbox.js"></script>
    <script>
        (function () {{
            const backLink = document.getElementById("gallery-back");
            const params = new URLSearchParams(window.location.search);
            const returnTo = params.get("returnTo");
            if (!backLink || !returnTo) return;

            try {{
                const target = new URL(returnTo, window.location.href);
                const current = new URL(window.location.href);
                // Only allow return destinations on the same site/protocol.
                if (target.protocol === current.protocol && target.host === current.host) {{
                    backLink.href = target.href;
                    backLink.textContent = "← Back to walk";
                }}
            }} catch (error) {{
                // Keep the default All galleries destination if the parameter is invalid.
            }}
        }})();
    </script>


</body>
</html>
"""

    (folder / "index.html").write_text(
        page,
        encoding="utf-8"
    )


# =========================================
# CREATE MAIN GALLERY LISTING
# =========================================

def main_gallery_page(galleries):
    by_category = {}
    for folder, photos, data in galleries:
        by_category.setdefault(data.get("category", "Other Galleries"), []).append((folder, photos, data))

    sections = []
    for category in read_category_order(by_category):
        cards = []
        for folder, photos, data in sorted(by_category[category], key=lambda item: natural_sort_key(item[2]["title"])):
            cover_photo = next((photo for photo in photos if photo.name == data.get("cover")), photos[0])
            thumbnail = Path(folder.name) / THUMBNAIL_FOLDER / cover_photo.name
            photo_count = len(photos)
            video_count = len(data.get("videos", [])) if isinstance(data.get("videos", []), list) else 0
            if video_count:
                counts = []
                if photo_count:
                    counts.append(f'{photo_count} {"photo" if photo_count == 1 else "photos"}')
                counts.append(f'{video_count} {"video" if video_count == 1 else "videos"}')
                count_html = f'<small class="gallery-photo-count">{" · ".join(counts)}</small>'
            else:
                photo_label = "photo" if photo_count == 1 else "photos"
                count_html = f'<small class="gallery-photo-count">{photo_count} {photo_label}</small>'
            description_html = f'<small class="gallery-description">{escape(data.get("description", ""))}</small>' if data.get("description") else ""
            cards.append(f"""
        <a class="gallery-card"
           href="{quote(folder.name)}/index.html">

            <img src="{relative_url(thumbnail)}"
                 alt="{escape(data['title'], quote=True)}"
                 loading="lazy">

            <span>{escape(data['title'])}</span>
{count_html}
{description_html}

        </a>
        """)
        sections.append(f'<section aria-label="{escape(category, quote=True)}"><h2 class="gallery-category">{escape(category)}</h2><div class="gallery-list">{"".join(cards)}</div></section>')

    page = f"""<!doctype html>
{GENERATED_MARKER}
<html lang="en">

<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <title>Garden Galleries — Cambo Walks</title>

    <link rel="stylesheet" href="gallery.css?v=7">
    <script defer src="../assets/js/media-player.js?v=1"></script>
</head>

<body>

    <main class="gallery-page gallery-index-page">

        <header class="gallery-header">

            <h1>Garden Galleries</h1>
            <div class="gallery-header-actions">
                <a href="../home.html" class="gallery-home">&larr; HOME</a>
                <span id="local-maintenance-link"></span>
            </div>
</header>

        {''.join(sections) if sections else '<p>No photographs found yet.</p>'}

    </main>

    <script src="maintenance-access.js"></script>
</body>
</html>
"""

    (GALLERY_ROOT / "index.html").write_text(
        page,
        encoding="utf-8"
    )


def read_category_order(categories):
    """Use the saved category order, then append any new categories alphabetically."""
    active = set(categories)
    requested = []

    if CATEGORY_ORDER_FILE.exists():
        try:
            with CATEGORY_ORDER_FILE.open("r", encoding="utf-8-sig") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError) as error:
            raise ValueError(f"Problem reading {CATEGORY_ORDER_FILE}:\n{error}")

        if not isinstance(data, dict) or not isinstance(data.get("categories", []), list):
            raise ValueError(f"{CATEGORY_ORDER_FILE} must contain a list named 'categories'.")
        requested = [item for item in data.get("categories", []) if isinstance(item, str)]

    ordered = []
    for category in requested:
        if category in active and category not in ordered:
            ordered.append(category)
    ordered.extend(sorted(active - set(ordered), key=natural_sort_key))
    return ordered


# =========================================
# MAIN BUILDER
# =========================================

def main():

    galleries = []

    print()
    print("========================================")
    print("       CAMBO WALKS GALLERY BUILDER")
    print("========================================")
    print()

    for folder in sorted(
        GALLERY_ROOT.iterdir(),
        key=lambda item: natural_sort_key(item.name)
    ):

        if not folder.is_dir():
            continue

        if folder.name.startswith("_"):
            continue

        if folder.name == THUMBNAIL_FOLDER:
            continue

        photos = sorted(
            (
                item for item in folder.iterdir()
                if item.is_file()
                and item.suffix.lower() in IMAGE_EXTENSIONS
            ),
            key=lambda item: natural_sort_key(item.name)
        )

        print(f"Checking folder: {folder.name}")

        # Remove obsolete thumbnails even if no photographs remain.
        clean_old_thumbnails(folder, photos)

        if not photos:
            print("  No photographs found. Skipping gallery.")
            print()
            continue

        settings = ensure_gallery_config(folder, photos)
        photo_files = {photo.name: photo for photo in photos}
        ordered_photos = [photo_files[item["file"]] for item in settings["photos"] if item["file"] in photo_files]

        print(f"  Title: {settings['title']}")
        print(f"  Photographs: {len(photos)}")
        if settings.get("_needsReview"):
            print("  Maintenance: details need review")

        update_thumbnails(folder, ordered_photos)
        galleries.append((folder, ordered_photos, settings))

        print()

    for folder, photos, settings in galleries:
        gallery_page(folder, photos, settings, settings)

    maintenance_items = [{"id": folder.name, "title": settings["title"],
                          "category": settings.get("category", "Other Galleries"),
                          "needsReview": bool(settings.get("_needsReview", False)),
                          "reviewStatus": settings.get("_maintenanceStatus", ""),
                          "description": settings.get("description", ""),
                          "photoCount": len(settings.get("photos", []))}
                         for folder, _, settings in galleries]
    maintenance_items.sort(key=lambda item: (not item["needsReview"], natural_sort_key(item["title"])))
    with MAINTENANCE_INDEX.open("w", encoding="utf-8") as file:
        json.dump({"galleries": maintenance_items}, file, ensure_ascii=False, indent=2)
        file.write("\n")

    # Always rebuild the main gallery listing.
    main_gallery_page(galleries)

    print("========================================")
    print(f"Finished. {len(galleries)} gallery folder(s) processed.")
    print("========================================")
    print()


# =========================================
# RUN BUILDER
# =========================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print()
        print("GALLERY BUILDER ERROR")
        print("---------------------")
        print(error)

        raise SystemExit(1)

