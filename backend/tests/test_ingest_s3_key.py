"""Tests that ingest_node constructs the correct doc_id-prefixed S3 key."""
from src.agent.nodes.ingest import _build_parse_key


def test_pdf_key_already_has_session_prefix_unchanged():
    """If the s3_key already starts with session_id, return as-is."""
    key = _build_parse_key(
        s3_key="sess-123/file.pdf", session_id="sess-123", doc_type="pdf"
    )
    assert key == "sess-123/file.pdf"


def test_pdf_key_without_session_prefix_gets_prefixed():
    """If the s3_key lacks the session_id prefix, prepend it."""
    key = _build_parse_key(
        s3_key="uploads/abc/file.pdf", session_id="sess-123", doc_type="pdf"
    )
    assert "sess-123" in key
    assert key.endswith("file.pdf")


def test_excel_key_unchanged():
    """Excel key is passed as-is (no session_id prefix needed)."""
    key = _build_parse_key(
        s3_key="uploads/abc/file.xlsx", session_id="sess-123", doc_type="excel"
    )
    assert key == "uploads/abc/file.xlsx"


def test_pdf_key_already_prefixed_not_double_prefixed():
    """session_id prefix is not added twice."""
    key = _build_parse_key(
        s3_key="thread-abc/rates.pdf", session_id="thread-abc", doc_type="pdf"
    )
    assert key.count("thread-abc") == 1
