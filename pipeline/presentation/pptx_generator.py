import datetime
import logging
import time
from pathlib import Path
from typing import Dict

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN

from config import PipelineError
from schemas import Graph, WorkflowKnowledge, NodePosition

logger = logging.getLogger("pipeline.presentation.pptx_generator")

class PPTXGenerationError(PipelineError):
    """Raised when PPTX generation fails."""
    pass

def generate_pptx(graph: Graph, knowledge: WorkflowKnowledge, positions: Dict[str, NodePosition], output_path: Path) -> Path:
    """
    Generates the structured editable PowerPoint file in outputs/workflow.pptx.
    """
    start_time = time.time()
    logger.info("Starting PPTX generation...")

    try:
        prs = Presentation()
        
        # Set 16:9 widescreen dimensions (13.333 in x 7.5 in)
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        # Standard layouts: 0=Title, 5=Title Only, 6=Blank
        title_layout = prs.slide_layouts[0]
        blank_layout = prs.slide_layouts[6]

        # ----------------------------------------------------
        # Slide 1: Title Slide
        # ----------------------------------------------------
        slide1 = prs.slides.add_slide(title_layout)
        slide1.shapes.title.text = knowledge.workflow_name
        
        # Subtitle and meta
        # Convert date to IST timezone
        dt = datetime.datetime.fromisoformat(knowledge.generated_at.replace("Z", "+00:00"))
        ist_tz = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
        ist_time = dt.astimezone(ist_tz)
        gen_time = ist_time.strftime("%Y-%m-%d %H:%M:%S IST")
        subtitle_placeholder = slide1.placeholders[1]
        subtitle_placeholder.text = f"Workflow Diagram Presentation\nGenerated At: {gen_time}\nSystem: Document-to-Workflow Pipeline"

        # Style Title text
        for paragraph in slide1.shapes.title.text_frame.paragraphs:
            paragraph.font.name = 'Calibri'
            paragraph.font.size = Pt(36)
            paragraph.font.bold = True
            paragraph.font.color.rgb = RGBColor(15, 23, 42)

        # ----------------------------------------------------
        # Slide 2: Workflow Overview Table
        # ----------------------------------------------------
        slide2 = prs.slides.add_slide(blank_layout)
        
        # Slide Title
        title_box = slide2.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12.333), Inches(0.8))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = "Workflow Overview"
        p.font.name = 'Calibri'
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = RGBColor(15, 23, 42)

        # Table: ID, Action, Actor, Outcomes
        rows = len(knowledge.steps) + 1
        cols = 4
        left_tbl = Inches(0.5)
        top_tbl = Inches(1.4)
        width_tbl = Inches(12.333)
        height_tbl = Inches(5.2)

        table_shape = slide2.shapes.add_table(rows, cols, left_tbl, top_tbl, width_tbl, height_tbl)
        table = table_shape.table

        # Set Column Widths
        table.columns[0].width = Inches(1.2)   # ID
        table.columns[1].width = Inches(5.0)   # Action
        table.columns[2].width = Inches(2.5)   # Actor
        table.columns[3].width = Inches(3.633) # Outcome

        # Table Header
        headers = ["Step", "Action", "Actor", "Key Outcome"]
        for col_idx, text in enumerate(headers):
            cell = table.cell(0, col_idx)
            cell.text = text
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(30, 41, 59) # Dark blue/grey
            for p in cell.text_frame.paragraphs:
                p.font.name = 'Calibri'
                p.font.size = Pt(14)
                p.font.bold = True
                p.font.color.rgb = RGBColor(255, 255, 255)
                p.alignment = PP_ALIGN.CENTER if col_idx == 0 else PP_ALIGN.LEFT

        # Populate Table Rows
        for row_idx, step in enumerate(knowledge.steps, start=1):
            data = [
                step.step_id,
                step.title,
                step.actor or "N/A",
                step.possible_outcomes[0] if step.possible_outcomes else "N/A"
            ]
            for col_idx, val in enumerate(data):
                cell = table.cell(row_idx, col_idx)
                cell.text = val
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(248, 250, 252) if row_idx % 2 == 0 else RGBColor(255, 255, 255)
                for p in cell.text_frame.paragraphs:
                    p.font.name = 'Calibri'
                    p.font.size = Pt(11)
                    p.font.color.rgb = RGBColor(51, 65, 85)
                    p.alignment = PP_ALIGN.CENTER if col_idx == 0 else PP_ALIGN.LEFT

        # ----------------------------------------------------
        # Slides 3+: Step Detail Slides
        # ----------------------------------------------------
        for step in knowledge.steps:
            slide = prs.slides.add_slide(blank_layout)

            # Slide Header Title
            title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12.333), Inches(0.8))
            tf = title_box.text_frame
            p = tf.paragraphs[0]
            p.text = f"{step.step_id} — {step.title}"
            p.font.name = 'Calibri'
            p.font.size = Pt(28)
            p.font.bold = True
            p.font.color.rgb = RGBColor(15, 23, 42)

            # Left Column (Summary & Purpose)
            left_col = slide.shapes.add_textbox(Inches(0.5), Inches(1.3), Inches(5.8), Inches(5.2))
            ltf = left_col.text_frame
            ltf.word_wrap = True

            # Summary
            p_sum_title = ltf.paragraphs[0]
            p_sum_title.text = "Summary:"
            p_sum_title.font.name = 'Calibri'
            p_sum_title.font.size = Pt(16)
            p_sum_title.font.bold = True
            p_sum_title.font.color.rgb = RGBColor(59, 130, 246) # blue
            
            p_sum = ltf.add_paragraph()
            p_sum.text = step.summary
            p_sum.font.name = 'Calibri'
            p_sum.font.size = Pt(13)
            p_sum.space_after = Pt(15)

            # Purpose
            if step.purpose:
                p_pur_title = ltf.add_paragraph()
                p_pur_title.text = "Purpose:"
                p_pur_title.font.name = 'Calibri'
                p_pur_title.font.size = Pt(16)
                p_pur_title.font.bold = True
                p_pur_title.font.color.rgb = RGBColor(59, 130, 246)
                
                p_pur = ltf.add_paragraph()
                p_pur.text = step.purpose
                p_pur.font.name = 'Calibri'
                p_pur.font.size = Pt(13)
                p_pur.space_after = Pt(15)

            # Description
            p_desc_title = ltf.add_paragraph()
            p_desc_title.text = "Detailed Description:"
            p_desc_title.font.name = 'Calibri'
            p_desc_title.font.size = Pt(16)
            p_desc_title.font.bold = True
            p_desc_title.font.color.rgb = RGBColor(59, 130, 246)
            
            p_desc = ltf.add_paragraph()
            p_desc.text = step.description
            p_desc.font.name = 'Calibri'
            p_desc.font.size = Pt(13)

            # Right Column (Activities & Notes)
            right_col = slide.shapes.add_textbox(Inches(6.8), Inches(1.3), Inches(6.0), Inches(5.2))
            rtf = right_col.text_frame
            rtf.word_wrap = True

            # Helper for adding bullet sections
            def add_bullet_section(tf_obj, section_title, items):
                if items:
                    p_title = tf_obj.paragraphs[0] if len(tf_obj.text) == 0 else tf_obj.add_paragraph()
                    p_title.text = section_title
                    p_title.font.name = 'Calibri'
                    p_title.font.size = Pt(16)
                    p_title.font.bold = True
                    p_title.font.color.rgb = RGBColor(59, 130, 246)
                    p_title.space_after = Pt(4)

                    for item in items:
                        p_item = tf_obj.add_paragraph()
                        p_item.text = f"• {item}"
                        p_item.font.name = 'Calibri'
                        p_item.font.size = Pt(12)
                        p_item.space_after = Pt(2)
                    
                    # Add spacer paragraph
                    spacer = tf_obj.add_paragraph()
                    spacer.space_after = Pt(10)

            add_bullet_section(rtf, "Activities:", step.activities)
            add_bullet_section(rtf, "Notes & Warnings:", step.important_notes)
            add_bullet_section(rtf, "Related Documents:", step.related_documents)

        # ----------------------------------------------------
        # Slide Final: Visual Flowchart Slide
        # ----------------------------------------------------
        slide_flowchart = prs.slides.add_slide(blank_layout)

        # Slide Title
        title_box = slide_flowchart.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12.333), Inches(0.8))
        tf = title_box.text_frame
        p = tf.paragraphs[0]
        p.text = "Visual Workflow Flowchart"
        p.font.name = 'Calibri'
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = RGBColor(15, 23, 42)

        # Calculate bounding box of coordinates to scale flowchart
        min_x = min(pos.x for pos in positions.values())
        max_x = max(pos.x for pos in positions.values())
        min_y = min(pos.y for pos in positions.values())
        max_y = max(pos.y for pos in positions.values())

        layout_w = max_x - min_x + 300
        layout_h = max_y - min_y + 200

        # Widescreen printable box (in inches): Left=0.5, Top=1.3, Width=12.333, Height=5.2
        scale_x = Inches(12.333) / layout_w
        scale_y = Inches(5.2) / layout_h
        scale = min(scale_x, scale_y)

        # Offset to center flowchart
        offset_x = Inches(0.5) + (Inches(12.333) - layout_w * scale) / 2
        offset_y = Inches(1.3) + (Inches(5.2) - layout_h * scale) / 2

        node_w = 180.0
        node_h = 80.0

        # Node positions map on slide
        slide_node_centers = {}

        # 1. Place Connectors (Edges)
        for edge in graph.edges:
            if edge.from_node not in positions or edge.to not in positions:
                continue

            pos_a = positions[edge.from_node]
            pos_b = positions[edge.to]

            # In PPTX, connectors can be straight lines.
            # Convert node center coordinates
            ax = int(offset_x + (pos_a.x - min_x + 150) * scale)
            ay = int(offset_y + (pos_a.y - min_y + 100) * scale)
            bx = int(offset_x + (pos_b.x - min_x + 150) * scale)
            by = int(offset_y + (pos_b.y - min_y + 100) * scale)

            # Draw connector line from bottom center of A to top center of B
            ay_bottom = ay + int((node_h / 2.0) * scale)
            by_top = by - int((node_h / 2.0) * scale)

            try:
                connector = slide_flowchart.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, ax, ay_bottom, bx, by_top)
                connector.line.color.rgb = RGBColor(100, 116, 139) # neutral slate
                connector.line.width = Pt(1.5)
                
                # Apply end arrowhead safely
                try:
                    from pptx.enum.line import MSO_ARROWHEAD_STYLE
                    connector.line.end_arrowhead = MSO_ARROWHEAD_STYLE.TRIANGLE
                except Exception:
                    pass

                # Handle label
                if edge.label:
                    mx = (ax + bx) / 2
                    my = (ay_bottom + by_top) / 2
                    # Insert label next to line
                    tb_label = slide_flowchart.shapes.add_textbox(mx + Inches(0.05), my - Inches(0.15), Inches(1.5), Inches(0.3))
                    tf_label = tb_label.text_frame
                    tf_label.word_wrap = True
                    tf_label.text = edge.label
                    for p in tf_label.paragraphs:
                        p.font.name = 'Calibri'
                        p.font.size = Pt(8)
                        p.font.color.rgb = RGBColor(100, 116, 139)
            except Exception as conn_err:
                logger.warning(f"Failed to draw connector from {edge.from_node} to {edge.to}: {conn_err}")

        # 2. Place Nodes (Shapes)
        in_deg = {n.id: 0 for n in graph.nodes}
        out_deg = {n.id: 0 for n in graph.nodes}
        for e in graph.edges:
            if e.to in in_deg:
                in_deg[e.to] += 1
            if e.from_node in out_deg:
                out_deg[e.from_node] += 1

        for node in graph.nodes:
            if node.id not in positions:
                continue

            pos = positions[node.id]

            # Calculate bounds
            nw = int(node_w * scale)
            nh = int(node_h * scale)
            nl = int(offset_x + (pos.x - min_x + 150) * scale) - nw // 2
            nt = int(offset_y + (pos.y - min_y + 100) * scale) - nh // 2

            # Rounded Rectangle shape
            shape = slide_flowchart.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, nl, nt, nw, nh)

            # Node Color Roles
            is_start = in_deg.get(node.id, 0) == 0
            is_end = out_deg.get(node.id, 0) == 0
            
            step_k = next((s for s in knowledge.steps if s.step_id == node.id), None)
            actor = step_k.actor if step_k else None

            bg_rgb = RGBColor(30, 41, 59)       # neutral slate (#1e293b)
            border_rgb = RGBColor(71, 85, 105)   # border (#475569)

            if is_start:
                bg_rgb = RGBColor(6, 78, 59)      # green (#064e3b)
                border_rgb = RGBColor(5, 150, 105) # green border
            elif is_end:
                bg_rgb = RGBColor(127, 29, 29)     # red (#7f1d1d)
                border_rgb = RGBColor(220, 38, 38) # red border
            elif actor:
                bg_rgb = RGBColor(30, 27, 75)      # indigo (#1e1b4b)
                border_rgb = RGBColor(79, 70, 229) # indigo border

            # Fill style
            shape.fill.solid()
            shape.fill.fore_color.rgb = bg_rgb
            shape.line.color.rgb = border_rgb
            shape.line.width = Pt(1.5)

            # Text frame & label styling
            tf = shape.text_frame
            tf.word_wrap = True
            
            # Format text inside node: "ID\nAction"
            # Since Pt sizes are scaled, compute node font size
            node_font_size = max(6, int(9 * scale / scale_x)) # keep legible
            
            p = tf.paragraphs[0]
            p.text = node.id
            p.alignment = PP_ALIGN.CENTER
            p.font.name = 'Calibri'
            p.font.size = Pt(node_font_size - 1)
            p.font.bold = True
            p.font.color.rgb = RGBColor(255, 255, 255)

            p2 = tf.add_paragraph()
            p2.text = node.label
            p2.alignment = PP_ALIGN.CENTER
            p2.font.name = 'Calibri'
            p2.font.size = Pt(node_font_size)
            p2.font.bold = True
            p2.font.color.rgb = RGBColor(255, 255, 255)

        prs.save(str(output_path))
        logger.info("PPTX document built successfully.")

    except Exception as e:
        logger.error(f"Failed to generate PPTX: {e}")
        raise PPTXGenerationError(f"PPTX generation failed: {e}")

    file_size = output_path.stat().st_size
    duration = time.time() - start_time
    logger.info(f"PPTX generation completed in {duration:.4f}s. Output file: {output_path} ({file_size} bytes).")
    return output_path
