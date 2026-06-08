"""
PDF structure parser using opendataloader_pdf.
Converts a PDF to JSON then extracts per-page structure:
  headings, paragraphs, lists, tables (with merged-cell support),
  captions (linked to tables/images), headers, footers.
"""

import json
import os
from pathlib import Path
from typing import Any

import opendataloader_pdf


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _text_from_kids(kids: list) -> str:
    """Recursively collect text content from a kids array."""
    parts = []
    for kid in kids:
        if "content" in kid:
            parts.append(kid["content"])
        elif kid.get("kids"):
            parts.append(_text_from_kids(kid["kids"]))
    return " ".join(p for p in parts if p).strip()


def _parse_table(element: dict) -> dict:
    """
    Build a structured table dict from a raw table element.
    Handles row/col spans — empty string fills spanned positions.
    """
    n_rows = element.get("number of rows", 0)
    n_cols = element.get("number of columns", 0)

    # Pre-allocate grid
    grid: list[list[str]] = [[""] * n_cols for _ in range(n_rows)]

    for row in element.get("rows", []):
        r_idx = row.get("row number", 1) - 1
        for cell in row.get("cells", []):
            c_idx = cell.get("column number", 1) - 1
            row_span = cell.get("row span", 1)
            col_span = cell.get("column span", 1)
            text = _text_from_kids(cell.get("kids", []))
            for dr in range(row_span):
                for dc in range(col_span):
                    ri, ci = r_idx + dr, c_idx + dc
                    if 0 <= ri < n_rows and 0 <= ci < n_cols:
                        grid[ri][ci] = text

    headers = grid[0] if grid else []
    data_rows = grid[1:] if len(grid) > 1 else []

    return {
        "id": element.get("id"),
        "rows": n_rows,
        "columns": n_cols,
        "headers": headers,
        "data": data_rows,
        "previous_table_id": element.get("previous table id"),
        "next_table_id": element.get("next table id"),
    }


def _parse_list(element: dict) -> dict:
    items = []
    for item in element.get("list items", []):
        text = item.get("content", "") or _text_from_kids(item.get("kids", []))
        items.append(text)
    return {
        "style": element.get("numbering style", "unordered"),
        "items": items,
        "previous_list_id": element.get("previous list id"),
        "next_list_id": element.get("next list id"),
    }


def _parse_heading(element: dict) -> dict:
    text = element.get("content", "") or _text_from_kids(element.get("kids", []))
    return {
        "level": element.get("level", ""),
        "heading_level": element.get("heading level"),
        "text": text,
    }


def _parse_caption(element: dict) -> dict:
    return {
        "text": element.get("content", ""),
        "linked_content_id": element.get("linked content id"),
    }


def _parse_header_footer(element: dict) -> str:
    return _text_from_kids(element.get("kids", []))


# ---------------------------------------------------------------------------
# Main parser
# ---------------------------------------------------------------------------

def parse_pdf(pdf_path: str, output_dir: str = "output/") -> dict:
    """
    Convert PDF with opendataloader_pdf and parse its page structure.

    Returns:
    {
      "file": str,
      "total_pages": int,
      "metadata": { author, title, creation_date, modification_date },
      "pages": [
        {
          "page_number": int,
          "has_tables": bool,
          "headings":   [ {"level", "heading_level", "text"} ],
          "paragraphs": [ str ],
          "lists":      [ {"style", "items", "previous_list_id", "next_list_id"} ],
          "tables":     [ {"id", "rows", "columns", "headers", "data",
                           "previous_table_id", "next_table_id"} ],
          "captions":   [ {"text", "linked_content_id"} ],
          "headers":    [ str ],
          "footers":    [ str ],
        }
      ]
    }
    """
    pdf_path = str(Path(pdf_path).resolve())
    os.makedirs(output_dir, exist_ok=True)

    opendataloader_pdf.convert(
        input_path=[pdf_path],
        output_dir=output_dir,
        format="json",
        quiet=True,
    )

    stem = Path(pdf_path).stem
    json_path = Path(output_dir) / f"{stem}.json"
    with open(json_path, encoding="utf-8") as f:
        raw: dict[str, Any] = json.load(f)

    metadata = {
        "author": raw.get("author"),
        "title": raw.get("title"),
        "creation_date": raw.get("creation date"),
        "modification_date": raw.get("modification date"),
    }

    pages_map: dict[int, dict] = {}

    def _get_page(pnum: int) -> dict:
        if pnum not in pages_map:
            pages_map[pnum] = {
                "page_number": pnum,
                "has_tables": False,
                "headings": [],
                "paragraphs": [],
                "lists": [],
                "tables": [],
                "captions": [],
                "headers": [],
                "footers": [],
            }
        return pages_map[pnum]

    for element in raw.get("kids", []):
        pnum = element.get("page number", 0)
        page = _get_page(pnum)
        etype = element.get("type", "")

        if etype == "heading":
            page["headings"].append(_parse_heading(element))

        elif etype == "paragraph":
            text = element.get("content", "")
            if not text:
                text = _text_from_kids(element.get("kids", []))
            if text and not element.get("hidden text"):
                page["paragraphs"].append(text)

        elif etype == "list":
            page["lists"].append(_parse_list(element))

        elif etype == "table":
            page["tables"].append(_parse_table(element))
            page["has_tables"] = True

        elif etype == "caption":
            page["captions"].append(_parse_caption(element))

        elif etype == "header":
            text = _parse_header_footer(element)
            if text:
                page["headers"].append(text)

        elif etype == "footer":
            text = _parse_header_footer(element)
            if text:
                page["footers"].append(text)

        elif etype == "text block":
            text = _text_from_kids(element.get("kids", []))
            if text:
                page["paragraphs"].append(text)

    return {
        "file": Path(pdf_path).name,
        "total_pages": raw.get("number of pages", len(pages_map)),
        "metadata": metadata,
        "pages": [pages_map[p] for p in sorted(pages_map)],
    }


def parse_pdf_to_file(pdf_path: str, output_dir: str = "output/") -> str:
    """Parse PDF and write structured JSON. Returns output file path."""
    result = parse_pdf(pdf_path, output_dir)
    out_path = Path(output_dir) / f"{Path(pdf_path).stem}_parsed.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return str(out_path)


# ---------------------------------------------------------------------------
# CLI / quick preview
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    pdf = sys.argv[1] if len(sys.argv) > 1 else "496_Options Elite 2_2003.pdf"
    out = parse_pdf_to_file(pdf)
    print(f"Saved: {out}")

    with open(out, encoding="utf-8") as f:
        data = json.load(f)

    print(f"\nFile : {data['file']}")
    print(f"Pages: {data['total_pages']}")
    print(f"Meta : {data['metadata']}\n")

    for page in data["pages"][:5]:
        print(f"--- Page {page['page_number']} ---")
        print(f"  Headings  : {len(page['headings'])}")
        print(f"  Paragraphs: {len(page['paragraphs'])}")
        print(f"  Lists     : {len(page['lists'])}")
        print(f"  Tables    : {len(page['tables'])}")
        for i, t in enumerate(page["tables"]):
            print(f"    [{i+1}] {t['rows']}r x {t['columns']}c  headers={t['headers']}")
            if t["data"]:
                print(f"         first row={t['data'][0]}")
        print(f"  Captions  : {[c['text'][:60] for c in page['captions']]}")
        print()
