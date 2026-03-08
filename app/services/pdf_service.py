"""PDF report generation service using xhtml2pdf."""
from pathlib import Path
from typing import Optional
import markdown2
from xhtml2pdf import pisa
from datetime import datetime
from io import BytesIO


class PDFService:
    """Service for generating PDF reports from markdown content."""

    def __init__(self):
        """Initialize PDF service."""
        self.css_template = self._get_css_template()

    def _get_css_template(self) -> str:
        """Get CSS template for PDF styling."""
        return """
        @page {
            size: letter;
            margin: 1.5cm;
            @frame header {
                -pdf-frame-content: headerContent;
                top: 1cm;
                margin-left: 1.5cm;
                margin-right: 1.5cm;
                height: 1cm;
            }
            @frame footer {
                -pdf-frame-content: footerContent;
                bottom: 1cm;
                margin-left: 1.5cm;
                margin-right: 1.5cm;
                height: 1cm;
            }
        }

        body {
            font-family: Arial, Helvetica, sans-serif;
            line-height: 1.6;
            color: #333;
            font-size: 11pt;
            margin: 0;
            padding: 0;
        }

        h1 {
            color: #2563eb;
            font-size: 24pt;
            font-weight: 700;
            margin-top: 0;
            margin-bottom: 0.5em;
            page-break-after: avoid;
        }

        h2 {
            color: #2563eb;
            font-size: 18pt;
            font-weight: 600;
            margin-top: 1.2em;
            margin-bottom: 0.5em;
            page-break-after: avoid;
        }

        h3 {
            color: #1d4ed8;
            font-size: 14pt;
            font-weight: 600;
            margin-top: 1em;
            margin-bottom: 0.5em;
            page-break-after: avoid;
        }

        p {
            margin-bottom: 0.8em;
        }

        code {
            background-color: #f5f5f5;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: Courier, monospace;
            font-size: 9pt;
            color: #d63384;
        }

        pre {
            background-color: #f5f5f5;
            padding: 12px;
            border-radius: 6px;
            border-left: 4px solid #2563eb;
            overflow-x: auto;
            page-break-inside: avoid;
            margin: 1em 0;
            font-family: Courier, monospace;
            font-size: 9pt;
            line-height: 1.4;
        }

        pre code {
            background: transparent;
            padding: 0;
            color: #333;
        }

        img {
            max-width: 100%;
            height: auto;
            display: block;
            margin: 1em 0;
            page-break-inside: avoid;
            border: 1px solid #e5e7eb;
            border-radius: 6px;
        }

        ul, ol {
            margin: 0.8em 0;
            padding-left: 2em;
        }

        li {
            margin-bottom: 0.4em;
        }

        blockquote {
            margin: 1em 0;
            padding: 0.5em 1em;
            border-left: 4px solid #e5e7eb;
            background-color: #f9fafb;
            font-style: italic;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin: 1em 0;
            page-break-inside: avoid;
        }

        th, td {
            border: 1px solid #e5e7eb;
            padding: 8px 12px;
            text-align: left;
        }

        th {
            background-color: #f5f5f5;
            font-weight: 600;
        }

        a {
            color: #2563eb;
            text-decoration: none;
        }

        .metadata {
            color: #6b7280;
            font-size: 9pt;
            margin-bottom: 2em;
            padding-bottom: 1em;
            border-bottom: 2px solid #e5e7eb;
        }

        .question-section {
            margin-top: 2em;
            page-break-inside: avoid;
        }

        .question {
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 0.5em;
            font-size: 12pt;
        }

        .answer {
            margin-left: 1em;
            margin-bottom: 1.5em;
        }

        .header-text {
            text-align: center;
            font-size: 9pt;
            color: #666;
            border-bottom: 1px solid #e5e7eb;
            padding-bottom: 5px;
        }

        .footer-text {
            text-align: center;
            font-size: 9pt;
            color: #666;
            border-top: 1px solid #e5e7eb;
            padding-top: 5px;
        }
        """

    def _convert_markdown_to_html(self, markdown_content: str) -> str:
        """Convert markdown to HTML.

        Args:
            markdown_content: Markdown text to convert

        Returns:
            HTML string
        """
        # Use markdown2 with extras for better formatting
        html_content = markdown2.markdown(
            markdown_content,
            extras=[
                "fenced-code-blocks",
                "tables",
                "code-friendly",
                "break-on-newline",
                "cuddled-lists"
            ]
        )
        return html_content

    def _wrap_html(self, body_html: str, title: str = "Repository Analysis Report") -> str:
        """Wrap HTML content in a complete HTML document.

        Args:
            body_html: HTML body content
            title: Document title

        Returns:
            Complete HTML document
        """
        current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        {self.css_template}
    </style>
</head>
<body>
    <div id="headerContent">
        <div class="header-text">{title}</div>
    </div>

    <h1>{title}</h1>
    <div class="metadata">
        <p>Generated on: {current_date}</p>
    </div>
    {body_html}

    <div id="footerContent">
        <div class="footer-text">
            Page <pdf:pagenumber>
        </div>
    </div>
</body>
</html>"""

    async def generate_pdf(
        self,
        markdown_content: str,
        output_path: Path,
        title: str = "Repository Analysis Report"
    ) -> Path:
        """Generate PDF from markdown content.

        Args:
            markdown_content: Markdown formatted report content
            output_path: Path where PDF should be saved
            title: Report title for header and metadata

        Returns:
            Path to generated PDF file
        """
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert markdown to HTML
        body_html = self._convert_markdown_to_html(markdown_content)

        # Wrap in complete HTML document
        full_html = self._wrap_html(body_html, title)

        # Generate PDF using xhtml2pdf
        with open(output_path, 'wb') as pdf_file:
            # Convert HTML to PDF
            pisa_status = pisa.CreatePDF(
                full_html,
                dest=pdf_file,
                encoding='utf-8'
            )

            if pisa_status.err:
                raise Exception(f"PDF generation failed with {pisa_status.err} errors")

        return output_path


# Singleton instance
pdf_service = PDFService()
