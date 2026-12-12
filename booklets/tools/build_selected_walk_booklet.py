"""Choose one existing Walk Details page and update only its companion booklet."""

import html
import json
from pathlib import Path
import re
import shutil

import build_booklets
import build_walk_booklet


ROOT = Path(__file__).resolve().parents[2]
WALKS_DIR = ROOT / "webwalks" / "walks"
PDF_DIR = ROOT / "booklets" / "pdfs"
BOOK_DIR = ROOT / "booklets" / "books"
INDEX = ROOT / "booklets" / "index.html"
MAP_TEMP = ROOT / "tmp" / "pdfs"


def available_walks():
    walks = []
    for folder in WALKS_DIR.iterdir():
        if not folder.is_dir() or not (folder / "index.html").is_file():
            continue
        try:
            code = build_walk_booklet.walk_code_for(folder.name)
        except ValueError:
            continue
        walks.append((code, folder))
    return sorted(walks, key=lambda item: code_order(item[0]))


def card_html(title, slug, page_count):
    safe_title = html.escape(title)
    safe_alt = html.escape(title, quote=True)
    return f'''<a class="booklet-button" href="books/{slug}/index.html">
            <img class="booklet-cover" src="books/{slug}/page-001.webp" alt="Cover of {safe_alt} booklet">
            <span class="booklet-card-copy">
                <span class="booklet-title">{safe_title}</span>
                <span class="booklet-meta">{page_count} pages</span>
            </span>
            <span class="booklet-arrow" aria-hidden="true">→</span>
        </a>'''


def card_code(card):
    match = re.search(r'href="books/(\d+[a-z]+)-', card, flags=re.IGNORECASE)
    return match.group(1).upper() if match else ""


def code_order(code):
    match = re.fullmatch(r"(\d+)([A-Z]+)", code.upper())
    if not match:
        return (9999, 9999)
    number, letters = match.groups()
    letter_value = 0
    for letter in letters:
        letter_value = letter_value * 26 + ord(letter) - ord("A") + 1
    return (int(number), letter_value)


def update_index(booklet_code, new_card):
    if not INDEX.is_file():
        raise FileNotFoundError(f"Booklets index was not found: {INDEX}")
    content = INDEX.read_text(encoding="utf-8")
    match = re.search(r'(<div class="booklet-list">\s*)(.*?)(\s*</div>)', content, flags=re.DOTALL)
    if not match:
        raise ValueError("Could not find the booklet list in booklets/index.html")

    cards = re.findall(r'<a class="booklet-button"[\s\S]*?</a>', match.group(2))
    cards = [card for card in cards if card_code(card) != booklet_code.upper()]
    cards.append(new_card)
    cards.sort(key=lambda card: code_order(card_code(card)))
    replacement = match.group(1) + "\n\n" + "\n\n".join(cards) + "\n" + match.group(3)
    INDEX.write_text(content[:match.start()] + replacement + content[match.end():], encoding="utf-8")


def remove_old_outputs(booklet_code, keep_slug):
    prefix = booklet_code.lower() + "-"
    for folder in BOOK_DIR.iterdir():
        if folder.is_dir() and folder.name.lower().startswith(prefix) and folder.name != keep_slug:
            shutil.rmtree(folder)
    for pdf in PDF_DIR.glob(f"{booklet_code} - *.pdf"):
        pdf.unlink()


def main():
    walks = available_walks()
    if not walks:
        print(f"No Walk Details pages were found in {WALKS_DIR}")
        return 1

    print("Choose the Walk Details page to make a booklet from:\n")
    for number, (code, folder) in enumerate(walks, start=1):
        title = folder.name.split(" - ", 1)[1]
        print(f"  {number}.  Walk {code} - {title}")
    print("\nEnter a number, or Q to leave without making changes.")

    choice = input("Your choice: ").strip()
    if choice.casefold() == "q":
        print("No changes made.")
        return 0
    if not choice.isdigit() or not 1 <= int(choice) <= len(walks):
        print("That choice was not in the list. No changes made.")
        return 1

    walk_code, walk_dir = walks[int(choice) - 1]
    walk_number = re.match(r"\d+", walk_code).group()
    while True:
        booklet_code = input(
            f"Enter the booklet code to use for Walk {walk_code} (keep number {walk_number}): "
        ).strip().upper()
        try:
            booklet_code = build_walk_booklet.validate_booklet_code(walk_code, booklet_code)
            break
        except ValueError as error:
            print(error)
    prefix = booklet_code.lower() + "-"
    existing_pdfs = list(PDF_DIR.glob(f"{booklet_code} - *.pdf"))
    existing_books = [folder for folder in BOOK_DIR.iterdir()
                      if folder.is_dir() and folder.name.lower().startswith(prefix)]
    existing_card = any(card_code(card) == booklet_code.upper()
                        for card in re.findall(r'<a class="booklet-button"[\s\S]*?</a>', INDEX.read_text(encoding="utf-8")))
    if existing_pdfs or existing_books or existing_card:
        print(f"\nBooklet {booklet_code} already exists. Only that booklet will be replaced.")
        confirm = input("Continue? (Y/N): ").strip().casefold()
        if confirm not in {"y", "yes"}:
            print("No changes made.")
            return 0

    pdf_path = None
    try:
        pdf_path = build_walk_booklet.build(walk_dir, booklet_code)
        reader_title = pdf_path.stem.replace("_", " ").replace("-", " ").strip().title()
        slug = build_booklets.slugify(pdf_path.stem)
        output = BOOK_DIR / slug
        if output.exists():
            shutil.rmtree(output)
        output.mkdir(parents=True)

        build_booklets.render_pdf(pdf_path, output)
        shutil.copy2(pdf_path, output / pdf_path.name)
        print_pdf_name = f"{pdf_path.stem} - A5 Booklet.pdf"
        build_booklets.make_booklet_pdf(pdf_path, output / print_pdf_name)
        page_count = len(list(output.glob("page-*.webp")))
        (output / "index.html").write_text(
            build_booklets.reader_html(reader_title, page_count, print_pdf_name),
            encoding="utf-8",
        )
        (output / ".walk-booklet.json").write_text(
            json.dumps({
                "walkCode": walk_code,
                "bookletCode": booklet_code,
                "title": reader_title,
                "slug": slug,
                "pageCount": page_count,
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        remove_old_outputs(booklet_code, slug)
        update_index(booklet_code, card_html(reader_title, slug, page_count))
    except Exception as error:
        print(f"Could not build the selected walk booklet: {error}")
        return 1
    finally:
        if pdf_path and pdf_path.exists():
            pdf_path.unlink()
        map_crop = MAP_TEMP / f"{booklet_code.lower()}-route-map-cover.png"
        if map_crop.exists():
            map_crop.unlink()
        for temporary_folder in (MAP_TEMP, ROOT / "tmp" / "walk-booklet-source"):
            if temporary_folder.exists() and not any(temporary_folder.iterdir()):
                temporary_folder.rmdir()

    print(f"\nFinished. Walk {walk_code} is now booklet {booklet_code}.")
    print("Its flipbook and print PDFs are stored together in its books folder.")
    print("No new PDF was added to the bulk source folder; other source PDFs were left unchanged.")
    print(f"Open: {INDEX}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
