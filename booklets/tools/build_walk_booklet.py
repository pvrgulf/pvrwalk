"""Create one new booklet from one selected Walk Details folder."""

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import pymupdf
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
WALKS_DIR = ROOT / "webwalks" / "walks"
TEMP_DIR = ROOT / "tmp" / "pdfs"
SOURCE_PDF_TEMP_DIR = ROOT / "tmp" / "walk-booklet-source"

PAGE_W, PAGE_H = 420, 595
BOOKLET_PAGE_COUNT = 10
MARGIN = 28
GREEN = (0.12, 0.30, 0.19)
GREEN_MID = (0.25, 0.43, 0.29)
MOSS = (0.76, 0.81, 0.62)
CREAM = (0.97, 0.95, 0.89)
PAPER = (1.00, 0.99, 0.96)
INK = (0.15, 0.19, 0.16)
MUTED = (0.39, 0.43, 0.39)
GOLD = (0.73, 0.53, 0.24)
WHITE = (1, 1, 1)
FONT_REG = Path("C:/Windows/Fonts/arial.ttf")
FONT_BOLD = Path("C:/Windows/Fonts/arialbd.ttf")


class Element:
    def __init__(self, tag="root", attrs=None):
        self.tag = tag
        self.attrs = dict(attrs or [])
        self.children = []

    def text(self):
        raw = "".join(child.text() if isinstance(child, Element) else child for child in self.children)
        return re.sub(r"\s+", " ", raw).strip()

    def find(self, *, element_id=None, class_name=None, tag=None):
        for child in self.children:
            if not isinstance(child, Element):
                continue
            classes = child.attrs.get("class", "").split()
            if ((element_id is None or child.attrs.get("id") == element_id)
                    and (class_name is None or class_name in classes)
                    and (tag is None or child.tag == tag)):
                return child
            match = child.find(element_id=element_id, class_name=class_name, tag=tag)
            if match:
                return match
        return None

    def find_all(self, *, element_id=None, class_name=None, tag=None):
        found = []
        for child in self.children:
            if not isinstance(child, Element):
                continue
            classes = child.attrs.get("class", "").split()
            if ((element_id is None or child.attrs.get("id") == element_id)
                    and (class_name is None or class_name in classes)
                    and (tag is None or child.tag == tag)):
                found.append(child)
            found.extend(child.find_all(element_id=element_id, class_name=class_name, tag=tag))
        return found


