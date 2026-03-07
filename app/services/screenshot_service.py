"""Screenshot service using Playwright and Pygments."""
import uuid
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Browser, Playwright
from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer, guess_lexer_for_filename
from pygments.formatters import HtmlFormatter
from pygments.util import ClassNotFound

from app.config import settings


class ScreenshotService:
    """Service for generating code screenshots."""

    def __init__(self):
        """Initialize the screenshot service."""
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None

    async def start(self):
        """Start Playwright browser instance."""
        if not self.playwright:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch()

    async def stop(self):
        """Stop Playwright browser instance."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    def create_highlighted_html(
        self,
        code: str,
        language: Optional[str] = None,
        file_path: Optional[str] = None,
        theme: str = 'monokai',
        line_numbers: bool = True,
        highlight_lines: Optional[list[int]] = None
    ) -> str:
        """Create syntax-highlighted HTML from code."""
        # Determine lexer
        lexer = None
        try:
            if language:
                lexer = get_lexer_by_name(language)
            elif file_path:
                lexer = guess_lexer_for_filename(file_path, code)
        except ClassNotFound:
            pass

        if not lexer:
            try:
                lexer = guess_lexer(code)
            except ClassNotFound:
                # Fallback to text
                lexer = get_lexer_by_name('text')

        # Create formatter
        formatter_options = {
            'style': theme,
            'full': False,  # We'll wrap it ourselves
            'cssclass': 'code-highlight',
        }

        if line_numbers:
            formatter_options['linenos'] = 'table'

        if highlight_lines:
            formatter_options['hl_lines'] = highlight_lines

        formatter = HtmlFormatter(**formatter_options)

        # Generate highlighted code
        highlighted_code = highlight(code, lexer, formatter)

        # Get CSS for the theme
        css = formatter.get_style_defs('.code-highlight')

        # Create complete HTML with styling
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    margin: 0;
                    padding: 20px;
                    background: #272822;
                    font-family: 'Fira Code', 'Monaco', 'Consolas', 'Courier New', monospace;
                    font-size: 14px;
                    line-height: 1.5;
                }}
                .container {{
                    background: #272822;
                    border-radius: 8px;
                    overflow: hidden;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
                }}
                .file-header {{
                    background: #1e1e1e;
                    color: #d4d4d4;
                    padding: 12px 20px;
                    font-size: 13px;
                    font-family: 'Fira Code', monospace;
                    border-bottom: 1px solid #404040;
                }}
                .code-wrapper {{
                    padding: 20px;
                    overflow-x: auto;
                }}
                {css}
                .code-highlight {{
                    background: transparent !important;
                    font-size: 14px;
                }}
                .code-highlight .linenos {{
                    background: #1e1e1e;
                    color: #666;
                    padding-right: 15px;
                    border-right: 1px solid #404040;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                {f'<div class="file-header">{file_path}</div>' if file_path else ''}
                <div class="code-wrapper">
                    {highlighted_code}
                </div>
            </div>
        </body>
        </html>
        """

        return html

    async def generate_screenshot(
        self,
        code: str,
        language: Optional[str] = None,
        file_path: Optional[str] = None,
        output_path: Optional[Path] = None,
        theme: str = 'monokai',
        line_numbers: bool = True,
        highlight_lines: Optional[list[int]] = None
    ) -> Path:
        """Generate a screenshot of syntax-highlighted code."""
        # Ensure browser is started
        if not self.browser:
            await self.start()

        # Generate HTML
        html = self.create_highlighted_html(
            code=code,
            language=language,
            file_path=file_path,
            theme=theme,
            line_numbers=line_numbers,
            highlight_lines=highlight_lines
        )

        # Determine output path
        if not output_path:
            filename = f"{uuid.uuid4()}.png"
            output_path = settings.SCREENSHOTS_DIR / filename

        # Create page and screenshot
        page = await self.browser.new_page(
            viewport={'width': 1200, 'height': 800},
            device_scale_factor=2  # Retina quality
        )

        await page.set_content(html)

        # Screenshot the container
        container = await page.query_selector('.container')
        if container:
            await container.screenshot(
                path=str(output_path),
                type='png'
            )
        else:
            # Fallback to full page
            await page.screenshot(
                path=str(output_path),
                type='png',
                full_page=True
            )

        await page.close()

        return output_path


# Singleton instance
screenshot_service = ScreenshotService()
