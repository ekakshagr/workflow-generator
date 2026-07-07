import datetime
import logging
import time
from pathlib import Path
from typing import Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Flowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Group

from config import PipelineError
from schemas import Graph, WorkflowKnowledge, NodePosition

logger = logging.getLogger("pipeline.presentation.pdf_generator")

class PDFGenerationError(PipelineError):
    """Raised when PDF generation fails."""
    pass

class HRFlowable(Flowable):
    """A clean horizontal rule flowable for section separation."""
    def __init__(self, width: float, thickness: float = 1.0, color: colors.Color = colors.HexColor('#e2e8f0')):
        super().__init__()
        self.width = width
        self.thickness = thickness
        self.color = color

    def wrap(self, availWidth, availHeight):
        return self.width, self.thickness + 10

    def draw(self):
        self.canv.saveState()
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, 5, self.width, 5)
        self.canv.restoreState()

def build_vector_flowchart(graph: Graph, knowledge: WorkflowKnowledge, positions: Dict[str, NodePosition]) -> Drawing:
    """
    Renders the workflow graph as a ReportLab vector Drawing.
    Uses pre-calculated coordinates and handles scale to fit A4 width.
    """
    if not positions:
        raise ValueError("Positions dictionary cannot be empty.")

    # Calculate layout bounding box
    min_x = min(pos.x for pos in positions.values())
    max_x = max(pos.x for pos in positions.values())
    min_y = min(pos.y for pos in positions.values())
    max_y = max(pos.y for pos in positions.values())

    layout_w = max_x - min_x + 300  # horizontal bounds + padding
    layout_h = max_y - min_y + 200  # vertical bounds + padding

    # Target printable dimensions (A4 width 595.27 - 2*56.7 = 481.87)
    printable_w = 481.87
    printable_h = 700.0  # Allow some vertical spacing

    scale_x = printable_w / layout_w
    scale_y = printable_h / layout_h
    scale = min(1.0, scale_x, scale_y)

    drawing_w = printable_w
    drawing_h = layout_h * scale

    drawing = Drawing(drawing_w, drawing_h)
    g = Group()
    g.scale(scale, scale)

    # Shift layout space to center it
    dx = 150 - min_x
    dy = 100 - min_y
    g.translate(dx, dy)

    # Dictionary mapping step IDs to inverted Y coordinates
    # Since ReportLab has 0,0 at bottom-left and Dagre is top-down
    inverted_y = {}
    for node_id, pos in positions.items():
        y_shifted = pos.y - min_y + 100
        inverted_y[node_id] = layout_h - y_shifted

    node_w = 180.0
    node_h = 80.0

    # Determine in-degree/out-degree to find start/end nodes
    in_deg = {n.id: 0 for n in graph.nodes}
    out_deg = {n.id: 0 for n in graph.nodes}
    for e in graph.edges:
        if e.to in in_deg:
            in_deg[e.to] += 1
        if e.from_node in out_deg:
            out_deg[e.from_node] += 1

    # 1. Draw Edges
    for edge in graph.edges:
        if edge.from_node not in positions or edge.to not in positions:
            continue
        
        ax, ay_rep = positions[edge.from_node].x, inverted_y[edge.from_node]
        bx, by_rep = positions[edge.to].x, inverted_y[edge.to]

        # Draw line from bottom of A to top of B
        x1, y1 = ax, ay_rep - node_h / 2.0
        x2, y2 = bx, by_rep + node_h / 2.0

        dx_line = x2 - x1
        dy_line = y2 - y1
        length = (dx_line*dx_line + dy_line*dy_line)**0.5

        if length > 0:
            ux = dx_line / length
            uy = dy_line / length

            # Line
            line = Line(x1, y1, x2, y2)
            line.strokeColor = colors.HexColor("#64748b")
            line.strokeWidth = 1.5
            g.add(line)

            # Arrowhead
            arrow_w = 4
            arrow_l = 8
            bx_pt = x2 - ux * arrow_l
            by_pt = y2 - uy * arrow_l
            px1 = bx_pt - uy * arrow_w
            py1 = by_pt + ux * arrow_w
            px2 = bx_pt + uy * arrow_w
            py2 = by_pt - ux * arrow_w

            arrow = Polygon(points=[x2, y2, px1, py1, px2, py2])
            arrow.fillColor = colors.HexColor("#64748b")
            arrow.strokeColor = colors.HexColor("#64748b")
            g.add(arrow)

            # Label (Optional)
            if edge.label:
                mx = (x1 + x2) / 2.0
                my = (y1 + y2) / 2.0
                label = String(mx + 6, my - 2, edge.label, fontName='Helvetica', fontSize=8, fillColor=colors.HexColor('#64748b'), textAnchor='start')
                g.add(label)

    # 2. Draw Nodes
    for node in graph.nodes:
        if node.id not in positions:
            continue
        
        pos = positions[node.id]
        ry = inverted_y[node.id]

        # Determine node color role
        is_start = in_deg.get(node.id, 0) == 0
        is_end = out_deg.get(node.id, 0) == 0
        
        step_k = next((s for s in knowledge.steps if s.step_id == node.id), None)
        
        actor = step_k.actor if step_k else None

        bg_color = colors.HexColor("#1e293b")
        border_color = colors.HexColor("#475569")
        badge_bg = colors.HexColor("#334155")

        if is_start:
            bg_color = colors.HexColor("#064e3b")
            border_color = colors.HexColor("#059669")
            badge_bg = colors.HexColor("#047857")
        elif is_end:
            bg_color = colors.HexColor("#7f1d1d")
            border_color = colors.HexColor("#dc2626")
            badge_bg = colors.HexColor("#b91c1c")
        elif actor:
            bg_color = colors.HexColor("#1e1b4b")
            border_color = colors.HexColor("#4f46e5")
            badge_bg = colors.HexColor("#4338ca")

        # Node container rect
        rect = Rect(pos.x - node_w / 2.0, ry - node_h / 2.0, node_w, node_h, rx=8, ry=8)
        rect.fillColor = bg_color
        rect.strokeColor = border_color
        rect.strokeWidth = 2
        g.add(rect)

        # ID Badge
        badge_w, badge_h = 24.0, 12.0
        bx = pos.x - node_w / 2.0 + 8
        by = ry + node_h / 2.0 - 6
        badge = Rect(bx, by, badge_w, badge_h, rx=2, ry=2)
        badge.fillColor = badge_bg
        badge.strokeColor = border_color
        badge.strokeWidth = 0.5
        g.add(badge)

        badge_text = String(bx + badge_w / 2.0, by + 3.0, node.id, fontName='Helvetica-Bold', fontSize=8, fillColor=colors.HexColor('#ffffff'), textAnchor='middle')
        g.add(badge_text)

        # Action Label
        label_text = node.label
        if len(label_text) > 26:
            label_text = label_text[:23] + "..."

        if actor:
            action_y = ry + 4
            g.add(String(pos.x, action_y, label_text, fontName='Helvetica-Bold', fontSize=9, fillColor=colors.HexColor('#f8fafc'), textAnchor='middle'))
            g.add(String(pos.x, ry - 12, actor, fontName='Helvetica-Oblique', fontSize=8, fillColor=colors.HexColor('#94a3b8'), textAnchor='middle'))
        else:
            action_y = ry - 2
            g.add(String(pos.x, action_y, label_text, fontName='Helvetica-Bold', fontSize=9, fillColor=colors.HexColor('#f8fafc'), textAnchor='middle'))

    drawing.add(g)
    return drawing

