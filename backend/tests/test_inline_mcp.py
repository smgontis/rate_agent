"""Tests for inline MCP server tools (PDF + Excel)."""
import pytest
import openpyxl


@pytest.fixture
def sample_xlsx(tmp_path):
    """Create a minimal Excel file for testing."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rates"
    ws.append(["Age", "Gender", "Rate"])
    ws.append([25, "M", 0.001])
    ws.append([25, "F", 0.0008])
    ws.append([30, "M", 0.0015])
    path = str(tmp_path / "test_rates.xlsx")
    wb.save(path)
    return path


def test_get_workbook_metadata(sample_xlsx):
    from src.agent.tools.inline_mcp_server import get_workbook_metadata_inline
    result = get_workbook_metadata_inline(sample_xlsx)
    assert result["filename"] == "test_rates.xlsx"
    assert len(result["sheets"]) == 1
    assert result["sheets"][0]["name"] == "Rates"
    assert result["sheets"][0]["rows"] == 4  # header + 3 data rows


def test_read_data_from_excel(sample_xlsx):
    from src.agent.tools.inline_mcp_server import read_data_from_excel_inline
    rows = read_data_from_excel_inline(sample_xlsx, "Rates")
    assert len(rows) == 3
    assert rows[0]["Age"] == 25
    assert rows[0]["Gender"] == "M"
    assert float(rows[0]["Rate"]) == pytest.approx(0.001)


def test_get_merged_cells_empty(sample_xlsx):
    from src.agent.tools.inline_mcp_server import get_merged_cells_inline
    result = get_merged_cells_inline(sample_xlsx, "Rates")
    assert result == []


def test_read_data_from_excel_missing_sheet(sample_xlsx):
    from src.agent.tools.inline_mcp_server import read_data_from_excel_inline
    result = read_data_from_excel_inline(sample_xlsx, "NonExistent")
    assert len(result) == 1
    assert result[0].get("isError") is True


def test_pdf_cache_store_and_list_tables():
    from src.agent.tools.inline_mcp_server import store_pdf_cache, list_tables
    tables = [
        {"page_number": 1, "rows": 3, "columns": 2, "headers": ["Age", "Rate"], "data": [[25, 0.001]]},
    ]
    store_pdf_cache("test_doc_id", tables, total_pages=1)
    result = list_tables(doc_id="test_doc_id")
    assert len(result) == 1
    assert result[0]["table_id"] == 0
    assert result[0]["page"] == 1


def test_pdf_cache_missing_doc():
    from src.agent.tools.inline_mcp_server import list_tables
    result = list_tables(doc_id="missing_doc")
    assert len(result) == 1
    assert result[0].get("isError") is True


def test_excel_cache_store_and_get_metadata(sample_xlsx):
    from src.agent.tools.inline_mcp_server import store_excel_cache, get_workbook_metadata
    store_excel_cache("thread/inputs/test_rates.xlsx", sample_xlsx)
    result = get_workbook_metadata(s3_key="thread/inputs/test_rates.xlsx")
    assert result["filename"] == "test_rates.xlsx"
    assert len(result["sheets"]) == 1
