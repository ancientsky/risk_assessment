import pytest

from epi_risk_agent import pdf
from epi_risk_agent.cli import main


def _browser_available() -> bool:
    try:
        pdf.find_browser()
        return True
    except pdf.PdfError:
        return False


def test_find_browser_rejects_missing_override(monkeypatch):
    monkeypatch.setenv("EPI_RISK_CHROME", "/nonexistent/chrome-binary")
    with pytest.raises(pdf.PdfError):
        pdf.find_browser()


def test_html_to_pdf_missing_html(tmp_path):
    with pytest.raises(pdf.PdfError):
        pdf.html_to_pdf(tmp_path / "nope.html", tmp_path / "out.pdf")


def test_report_has_print_cover_and_page_rule(example_path, tmp_path):
    out = tmp_path / "r.html"
    assert main(["render", str(example_path), "-o", str(out)]) == 0
    html = out.read_text(encoding="utf-8")
    assert 'class="print-cover"' in html and "@page" in html and "counter(pages)" in html
    assert 'location.hash === "#print"' in html


@pytest.mark.skipif(not _browser_available(), reason="no Chromium-family browser installed")
def test_render_with_pdf_flag(example_path, tmp_path):
    out = tmp_path / "r.html"
    assert main(["render", str(example_path), "-o", str(out), "--pdf"]) == 0
    data = (tmp_path / "r.pdf").read_bytes()
    assert data[:5] == b"%PDF-" and len(data) > 50_000