def generate_pdf(graph: Graph, knowledge: WorkflowKnowledge, positions: Dict[str, NodePosition], output_path: Path) -> Path:
    """
    Builds the structured vector PDF in outputs/workflow.pdf.
    """
    start_time = time.time()
    logger.info("Starting PDF generation...")

    try:
        # Document Setup
        margin = 56.7  # 2 cm in points (1 inch = 72 points)
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=margin,
            rightMargin=margin,
            topMargin=margin,
            bottomMargin=margin
        )

        styles = getSampleStyleSheet()

        # Custom paragraph styles to match spec (A4 layout rules)
        title_style = ParagraphStyle(
            'CoverTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=30,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=15
        )
        meta_style = ParagraphStyle(
            'CoverMeta',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#475569')
        )
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#1e293b'),
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )
        subheading_style = ParagraphStyle(
            'SubSectionHeading',
            parent=styles['Heading3'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#334155'),
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True
        )
        body_style = ParagraphStyle(
            'BodyRegular',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155'),
            spaceAfter=8
        )
        bullet_style = ParagraphStyle(
            'BulletRegular',
            parent=body_style,
            leftIndent=15,
            firstLineIndent=-10,
            spaceAfter=4
        )

        story = []

        # --- Page 1: Cover ---
        story.append(Spacer(1, 150))
        story.append(Paragraph(knowledge.workflow_name, title_style))
        story.append(HRFlowable(width=481.87, thickness=2, color=colors.HexColor('#3b82f6')))
        story.append(Spacer(1, 15))
        # Convert date to IST timezone
        dt = datetime.datetime.fromisoformat(knowledge.generated_at.replace("Z", "+00:00"))
        ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
        ist_time = dt.astimezone(ist_tz)
        gen_time = ist_time.strftime("%Y-%m-%d %H:%M:%S IST")
        story.append(Paragraph(f"Generated At: {gen_time}", meta_style))
        story.append(Paragraph("System: Document-to-Workflow Pipeline", meta_style))
        story.append(PageBreak())

        # --- Page 2: Workflow Overview Table ---
        story.append(Paragraph("Workflow Overview", heading_style))
        story.append(Spacer(1, 10))

        # Setup Table Data
        table_data = [["Step", "Action", "Actor", "Input", "Output"]]
        for step in knowledge.steps:
            # Map workflow JSON equivalents if possible
            # step.activities etc
            # Find the original step actor/inputs from the knowledge
            # Let's map it safely
            table_data.append([
                step.step_id,
                step.title,
                step.actor or "N/A",
                step.related_documents[0] if step.related_documents else "N/A",
                step.possible_outcomes[0] if step.possible_outcomes else "N/A"
            ])

        # A4 printable area width is 481.87
        col_widths = [45, 150, 90, 95, 101.87]
        overview_table = Table(table_data, colWidths=col_widths)
        overview_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#334155')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
        ]))
        story.append(overview_table)
        story.append(PageBreak())

        # --- Page 3: Flowchart Diagram ---
        story.append(Paragraph("Visual Workflow Flowchart", heading_style))
        story.append(Spacer(1, 15))
        flowchart_drawing = build_vector_flowchart(graph, knowledge, positions)
        story.append(flowchart_drawing)
        story.append(PageBreak())

        # --- Pages 4+: Step Detail Cards ---
        story.append(Paragraph("Step Execution Details", heading_style))
        story.append(HRFlowable(width=481.87, thickness=1, color=colors.HexColor('#cbd5e1')))
        story.append(Spacer(1, 10))

        for step in knowledge.steps:
            story.append(Paragraph(f"{step.step_id}: {step.title}", subheading_style))
            story.append(Paragraph(f"<b>Summary:</b> {step.summary}", body_style))
            story.append(Paragraph(f"<b>Description:</b> {step.description}", body_style))
            
            if step.purpose:
                story.append(Paragraph(f"<b>Purpose:</b> {step.purpose}", body_style))

            # Helper for bullet points
            def add_bullets(title_text, items):
                if items:
                    story.append(Paragraph(f"<b>{title_text}:</b>", body_style))
                    for item in items:
                        story.append(Paragraph(f"&bull; {item}", bullet_style))

            add_bullets("Activities", step.activities)
            add_bullets("Possible Outcomes", step.possible_outcomes)
            add_bullets("Important Notes", step.important_notes)
            add_bullets("Related Documents", step.related_documents)

            story.append(Spacer(1, 10))
            story.append(HRFlowable(width=481.87, thickness=0.5, color=colors.HexColor('#e2e8f0')))
            story.append(Spacer(1, 10))

        # Build document
        doc.build(story)
        logger.info("PDF document built successfully.")

    except Exception as e:
        logger.error(f"Failed to generate PDF: {e}")
        raise PDFGenerationError(f"PDF generation failed: {e}")

    file_size = output_path.stat().st_size
    duration = time.time() - start_time
    logger.info(f"PDF generation completed in {duration:.4f}s. Output file: {output_path} ({file_size} bytes).")
    return output_path
