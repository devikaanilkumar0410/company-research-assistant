import os
import uuid
import tempfile
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from reportlab.lib.styles import getSampleStyleSheet


def safe(text):
    """
    ReportLab's Paragraph parses its content as mini-XML/HTML, so raw
    company text containing '&', '<', '>' (common in taglines like
    "R&D" or "<Company> Inc.") can silently break rendering or raise.
    Escape everything before it goes into a Paragraph.
    """
    return escape(str(text or ""))


def generate_pdf(report, filename=None):

    if filename is None:
        # Unique per report so concurrent users (or repeated regenerations
        # in the same session) never overwrite each other's file.
        filename = os.path.join(
            tempfile.gettempdir(),
            f"company_report_{uuid.uuid4().hex}.pdf"
        )

    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(filename)

    story = []

    story.append(
        Paragraph("<b>AI Company Research Report</b>", styles["Title"])
    )

    story.append(Spacer(1, 20))

    fields = [
        ("Company", report.get("company_name", "")),
        ("Website", report.get("website", "")),
        ("Phone", report.get("phone", "")),
        ("Address", report.get("address", "")),
        ("Industry", report.get("industry", "")),
    ]

    for title, value in fields:

        story.append(
            Paragraph(f"<b>{safe(title)}</b>", styles["Heading2"])
        )

        story.append(
            Paragraph(safe(value), styles["BodyText"])
        )

        story.append(Spacer(1, 10))

    story.append(
        Paragraph("<b>Company Summary</b>", styles["Heading2"])
    )

    story.append(
        Paragraph(safe(report.get("summary", "")), styles["BodyText"])
    )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph("<b>Products / Services</b>", styles["Heading2"])
    )

    for item in report.get("products_services", []):

        story.append(
            Paragraph(f"• {safe(item)}", styles["BodyText"])
        )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph("<b>AI Generated Pain Points</b>", styles["Heading2"])
    )

    for item in report.get("pain_points", []):

        story.append(
            Paragraph(f"• {safe(item)}", styles["BodyText"])
        )

    story.append(Spacer(1, 20))

    story.append(
        Paragraph("<b>Competitors</b>", styles["Heading2"])
    )

    for competitor in report.get("competitors", []):

        story.append(
            Paragraph(
                f"<b>{safe(competitor.get('name', 'Unknown'))}</b>",
                styles["BodyText"]
            )
        )

        story.append(
            Paragraph(
                safe(competitor.get("website", "")),
                styles["BodyText"]
            )
        )

        story.append(
            Paragraph(
                safe(competitor.get("reason", "")),
                styles["BodyText"]
            )
        )

        story.append(Spacer(1, 10))

    doc.build(story)

    return filename