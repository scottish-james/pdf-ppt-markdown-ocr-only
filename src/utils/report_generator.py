"""
Report generation utilities.
"""

from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from ..core.converter import ConversionResult, ConversionStatus


class ReportGenerator:
    """Generate conversion reports in various formats."""

    def generate_markdown_report(
            self,
            results: List[ConversionResult],
            output_path: Path
    ) -> None:
        """
        Generate a Markdown report of conversion results.

        Args:
            results: List of conversion results
            output_path: Path for the report file
        """
        successful = [r for r in results if r.status == ConversionStatus.SUCCESS]
        failed = [r for r in results if r.status == ConversionStatus.FAILED]

        total_pages = sum(r.page_count for r in successful)
        total_time = sum(r.processing_time for r in results)

        report = []
        report.append("# Document Conversion Report\n")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        report.append("\n## Summary\n")
        report.append(f"- Total Documents: {len(results)}")
        report.append(f"- Successful: {len(successful)}")
        report.append(f"- Failed: {len(failed)}")
        report.append(f"- Total Pages Processed: {total_pages}")
        report.append(f"- Total Processing Time: {total_time:.2f} seconds")

        if successful:
            report.append("\n## Successful Conversions\n")
            report.append("| Document | Output | Pages | Time (s) |")
            report.append("|----------|--------|-------|----------|")

            for result in successful:
                doc_name = result.source_path.name
                out_name = result.output_path.name if result.output_path else "N/A"
                report.append(
                    f"| {doc_name} | {out_name} | "
                    f"{result.page_count} | {result.processing_time:.2f} |"
                )

        if failed:
            report.append("\n## Failed Conversions\n")
            for result in failed:
                report.append(f"- **{result.source_path.name}**: {result.error_message}")

        output_path.write_text("\n".join(report), encoding='utf-8')

    def generate_json_report(
            self,
            results: List[ConversionResult],
            output_path: Path
    ) -> None:
        """
        Generate a JSON report of conversion results.

        Args:
            results: List of conversion results
            output_path: Path for the report file
        """
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total": len(results),
                "successful": sum(1 for r in results if r.status == ConversionStatus.SUCCESS),
                "failed": sum(1 for r in results if r.status == ConversionStatus.FAILED),
            },
            "results": [
                {
                    "source": str(r.source_path),
                    "output": str(r.output_path) if r.output_path else None,
                    "status": r.status.value,
                    "pages": r.page_count,
                    "processing_time": r.processing_time,
                    "error": r.error_message,
                    "metadata": r.metadata
                }
                for r in results
            ]
        }

        import json
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2)