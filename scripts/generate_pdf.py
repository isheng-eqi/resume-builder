"""
Resume PDF Generator
====================
Converts a resume HTML file to A4 PDF using Playwright headless Chromium.

Usage:
    python scripts/generate_pdf.py <html_path> [output_path]

Examples:
    python scripts/generate_pdf.py resume.html
    python scripts/generate_pdf.py resume.html 我的简历.pdf

Notes:
    - Works on Windows where WeasyPrint fails due to GTK deps
    - Handles Chinese filename encoding issues transparently
    - Requires: pip install playwright && playwright install chromium
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path


def generate_pdf(html_path: str, output_path: str = None) -> str:
    """
    Convert HTML resume to A4 PDF.

    Args:
        html_path: Path to the HTML file (can contain Chinese chars)
        output_path: Desired output PDF path. If None, derives from HTML filename.
                     If contains Chinese chars, uses a 2-step rename to avoid
                     Playwright's GBK encoding bug on Windows.

    Returns:
        Absolute path to the generated PDF file.
    """
    html_path = os.path.abspath(html_path)
    if not os.path.exists(html_path):
        raise FileNotFoundError(f"HTML file not found: {html_path}")

    if output_path is None:
        base = os.path.splitext(os.path.basename(html_path))[0]
        output_path = os.path.join(os.path.dirname(html_path), f"{base}.pdf")

    output_path = os.path.abspath(output_path)

    # On Windows, Playwright's page.pdf() fails with Chinese characters in path.
    # Strategy: always write to a safe temp name, then rename.
    safe_tmp = os.path.join(
        os.path.dirname(output_path),
        f"_resume_tmp_{os.getpid()}.pdf"
    )

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('file:///' + html_path.replace(os.sep, '/'), wait_until='networkidle')
        page.pdf(
            path=safe_tmp,
            format='A4',
            print_background=True,
            margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'}
        )
        browser.close()

    # Rename to final path
    try:
        os.remove(output_path)
    except (FileNotFoundError, PermissionError):
        pass

    try:
        os.rename(safe_tmp, output_path)
    except (PermissionError, OSError):
        # If rename fails (e.g. file locked), keep the tmp name and warn
        alt = os.path.join(
            os.path.dirname(output_path),
            f"resume_{os.getpid()}.pdf"
        )
        os.rename(safe_tmp, alt)
        print(f"⚠ Could not rename to {output_path} (file may be open)")
        print(f"  PDF saved as: {alt}")
        return alt

    print(f"✅ PDF saved: {output_path}")
    return output_path


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    html = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    generate_pdf(html, out)
