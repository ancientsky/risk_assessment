"""HTML report -> PDF using a locally installed Chromium-family browser.

No Python dependency is added: the report's own print stylesheet (A4, cover
page, page numbers) does the layout and the browser prints it headlessly.
Set EPI_RISK_CHROME to the browser executable if it is not found automatically.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CANDIDATES = (
    "chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome", "msedge", "microsoft-edge",
)
KNOWN_PATHS = (
    "/opt/pw-browsers/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


class PdfError(RuntimeError):
    pass


def find_browser() -> str:
    env = os.environ.get("EPI_RISK_CHROME")
    if env:
        if Path(env).exists() or shutil.which(env):
            return env
        raise PdfError(f"EPI_RISK_CHROME 指定之瀏覽器不存在：{env}")
    for name in CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    for p in KNOWN_PATHS:
        if Path(p).exists():
            return p
    raise PdfError(
        "找不到 Chrome／Chromium／Edge，無法輸出 PDF。請安裝其一，或以環境變數 EPI_RISK_CHROME 指定執行檔路徑；"
        "亦可開啟 HTML 報告後按「列印／存 PDF」。"
    )


def html_to_pdf(html_path: str | Path, pdf_path: str | Path, *, timeout: int = 120) -> Path:
    """Print ``html_path`` to ``pdf_path`` (A4; layout comes from the report's print CSS)."""
    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    if not html_path.exists():
        raise PdfError(f"找不到 HTML 報告：{html_path}")
    browser = find_browser()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="epi-risk-pdf-") as profile:
        cmd = [
            browser, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
            f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
            "--disable-component-update", "--disable-sync", "--disable-extensions", "--no-pdf-header-footer",
            "--virtual-time-budget=5000", f"--print-to-pdf={pdf_path}",
            html_path.as_uri() + "#print",  # "#print" tells the page script to expand collapsed sections
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise PdfError(f"瀏覽器輸出 PDF 逾時（{timeout} 秒）") from e
        except OSError as e:
            raise PdfError(f"無法執行瀏覽器 {browser}：{e}") from e
    if proc.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise PdfError(f"瀏覽器輸出 PDF 失敗（結束碼 {proc.returncode}）：{(proc.stderr or '').strip()[-400:]}")
    return pdf_path