class WalkParser(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    SKIP = {"script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element()
        self.stack = [self.root]
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        node = Element(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth:
            return
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if not self.skip_depth and data.strip():
            self.stack[-1].children.append(data)


def walk_code_for(folder_name):
    match = re.match(r"^(\d+[A-Z]+)\s+-\s+", folder_name, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Walk folder must start with a code such as 01A: {folder_name}")
    return match.group(1).upper()


def validate_booklet_code(walk_code, booklet_code):
    match = re.fullmatch(r"(\d+)[A-Z]+", booklet_code.upper())
    walk_match = re.fullmatch(r"(\d+)[A-Z]+", walk_code.upper())
    if not match:
        raise ValueError("Enter a code made of the walk number followed by one or more letters.")
    if not walk_match or match.group(1) != walk_match.group(1):
        walk_number = walk_match.group(1) if walk_match else walk_code
        raise ValueError(f"The booklet code must keep the walk number {walk_number}.")
    if booklet_code.upper() == walk_code.upper():
        raise ValueError(f"Choose a booklet code different from the Walk Details code {walk_code}.")
    return booklet_code.upper()


def require_node(node, label):
    if node is None:
        raise ValueError(f"Could not find {label} in the selected walk's details page.")
    return node


def fit_image(page, path, rect, *, border=None, radius=8):
    path = Path(path)
    if not path.exists():
        return False
    with Image.open(path) as image:
        width, height = image.size
    scale = min((rect.width - 2 * radius) / width, (rect.height - 2 * radius) / height)
    w, h = width * scale, height * scale
    target = pymupdf.Rect(rect.x0 + (rect.width - w) / 2, rect.y0 + (rect.height - h) / 2,
                          rect.x0 + (rect.width + w) / 2, rect.y0 + (rect.height + h) / 2)
    page.insert_image(target, filename=str(path), keep_proportion=True, overlay=True)
    if border:
        page.draw_rect(rect, color=border, width=0.8, radius=0.025, overlay=True)
    return True


def wrapped_lines(text, font, fontsize, width):
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if line and font.text_length(trial, fontsize=fontsize) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def draw_para(page, text, x, y, width, *, size=10.2, color=INK, bold=False, leading=None, max_y=None):
    font = FONT_BOLD if bold else FONT_REG
    line_height = leading or size * 1.38
    lines = wrapped_lines(text, pymupdf.Font(fontfile=str(font)), size, width)
    for line in lines:
        y += line_height
        if max_y is not None and y > max_y:
            raise ValueError(f"Page content overflow near: {text[:65]}")
        page.insert_text((x, y), line, fontfile=str(font), fontsize=size, color=color, overlay=True)
    return y + 4


def draw_label(page, text, x, y, *, color=GREEN_MID, size=8.2):
    page.insert_text((x, y), text.upper(), fontfile=str(FONT_BOLD), fontsize=size, color=color, overlay=True)


def base_page(document, number, booklet_code, section, title, subtitle=None):
    page = document.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(page.rect, color=CREAM, fill=CREAM)
    page.draw_rect(pymupdf.Rect(0, 0, PAGE_W, 8), color=GREEN, fill=GREEN)
    draw_label(page, section, MARGIN, 34, color=GOLD, size=8)
    page.insert_textbox(pymupdf.Rect(MARGIN, 43, PAGE_W - MARGIN, 88), title,
                        fontfile=str(FONT_BOLD), fontsize=23, color=GREEN, overlay=True)
    if subtitle:
        draw_para(page, subtitle, MARGIN, 91, PAGE_W - 2 * MARGIN, size=9, color=MUTED, leading=12)
    page.draw_line((MARGIN, 112), (PAGE_W - MARGIN, 112), color=MOSS, width=1)
    page.draw_line((MARGIN, PAGE_H - 34), (PAGE_W - MARGIN, PAGE_H - 34), color=MOSS, width=0.8)
    page.insert_text((MARGIN, PAGE_H - 19), f"{booklet_code}  |  CAMBO HEALTH WALKS", fontfile=str(FONT_BOLD), fontsize=7, color=MUTED)
    page.insert_text((PAGE_W - MARGIN - 24, PAGE_H - 19), f"{number:02d} / {BOOKLET_PAGE_COUNT:02d}", fontfile=str(FONT_REG), fontsize=7, color=MUTED)
    return page


def draw_callout(page, rect, title, body, *, fill=GREEN, title_color=WHITE, body_color=WHITE, size=9):
    page.draw_rect(rect, color=fill, fill=fill, radius=0.035, overlay=True)
    x, y = rect.x0 + 14, rect.y0 + 10
    page.insert_text((x, y + 10), title, fontfile=str(FONT_BOLD), fontsize=10, color=title_color, overlay=True)
    draw_para(page, body, x, y + 13, rect.width - 28, size=size, color=body_color, leading=size * 1.32,
              max_y=rect.y1 - 5)


def draw_image_card(page, rect, photo, title, description):
    page.draw_rect(rect, color=PAPER, fill=PAPER, radius=0.035, overlay=True)
    image_rect = pymupdf.Rect(rect.x0 + 8, rect.y0 + 8, rect.x1 - 8, rect.y0 + 100)
    if not fit_image(page, photo, image_rect, border=MOSS, radius=6):
        page.insert_text((image_rect.x0 + 8, image_rect.y0 + 45), "Photo unavailable", fontsize=8, color=MUTED)
    page.insert_textbox(pymupdf.Rect(rect.x0 + 11, rect.y0 + 108, rect.x1 - 11, rect.y0 + 126), title,
                        fontfile=str(FONT_BOLD), fontsize=9.3, color=GREEN, overlay=True)
    draw_para(page, description, rect.x0 + 11, rect.y0 + 129, rect.width - 22,
              size=7.4, color=MUTED, leading=9.4, max_y=rect.y1 - 6)


def build(walk_dir, booklet_code):
    walk_dir = Path(walk_dir).resolve()
    if walk_dir.parent != WALKS_DIR.resolve() or not (walk_dir / "index.html").is_file():
        raise ValueError(f"Selected walk folder is not a valid Walk Details folder: {walk_dir}")
    walk_code = walk_code_for(walk_dir.name)
    booklet_code = validate_booklet_code(walk_code, booklet_code)

    walk_html = walk_dir / "index.html"
    poi_json = walk_dir / "poi.json"
    for font_path in (FONT_REG, FONT_BOLD):
        if not font_path.exists():
            raise FileNotFoundError(f"Required font not found: {font_path}")
    source = WalkParser()
    source.feed(walk_html.read_text(encoding="utf-8"))
    root = source.root

    title_node = require_node(root.find(tag="h1"), "walk heading")
    title = title_node.text()
    # Keep the established 01B collection title and URL while refreshing it from 01A.
    if walk_code == "01A" and booklet_code.upper() == "01B":
        title = "Cambo Woodlands Circular Walk"
    safe_title = re.sub(r'[<>:"/\\|?*]', "-", title).strip(" .")
    pdf_path = SOURCE_PDF_TEMP_DIR / f"{booklet_code} - {safe_title}.pdf"
    hero_intro = require_node(root.find(class_name="hero-intro"), "walk introduction").text()
    fact_values = [node.text() for node in root.find_all(class_name="fact-value")]
    fact_labels = [node.text() for node in root.find_all(class_name="fact-label")]
    summary = require_node(root.find(class_name="route-summary"), "route summary")
    summary_paras = [node.text() for node in summary.find_all(tag="p")]
    map_node = require_node(root.find(class_name="map-image"), "route map")
    map_path = (walk_dir / map_node.attrs["src"]).resolve()
    directions = [node.text() for node in require_node(root.find(class_name="walk-text"), "route directions").find_all(tag="p")]
    directions = [text for text in directions if text]
    def content_paragraphs(element_id, label):
        section = require_node(root.find(element_id=element_id), label)
        return [node for node in section.find_all(tag="p")
                if "eyebrow" not in node.attrs.get("class", "").split() and node.text()]

    safety = content_paragraphs("safety", "safety note")
    path_info = content_paragraphs("pathway", "pathway note")
    weather = content_paragraphs("weather", "weather note")
    about_section = root.find(element_id="about-our-walks")
    about = about_section.find_all(tag="p") if about_section else []
    estate = root.find(element_id="cambo-estate-background")

    def section_excerpt(heading_text):
        if not estate:
            return ""
        children = [child for child in estate.children if isinstance(child, Element)]
        active = False
        for child in children:
            if child.tag == "h3":
                if active:
                    break
                active = heading_text.casefold() in child.text().casefold()
                continue
            if active:
                if child.tag == "p" and child.text():
                    return child.text()
                paragraphs = child.find_all(tag="p")
                if paragraphs and paragraphs[0].text():
                    return paragraphs[0].text()
        return ""

    poi = json.loads(poi_json.read_text(encoding="utf-8")) if poi_json.is_file() else {"pois": []}
    gallery_cards = []
    for item in poi.get("pois", []):
        gallery_path = ROOT / "galleries" / item["galleryId"] / "gallery.json"
        if not gallery_path.exists():
            continue
        gallery = json.loads(gallery_path.read_text(encoding="utf-8"))
        image = gallery_path.parent / gallery.get("cover", "")
        gallery_cards.append((gallery.get("title", item["galleryId"]), gallery.get("description", ""), image))

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    cover_map = TEMP_DIR / f"{booklet_code.lower()}-route-map-cover.png"
    with Image.open(map_path) as source_image:
        # Crop the map's separate title/footer so the booklet can give the map
        # a clear cover heading while retaining its route, key, and compass.
        crop = source_image.crop((0, int(source_image.height * 0.085), source_image.width,
                                  int(source_image.height * 0.89)))
        crop.save(cover_map)

    doc = pymupdf.open()

    # 1. Front cover: map first, with a clear booklet label and title.
    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(page.rect, color=GREEN, fill=GREEN)
    draw_label(page, f"CAMBO HEALTH WALKS  |  BOOKLET {booklet_code}", MARGIN, 31, color=MOSS, size=8.5)
    page.insert_textbox(pymupdf.Rect(MARGIN, 45, PAGE_W - MARGIN, 100), title,
                        fontfile=str(FONT_BOLD), fontsize=24, color=WHITE, overlay=True)
    page.insert_textbox(pymupdf.Rect(MARGIN, 96, PAGE_W - MARGIN, 121), hero_intro,
                        fontfile=str(FONT_REG), fontsize=9.2, color=CREAM, overlay=True)
    map_rect = pymupdf.Rect(MARGIN, 128, PAGE_W - MARGIN, 536)
    fit_image(page, cover_map, map_rect, border=MOSS, radius=7)
    fact_text = "  |  ".join(fact_values[:len(fact_labels)])
    page.insert_textbox(pymupdf.Rect(MARGIN, 544, PAGE_W - MARGIN, 571), fact_text,
                        fontfile=str(FONT_BOLD), fontsize=8.5, color=WHITE, overlay=True)

    # 2. Route at a glance.
    page = base_page(doc, 2, booklet_code, "THE ROUTE", "The Walk at a Glance", "A quick guide before you set off.")
    card_y, card_h = 126, 61
    card_w = (PAGE_W - 2 * MARGIN - 18) / 3
    for i, (value, label) in enumerate(zip(fact_values, fact_labels)):
        x = MARGIN + i * (card_w + 9)
        rect = pymupdf.Rect(x, card_y, x + card_w, card_y + card_h)
        page.draw_rect(rect, color=PAPER, fill=PAPER, radius=0.035)
        page.insert_textbox(pymupdf.Rect(x + 9, card_y + 8, x + card_w - 8, card_y + 34), value,
                            fontfile=str(FONT_BOLD), fontsize=12, color=GREEN, overlay=True)
        page.insert_text((x + 9, card_y + 50), label, fontfile=str(FONT_REG), fontsize=7.4, color=MUTED)
    y = 208
    summary_width = 190
    draw_label(page, "ABOUT THIS WALK", MARGIN, y, size=8)
    for paragraph in summary_paras:
        y = draw_para(page, paragraph, MARGIN, y + 5, summary_width, size=8.6, leading=11.7, max_y=440)
    draw_label(page, "FEATURES TO LOOK OUT FOR", MARGIN, y + 4, size=7.5)
    if walk_code == "01A":
        feature_summary = "Notice the rock formations and tree roots in Cambo Den, then look for the badger sett and otter holt beside the burn."
    elif gallery_cards:
        feature_summary = "Look out for " + ", ".join(card[0] for card in gallery_cards[:3]) + "."
    else:
        feature_summary = "Enjoy the features and views along the route."
    draw_para(page,
              feature_summary,
              MARGIN, y + 8, summary_width, size=7.8, leading=10.1, max_y=450)
    draw_label(page, "ROUTE MAP", 243, 208, size=8)
    fit_image(page, map_path, pymupdf.Rect(238, 215, PAGE_W - MARGIN, 451), border=MOSS, radius=5)
    draw_callout(page, pymupdf.Rect(MARGIN, 464, PAGE_W - MARGIN, 535), "A route to follow at your own pace",
                 "Use the map and written directions together. The next pages divide this walk into manageable stages.",
                 fill=GREEN_MID, size=8.4)
    page.insert_text((MARGIN, 552), "Keep the map close as you follow the route.", fontfile=str(FONT_BOLD), fontsize=8, color=GREEN)

    # Split the original route paragraphs into two continuous halves without rewriting them.
    target_length = sum(len(text) for text in directions) / 2
    split_at = (min(range(1, len(directions)),
                    key=lambda boundary: abs(sum(len(text) for text in directions[:boundary]) - target_length))
                if len(directions) > 1 else len(directions))
    stages = [
        (3, "THE FIRST HALF", "From the Start", directions[:split_at]),
        (4, "THE SECOND HALF", "To the end", directions[split_at:]),
    ]
    for page_number, eyebrow, heading, paragraphs in stages:
        page = base_page(doc, page_number, booklet_code, eyebrow, heading,
                         "Follow the route map alongside these written directions.")
        y = 133
        for paragraph in paragraphs:
            y = draw_para(page, paragraph, MARGIN, y, PAGE_W - 2 * MARGIN,
                          size=9.8, leading=13.5, max_y=525)
            y += 7

    page = base_page(doc, 5, booklet_code, "PLAN AHEAD", "A Comfortable, Careful Walk")
    y = 133
    for title_text, elements in [("SAFETY CONSIDERATIONS", safety),
                                 ("PATHWAY CONDITIONS", path_info),
                                 ("WEATHER CONSIDERATIONS", weather)]:
        draw_label(page, title_text, MARGIN, y, size=8)
        y += 7
        for item in elements:
            y = draw_para(page, item.text(), MARGIN, y, PAGE_W - 2 * MARGIN,
                          size=8.8, leading=12.2, max_y=535)
        y += 10

    page = base_page(doc, 6, booklet_code, "WALK FEATURES", "Photos of features from this walk")
    if gallery_cards:
        gap = 10
        columns = min(3, len(gallery_cards))
        cw = (PAGE_W - 2 * MARGIN - gap * (columns - 1)) / columns
        for i, (name, description, image) in enumerate(gallery_cards[:3]):
            x = MARGIN + i * (cw + gap)
            rect = pymupdf.Rect(x, 143, x + cw, 413)
            draw_image_card(page, rect, image, name,
                            description or "A photo feature linked to this walk.")
    else:
        draw_callout(page, pymupdf.Rect(MARGIN, 143, PAGE_W - MARGIN, 219),
                     "No photo galleries are linked yet",
                     "This walk has no linked photo galleries.",
                     fill=(0.87, 0.91, 0.81), title_color=GREEN, body_color=INK, size=8.5)

    estate_path = ROOT / "webwalks" / "shared" / "cambo-estate-background.html"
    estate_parser = WalkParser()
    estate_parser.feed(estate_path.read_text(encoding="utf-8"))
    estate_root = estate_parser.root
    estate_paragraphs = [node.text() for node in estate_root.find_all(tag="p") if node.text()]
    estate_list = [node.text() for node in estate_root.find_all(tag="li") if node.text()]

    page = base_page(doc, 7, booklet_code, "THE PLACE", "The Estate behind the route")
    y = 133
    for heading_text, paragraph in [
        ("HISTORY", estate_paragraphs[0]),
        ("THE WALLED GARDEN", estate_paragraphs[1]),
        ("THE WALLED GARDEN", estate_paragraphs[2]),
        ("THE WALLED GARDEN", estate_paragraphs[3]),
    ]:
        draw_label(page, heading_text, MARGIN, y, size=8)
        y += 7
        y = draw_para(page, paragraph, MARGIN, y, PAGE_W - 2 * MARGIN,
                      size=7.8, leading=10.2, max_y=535)
        y += 4
    estate_image_y = max(y + 12, 395)
    estate_photos = [
        "cambo-estate-waterfall.jpg",
        "cambo-estate-garden-path.jpg",
        "cambo-estate-snowdrops.jpg",
    ]
    photo_gap = 8
    photo_width = (PAGE_W - 2 * MARGIN - 2 * photo_gap) / 3
    for index, photo_name in enumerate(estate_photos):
        x = MARGIN + index * (photo_width + photo_gap)
        fit_image(page, ROOT / "webwalks" / "shared" / "images" / photo_name,
                  pymupdf.Rect(x, estate_image_y, x + photo_width, estate_image_y + 86), border=MOSS, radius=4)

    page = base_page(doc, 8, booklet_code, "THE PLACE", "The Estate behind the route (continued)")
    y = 133
    for heading_text, paragraph in [
        ("THE CAMBO BURN AND HEAT EXCHANGER", estate_paragraphs[4]),
        ("THE CAMBO BURN AND HEAT EXCHANGER", estate_paragraphs[5]),
    ]:
        draw_label(page, heading_text, MARGIN, y, size=7.5)
        y += 6
        y = draw_para(page, paragraph, MARGIN, y, PAGE_W - 2 * MARGIN,
                      size=7.5, leading=9.7, max_y=530)
        y += 3
    for item in estate_list:
        y = draw_para(page, "- " + item, MARGIN + 8, y, PAGE_W - 2 * MARGIN - 8,
                      size=7.3, leading=9.2, max_y=530)
    y = draw_para(page, estate_paragraphs[6], MARGIN, y + 3, PAGE_W - 2 * MARGIN,
                  size=7.5, leading=9.7, max_y=535)
    burn_image_y = max(y + 10, 390)
    fit_image(page, ROOT / "webwalks" / "shared" / "images" / "cambo-burn-cast-iron-bridge.jpg",
              pymupdf.Rect(MARGIN, burn_image_y, PAGE_W - MARGIN, burn_image_y + 112), border=MOSS, radius=5)

    page = base_page(doc, 9, booklet_code, "THE PLACE", "The Estate behind the route (continued)")
    y = 133
    for heading_text, paragraph in [
        ("OFF GRID TRAVEL", estate_paragraphs[7]),
        ("OFF GRID TRAVEL", estate_paragraphs[8]),
        ("GREEN STANDARDS", estate_paragraphs[9]),
    ]:
        draw_label(page, heading_text, MARGIN, y, size=8)
        y += 7
        y = draw_para(page, paragraph, MARGIN, y, PAGE_W - 2 * MARGIN,
                      size=8.1, leading=10.8, max_y=435)
        y += 4
    cabin_photos = ["cambo-hideaway-cabin.jpg", "cambo-bothy-cabin.jpg"]
    cabin_gap = 10
    cabin_width = (PAGE_W - 2 * MARGIN - cabin_gap) / 2
    cabin_image_y = max(y + 12, 330)
    for index, photo_name in enumerate(cabin_photos):
        x = MARGIN + index * (cabin_width + cabin_gap)
        fit_image(page, ROOT / "webwalks" / "shared" / "images" / photo_name,
                  pymupdf.Rect(x, cabin_image_y, x + cabin_width, cabin_image_y + 105), border=MOSS, radius=5)

    page = doc.new_page(width=PAGE_W, height=PAGE_H)
    page.draw_rect(page.rect, color=CREAM, fill=CREAM)
    page.draw_rect(pymupdf.Rect(0, 0, PAGE_W, 8), color=GREEN, fill=GREEN)
    page.insert_text((MARGIN, 47), "CAMBO HEALTH WALKS", fontfile=str(FONT_BOLD), fontsize=9, color=GOLD)
    page.insert_textbox(pymupdf.Rect(MARGIN, 61, PAGE_W - MARGIN, 118),
                        "A Walk to Enjoy", fontfile=str(FONT_BOLD), fontsize=21, color=GREEN)
    burn_photo = ROOT / "webwalks" / "shared" / "images" / "cambo-burn-cast-iron-bridge.jpg"
    fit_image(page, burn_photo, pymupdf.Rect(MARGIN, 142, PAGE_W - MARGIN, 355), border=MOSS, radius=8)
    y = 384
    y = draw_para(page,
        "This booklet brings together the route, features and practical notes for a walk through Cambo Woodlands, Cambo Den and around the Walled Garden.",
        MARGIN, y, PAGE_W - 2 * MARGIN, size=10, leading=14)
    draw_para(page, "For more Cambo walks, visit pvrwalk.co.uk.", MARGIN, y + 4,
              PAGE_W - 2 * MARGIN, size=10, color=GREEN, bold=True, leading=14)
    page.draw_line((MARGIN, 529), (PAGE_W - MARGIN, 529), color=MOSS, width=1)
    page.insert_text((MARGIN, 551), f"{title}  |  Booklet {booklet_code}",
                     fontfile=str(FONT_BOLD), fontsize=8, color=MUTED)
    page.insert_text((MARGIN, 571), "© 2026 P. Reynolds",
                     fontfile=str(FONT_REG), fontsize=7.4, color=MUTED)

    doc.set_metadata({
        "title": f"{booklet_code} - {title}",
        "author": "Cambo Health Walks",
        "subject": f"Cambo Health Walks booklet {booklet_code}",
        "producer": "Cambo Walks booklet builder",
    })
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if pdf_path.exists():
        pdf_path.unlink()
    doc.save(pdf_path, garbage=4, deflate=True)
    page_count = len(doc)
    doc.close()
    print(f"Created {pdf_path} ({page_count} pages)")
    return pdf_path


