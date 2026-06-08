"""
Tests for pdf-reader-mcp server tools.

Uses the in-process cache directly — no HTTP transport needed.
Mocks the opendataloader_pdf conversion step so tests run without the C library.
"""

from __future__ import annotations

from unittest.mock import patch

from src.server import (
    _cache,
    get_table_headers,
    get_table_metadata,
    get_table_rows,
    list_tables,
    parse_pdf,
    search_tables,
)

FAKE_PARSED = {
    "file": "test.pdf",
    "total_pages": 2,
    "metadata": {"author": None, "title": "Test", "creation_date": None, "modification_date": None},
    "pages": [
        {
            "page_number": 1,
            "has_tables": True,
            "headings": [],
            "paragraphs": [],
            "lists": [],
            "tables": [
                {
                    "id": "t1",
                    "rows": 4,
                    "columns": 3,
                    "headers": ["Age", "Male", "Female"],
                    "data": [
                        ["40", "0.0010", "0.0009"],
                        ["41", "0.0011", "0.0010"],
                        ["42", "0.0012", "0.0011"],
                    ],
                    "cell_data": [
                        [
                            {"text": "40", "bbox": [10, 20, 30, 40], "page": 1},
                            {"text": "0.0010", "bbox": [50, 20, 70, 40], "page": 1},
                            {"text": "0.0009", "bbox": [90, 20, 110, 40], "page": 1},
                        ],
                        [
                            {"text": "41", "bbox": [10, 50, 30, 70], "page": 1},
                            {"text": "0.0011", "bbox": [50, 50, 70, 70], "page": 1},
                            {"text": "0.0010", "bbox": [90, 50, 110, 70], "page": 1},
                        ],
                        [
                            {"text": "42", "bbox": [10, 80, 30, 100], "page": 1},
                            {"text": "0.0012", "bbox": [50, 80, 70, 100], "page": 1},
                            {"text": "0.0011", "bbox": [90, 80, 110, 100], "page": 1},
                        ],
                    ],
                    "previous_table_id": None,
                    "next_table_id": None,
                }
            ],
            "captions": [],
            "headers": [],
            "footers": [],
        },
        {
            "page_number": 2,
            "has_tables": True,
            "headings": [],
            "paragraphs": [],
            "lists": [],
            "tables": [
                {
                    "id": "t2",
                    "rows": 2,
                    "columns": 2,
                    "headers": ["Duration", "Rate"],
                    "data": [["1", "0.005"]],
                    "cell_data": [[
                        {"text": "1", "bbox": [10, 20, 30, 40], "page": 2},
                        {"text": "0.005", "bbox": [50, 20, 70, 40], "page": 2},
                    ]],
                    "previous_table_id": None,
                    "next_table_id": None,
                }
            ],
            "captions": [],
            "headers": [],
            "footers": [],
        },
    ],
}


def _mock_parse_pdf(path: str, output_dir: str = "output/", *, bbox_mode: bool = True) -> dict:
    return FAKE_PARSED


class TestParsePdf:
    def setup_method(self):
        _cache.clear()

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_parse_pdf_returns_doc_id(self, _mock_exists, _mock_parse):
        result = parse_pdf("/tmp/test.pdf")
        assert "doc_id" in result
        assert result["filename"] == "test.pdf"
        assert result["page_count"] == 2
        assert result["table_count"] == 2

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_list_tables(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        doc_id = r["doc_id"]
        tables = list_tables(doc_id)
        assert len(tables) == 2
        assert tables[0]["page"] == 1
        assert tables[0]["row_count"] == 4
        assert tables[1]["page"] == 2

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_get_table_headers(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        headers = get_table_headers(r["doc_id"], 0)
        assert len(headers) == 3
        assert headers[0]["value"] == "Age"
        assert headers[1]["value"] == "Male"

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_get_table_rows_pagination(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        rows = get_table_rows(r["doc_id"], 0, offset=0, limit=2)
        assert rows["total_rows"] == 3
        assert rows["returned"] == 2
        assert rows["rows"][0]["cells"][0]["value"] == "40"
        assert rows["rows"][0]["cells"][0]["bbox"] == [10, 20, 30, 40]

        rows2 = get_table_rows(r["doc_id"], 0, offset=2, limit=10)
        assert rows2["returned"] == 1
        assert rows2["rows"][0]["cells"][0]["value"] == "42"

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_get_table_metadata(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        meta = get_table_metadata(r["doc_id"], 0)
        assert meta["page"] == 1
        assert meta["col_count"] == 3

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_search_tables(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        results = search_tables(r["doc_id"], "Duration")
        assert len(results) == 1
        assert results[0]["table_id"] == 1

        results2 = search_tables(r["doc_id"], "Male")
        assert len(results2) == 1
        assert results2[0]["table_id"] == 0

    def test_unknown_doc_id(self):
        assert list_tables("nonexistent")[0]["error"]
        assert get_table_rows("nonexistent", 0)["error"]

    @patch("src.server._parse_pdf", side_effect=_mock_parse_pdf)
    @patch("src.server.Path.exists", return_value=True)
    def test_invalid_table_id(self, _mock_exists, _mock_parse):
        r = parse_pdf("/tmp/test.pdf")
        assert get_table_headers(r["doc_id"], 99)[0]["error"]
        assert get_table_rows(r["doc_id"], 99)["error"]

    def test_file_not_found(self):
        result = parse_pdf("/nonexistent/path.pdf")
        assert "error" in result
