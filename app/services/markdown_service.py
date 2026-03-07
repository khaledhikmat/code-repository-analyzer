"""Markdown report generation service."""
import base64
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import settings


class MarkdownReport:
    """Class for generating Markdown reports."""

    def __init__(self, title: Optional[str] = None):
        """Initialize the report."""
        self.sections: list[str] = []
        if title:
            self.add_heading(title, level=1)
            self.add_text(f"*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")

    def add_heading(self, text: str, level: int = 1):
        """Add a heading to the report."""
        self.sections.append(f"{'#' * level} {text}\n\n")

    def add_text(self, text: str):
        """Add plain text to the report."""
        self.sections.append(f"{text}\n\n")

    def add_code_block(self, code: str, language: str = ""):
        """Add a code block to the report."""
        self.sections.append(f"```{language}\n{code}\n```\n\n")

    def add_image_local(self, path: Path, alt: str = "Screenshot"):
        """Add an image reference (local path)."""
        self.sections.append(f"![{alt}]({path})\n\n")

    def add_image_base64(self, path: Path, alt: str = "Screenshot"):
        """Add an image embedded as base64 (self-contained)."""
        try:
            with open(path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode()
            self.sections.append(f"![{alt}](data:image/png;base64,{image_data})\n\n")
        except Exception as e:
            self.add_text(f"*Error loading image: {e}*")

    def add_horizontal_rule(self):
        """Add a horizontal rule."""
        self.sections.append("---\n\n")

    def add_qa_pair(
        self,
        question: str,
        answer: str,
        code_blocks: Optional[list[dict]] = None,
        screenshots: Optional[list[Path]] = None,
        embed_images: bool = True
    ):
        """Add a Q&A pair with optional code and screenshots."""
        self.add_heading(f"Q: {question}", level=3)
        self.add_text(f"**Answer:**\n\n{answer}")

        # Add code blocks if present
        if code_blocks:
            for i, block in enumerate(code_blocks):
                if block.get('file_path'):
                    self.add_text(f"*File: `{block['file_path']}`*")
                self.add_code_block(block['code'], block.get('language', ''))

        # Add screenshots if present
        if screenshots:
            for i, screenshot_path in enumerate(screenshots):
                if embed_images:
                    self.add_image_base64(screenshot_path, f"Code screenshot {i+1}")
                else:
                    self.add_image_local(screenshot_path, f"Code screenshot {i+1}")

        self.add_horizontal_rule()

    def add_list(self, items: list[str], ordered: bool = False):
        """Add a list to the report."""
        for i, item in enumerate(items):
            if ordered:
                self.sections.append(f"{i+1}. {item}\n")
            else:
                self.sections.append(f"- {item}\n")
        self.sections.append("\n")

    def add_table(self, headers: list[str], rows: list[list[str]]):
        """Add a table to the report."""
        # Headers
        self.sections.append("| " + " | ".join(headers) + " |\n")
        # Separator
        self.sections.append("| " + " | ".join(["---"] * len(headers)) + " |\n")
        # Rows
        for row in rows:
            self.sections.append("| " + " | ".join(row) + " |\n")
        self.sections.append("\n")

    def generate(self) -> str:
        """Generate the complete Markdown content."""
        return "".join(self.sections)

    def save(self, filepath: Path) -> Path:
        """Save the report to a file."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(self.generate())
        return filepath


class ReportGenerator:
    """Service for generating comprehensive reports."""

    @staticmethod
    def generate_session_report(
        session_id: str,
        repo_url: str,
        qa_history: list[dict],
        screenshots_dict: dict[str, list[Path]],
        embed_images: bool = True
    ) -> Path:
        """Generate a complete session report."""
        report = MarkdownReport(title="Repository Analysis Report")

        # Add metadata
        report.add_heading("Repository Information", level=2)
        report.add_list([
            f"**Repository URL:** {repo_url}",
            f"**Session ID:** {session_id}",
            f"**Total Questions:** {len(qa_history)}"
        ])

        report.add_horizontal_rule()

        # Add Q&A sections
        report.add_heading("Analysis Questions and Answers", level=2)

        for i, qa in enumerate(qa_history):
            question = qa.get('question', 'N/A')
            answer = qa.get('answer', 'N/A')
            code_blocks = qa.get('code_blocks', [])

            # Get screenshots for this Q&A
            screenshots = screenshots_dict.get(str(i), [])

            report.add_qa_pair(
                question=question,
                answer=answer,
                code_blocks=code_blocks,
                screenshots=screenshots,
                embed_images=embed_images
            )

        # Save report
        filename = f"report_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        output_path = settings.REPORTS_DIR / filename

        return report.save(output_path)


# Singleton instance
report_generator = ReportGenerator()
