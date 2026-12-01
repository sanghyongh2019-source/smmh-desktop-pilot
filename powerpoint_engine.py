"""
PowerPoint Layered Open-Format Generator Engine (v2.1.0)
Generates 100% editable vector/layered .pptx presentations with native RTL support,
responsive cards, glassmorphism containers, KPI metric dashboards, timelines, and comparisons.
"""

import os
from typing import Dict, List, Any, Optional
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE


# -------------------------------------------------------------
# Color Palettes & Themes
# -------------------------------------------------------------
THEMES = {
    "emerald": {
        "name": "Emerald Executive (لوکس و سازمانی زمردین)",
        "bg": RGBColor(6, 26, 20),          # #061a14 Dark Royal Emerald
        "card_bg": RGBColor(13, 40, 32),     # #0d2820 Deep Slate Mint
        "card_border": RGBColor(16, 185, 129), # #10b981 Vibrant Mint
        "accent": RGBColor(245, 158, 11),    # #f59e0b Champagne Gold
        "accent2": RGBColor(52, 211, 153),   # #34d399 Bright Teal/Mint
        "text_primary": RGBColor(240, 253, 244), # #f0fdf4 Crisp Pearl Mint
        "text_secondary": RGBColor(167, 243, 208), # #a7f3d0 Soft Muted Green
        "card_muted": RGBColor(20, 56, 45),
    },
    "midnight": {
        "name": "Midnight Obsidian (های‌تک و مدرن تیره)",
        "bg": RGBColor(15, 23, 42),          # #0f172a Dark Slate
        "card_bg": RGBColor(30, 41, 59),     # #1e293b Slate Blue
        "card_border": RGBColor(56, 189, 248), # #38bdf8 Cyan
        "accent": RGBColor(244, 63, 94),     # #f43f5e Neon Rose
        "accent2": RGBColor(129, 140, 248),  # #818cf8 Indigo
        "text_primary": RGBColor(248, 250, 252), # #f8fafc Pure White
        "text_secondary": RGBColor(148, 163, 184), # #94a3b8 Slate Muted
        "card_muted": RGBColor(51, 65, 85),
    },
    "swiss_light": {
        "name": "Swiss Clean Light (سازمانی و مینیمال روشن)",
        "bg": RGBColor(248, 250, 252),       # #f8fafc Warm Off-white
        "card_bg": RGBColor(255, 255, 255),  # Pure White
        "card_border": RGBColor(203, 213, 225), # #cbd5e1 Light Gray
        "accent": RGBColor(14, 165, 233),    # #0ea5e9 Electric Blue
        "accent2": RGBColor(249, 115, 22),   # #f97316 International Orange
        "text_primary": RGBColor(15, 23, 42), # #0f172a Deep Charcoal
        "text_secondary": RGBColor(71, 85, 105), # #475569 Slate Muted
        "card_muted": RGBColor(241, 245, 249),
    }
}

# Standard Microsoft Office Fonts
FONT_TITLE = "Aptos Display"
FONT_BODY = "Aptos"
FONT_FALLBACK = "Segoe UI"
FONT_PERSIAN_FALLBACK = "Tahoma"


def apply_rtl(paragraph):
    """Enforce genuine Right-to-Left (RTL) OpenXML direction."""
    try:
        pPr = paragraph._p.get_or_add_pPr()
        pPr.set('rtl', '1')
    except Exception:
        pass


class PowerPointEngine:
    """
    High-speed OpenXML Layered Presentation Generator.
    Every element is generated as an independent, fully editable vector layer.
    """
    def __init__(self, theme_key: str = "emerald"):
        self.theme_key = theme_key if theme_key in THEMES else "emerald"
        self.theme = THEMES[self.theme_key]
        self.prs = Presentation()
        # 16:9 Widescreen standard
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.blank_layout = self.prs.slide_layouts[6]

    def _add_base_background(self, slide):
        """Add base background vector layer."""
        bg = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(0), Inches(0), Inches(13.333), Inches(7.5)
        )
        bg.fill.solid()
        bg.fill.fore_color.rgb = self.theme["bg"]
        bg.line.fill.background() # No border
        return bg

    def _add_header(self, slide, title: str, category: str = "ارائه تخصصی", is_rtl: bool = True):
        """Add modern header block with category pill and main title."""
        # Category accent pill / badge
        badge = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(10.5 if is_rtl else 0.8), Inches(0.5), Inches(2.0), Inches(0.4)
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = self.theme["card_muted"]
        badge.line.color.rgb = self.theme["card_border"]
        badge.line.width = Pt(1)
        tf_b = badge.text_frame
        tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
        p_b = tf_b.paragraphs[0]
        p_b.text = category
        p_b.font.name = FONT_BODY
        p_b.font.size = Pt(11)
        p_b.font.bold = True
        p_b.font.color.rgb = self.theme["accent2"]
        p_b.alignment = PP_ALIGN.CENTER

        # Main Title Text Box
        tx_box = slide.shapes.add_textbox(
            Inches(0.8), Inches(0.9), Inches(11.733), Inches(0.9)
        )
        tf = tx_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = self.theme["text_primary"]
        p.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        if is_rtl:
            apply_rtl(p)

        # Subtle decorative divider line
        line = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(0.8), Inches(1.85), Inches(11.733), Inches(0.02)
        )
        line.fill.solid()
        line.fill.fore_color.rgb = self.theme["card_border"]
        line.line.fill.background()

    # -------------------------------------------------------------
    # Archetype 1: Title Slide (صفحه عنوان اصلی)
    # -------------------------------------------------------------
    def add_title_slide(self, title: str, subtitle: str, author: str = "تیم تحقیق و توسعه", date_str: str = "آبان ۱۴۰۵", is_rtl: bool = True):
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._add_base_background(slide)

        # Decorative background card
        deco_card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(1.0), Inches(1.0), Inches(11.333), Inches(5.5)
        )
        deco_card.fill.solid()
        deco_card.fill.fore_color.rgb = self.theme["card_bg"]
        deco_card.line.color.rgb = self.theme["card_border"]
        deco_card.line.width = Pt(1.5)

        # Accent glowing side strip
        strip = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(12.0 if is_rtl else 1.0), Inches(1.0), Inches(0.333), Inches(5.5)
        )
        strip.fill.solid()
        strip.fill.fore_color.rgb = self.theme["accent"]
        strip.line.fill.background()

        # Title & Subtitle text frame
        content_box = slide.shapes.add_textbox(
            Inches(1.6), Inches(1.8), Inches(10.133), Inches(3.2)
        )
        tf = content_box.text_frame
        tf.word_wrap = True

        # Category pill inside text frame
        p0 = tf.paragraphs[0]
        p0.text = "✦ سند و ارائه رسمی تخصصی"
        p0.font.name = FONT_BODY
        p0.font.size = Pt(14)
        p0.font.bold = True
        p0.font.color.rgb = self.theme["accent2"]
        p0.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        if is_rtl:
            apply_rtl(p0)

        # Main Title
        p1 = tf.add_paragraph()
        p1.text = title
        p1.font.name = FONT_TITLE
        p1.font.size = Pt(40)
        p1.font.bold = True
        p1.font.color.rgb = self.theme["text_primary"]
        p1.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        p1.space_before = Pt(14)
        if is_rtl:
            apply_rtl(p1)

        # Subtitle
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.name = FONT_BODY
        p2.font.size = Pt(20)
        p2.font.color.rgb = self.theme["text_secondary"]
        p2.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        p2.space_before = Pt(10)
        if is_rtl:
            apply_rtl(p2)

        # Presenter / Meta card at bottom
        meta_box = slide.shapes.add_textbox(
            Inches(1.6), Inches(5.1), Inches(10.133), Inches(0.8)
        )
        tf_m = meta_box.text_frame
        p_m = tf_m.paragraphs[0]
        p_m.text = f"ارائه‌دهنده: {author}  |  تاریخ: {date_str}"
        p_m.font.name = FONT_BODY
        p_m.font.size = Pt(13)
        p_m.font.bold = True
        p_m.font.color.rgb = self.theme["accent"]
        p_m.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        if is_rtl:
            apply_rtl(p_m)

        return slide

    # -------------------------------------------------------------
    # Archetype 2: Card Grid (کارت‌های چندگانه شبکه‌ای)
    # -------------------------------------------------------------
    def add_card_grid(self, title: str, category: str, cards: List[Dict[str, str]], is_rtl: bool = True):
        """
        cards: list of dicts with keys: 'title', 'desc', optional 'tag'
        supports 2, 3, or 4 cards dynamically.
        """
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._add_base_background(slide)
        self._add_header(slide, title, category=category, is_rtl=is_rtl)

        n = min(max(len(cards), 1), 4)
        total_width = 11.733
        gap = 0.3
        card_w = (total_width - (gap * (n - 1))) / n
        start_x = 0.8
        card_h = 4.8
        start_y = 2.1

        # Render in RTL order if specified
        render_cards = list(reversed(cards[:n])) if is_rtl else cards[:n]

        for i, c in enumerate(render_cards):
            x = Inches(start_x + i * (card_w + gap))
            y = Inches(start_y)
            w = Inches(card_w)
            h = Inches(card_h)

            # Card background
            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
            card.fill.solid()
            card.fill.fore_color.rgb = self.theme["card_bg"]
            card.line.color.rgb = self.theme["card_border"]
            card.line.width = Pt(1)

            # Card accent top bar
            top_bar = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x, y, w, Inches(0.12)
            )
            top_bar.fill.solid()
            top_bar.fill.fore_color.rgb = self.theme["accent"] if i == 0 else self.theme["accent2"]
            top_bar.line.fill.background()

            # Text content
            tb = slide.shapes.add_textbox(x + Inches(0.2), y + Inches(0.3), w - Inches(0.4), h - Inches(0.5))
            tf = tb.text_frame
            tf.word_wrap = True

            # Optional tag / index
            tag_text = c.get("tag", f"بخش ۰{i+1}")
            p_tag = tf.paragraphs[0]
            p_tag.text = tag_text
            p_tag.font.name = FONT_BODY
            p_tag.font.size = Pt(11)
            p_tag.font.bold = True
            p_tag.font.color.rgb = self.theme["accent"]
            p_tag.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            if is_rtl:
                apply_rtl(p_tag)

            # Card Title
            p_t = tf.add_paragraph()
            p_t.text = c.get("title", "")
            p_t.font.name = FONT_TITLE
            p_t.font.size = Pt(18)
            p_t.font.bold = True
            p_t.font.color.rgb = self.theme["text_primary"]
            p_t.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            p_t.space_before = Pt(8)
            if is_rtl:
                apply_rtl(p_t)

            # Card Body Description
            p_d = tf.add_paragraph()
            p_d.text = c.get("desc", "")
            p_d.font.name = FONT_BODY
            p_d.font.size = Pt(13)
            p_d.font.color.rgb = self.theme["text_secondary"]
            p_d.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            p_d.space_before = Pt(10)
            if is_rtl:
                apply_rtl(p_d)

        return slide

    # -------------------------------------------------------------
    # Archetype 3: Metrics & KPI Dashboard (داشبورد آمار و شاخص‌ها)
    # -------------------------------------------------------------
    def add_metrics_dashboard(self, title: str, category: str, metrics: List[Dict[str, str]], is_rtl: bool = True):
        """
        metrics: list of dicts with: 'value' (e.g. '۹۹.۸٪'), 'label', 'sub'
        """
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._add_base_background(slide)
        self._add_header(slide, title, category=category, is_rtl=is_rtl)

        n = min(max(len(metrics), 1), 4)
        total_width = 11.733
        gap = 0.35
        m_w = (total_width - (gap * (n - 1))) / n
        start_x = 0.8
        m_h = 4.8
        start_y = 2.1

        render_metrics = list(reversed(metrics[:n])) if is_rtl else metrics[:n]

        for i, m in enumerate(render_metrics):
            x = Inches(start_x + i * (m_w + gap))
            y = Inches(start_y)
            w = Inches(m_w)
            h = Inches(m_h)

            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
            card.fill.solid()
            card.fill.fore_color.rgb = self.theme["card_bg"]
            card.line.color.rgb = self.theme["card_border"]
            card.line.width = Pt(1)

            # Top indicator dot/circle
            dot = slide.shapes.add_shape(
                MSO_SHAPE.OVAL,
                x + (w / 2) - Inches(0.15), y + Inches(0.4), Inches(0.3), Inches(0.3)
            )
            dot.fill.solid()
            dot.fill.fore_color.rgb = self.theme["accent"]
            dot.line.fill.background()

            tb = slide.shapes.add_textbox(x + Inches(0.2), y + Inches(0.9), w - Inches(0.4), h - Inches(1.1))
            tf = tb.text_frame
            tf.word_wrap = True

            # Big metric value
            p_val = tf.paragraphs[0]
            p_val.text = m.get("value", "۱۰۰")
            p_val.font.name = FONT_TITLE
            p_val.font.size = Pt(38)
            p_val.font.bold = True
            p_val.font.color.rgb = self.theme["accent2"]
            p_val.alignment = PP_ALIGN.CENTER

            # Main Label
            p_lbl = tf.add_paragraph()
            p_lbl.text = m.get("label", "")
            p_lbl.font.name = FONT_TITLE
            p_lbl.font.size = Pt(18)
            p_lbl.font.bold = True
            p_lbl.font.color.rgb = self.theme["text_primary"]
            p_lbl.alignment = PP_ALIGN.CENTER
            p_lbl.space_before = Pt(12)
            if is_rtl:
                apply_rtl(p_lbl)

            # Subtitle / description
            p_sub = tf.add_paragraph()
            p_sub.text = m.get("sub", "")
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(12)
            p_sub.font.color.rgb = self.theme["text_secondary"]
            p_sub.alignment = PP_ALIGN.CENTER
            p_sub.space_before = Pt(8)
            if is_rtl:
                apply_rtl(p_sub)

        return slide

    # -------------------------------------------------------------
    # Archetype 4: Timeline & Roadmap (نقشه راه و زمان‌بندی)
    # -------------------------------------------------------------
    def add_timeline_slide(self, title: str, category: str, milestones: List[Dict[str, str]], is_rtl: bool = True):
        """
        milestones: list of dicts: 'step' (e.g. 'گام ۱'), 'title', 'desc'
        """
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._add_base_background(slide)
        self._add_header(slide, title, category=category, is_rtl=is_rtl)

        n = min(max(len(milestones), 1), 4)
        total_width = 11.733
        gap = 0.3
        step_w = (total_width - (gap * (n - 1))) / n
        start_x = 0.8
        start_y = 2.4

        # Connecting horizontal line across all steps
        line = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(start_x + 0.5), Inches(start_y + 0.35), Inches(total_width - 1.0), Inches(0.04)
        )
        line.fill.solid()
        line.fill.fore_color.rgb = self.theme["card_border"]
        line.line.fill.background()

        render_ms = list(reversed(milestones[:n])) if is_rtl else milestones[:n]

        for i, m in enumerate(render_ms):
            x = Inches(start_x + i * (step_w + gap))
            y = Inches(start_y)
            w = Inches(step_w)

            # Step Number Pill
            pill = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x + (w / 2) - Inches(0.7), y, Inches(1.4), Inches(0.7)
            )
            pill.fill.solid()
            pill.fill.fore_color.rgb = self.theme["card_bg"]
            pill.line.color.rgb = self.theme["accent"]
            pill.line.width = Pt(1.5)
            tf_p = pill.text_frame
            tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
            p_p = tf_p.paragraphs[0]
            p_p.text = m.get("step", f"گام {i+1}")
            p_p.font.name = FONT_BODY
            p_p.font.size = Pt(13)
            p_p.font.bold = True
            p_p.font.color.rgb = self.theme["accent"]
            p_p.alignment = PP_ALIGN.CENTER

            # Milestone description card
            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x, y + Inches(1.0), w, Inches(3.4)
            )
            card.fill.solid()
            card.fill.fore_color.rgb = self.theme["card_bg"]
            card.line.color.rgb = self.theme["card_border"]
            card.line.width = Pt(1)

            tb = slide.shapes.add_textbox(x + Inches(0.2), y + Inches(1.2), w - Inches(0.4), Inches(3.0))
            tf = tb.text_frame
            tf.word_wrap = True

            p_t = tf.paragraphs[0]
            p_t.text = m.get("title", "")
            p_t.font.name = FONT_TITLE
            p_t.font.size = Pt(17)
            p_t.font.bold = True
            p_t.font.color.rgb = self.theme["text_primary"]
            p_t.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            if is_rtl:
                apply_rtl(p_t)

            p_d = tf.add_paragraph()
            p_d.text = m.get("desc", "")
            p_d.font.name = FONT_BODY
            p_d.font.size = Pt(12)
            p_d.font.color.rgb = self.theme["text_secondary"]
            p_d.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            p_d.space_before = Pt(8)
            if is_rtl:
                apply_rtl(p_d)

        return slide

    # -------------------------------------------------------------
    # Archetype 5: Conclusion & CTA Slide (نتیجه‌گیری و تماس)
    # -------------------------------------------------------------
    def add_conclusion_slide(self, title: str, subtitle: str, key_points: List[str], cta_text: str = "سپاس از توجه شما", is_rtl: bool = True):
        slide = self.prs.slides.add_slide(self.blank_layout)
        self._add_base_background(slide)
        self._add_header(slide, title, category="جمع‌بندی نهایی", is_rtl=is_rtl)

        # Right/Left Key points card
        c_w = Inches(6.8)
        c_x = Inches(5.7 if is_rtl else 0.8)
        c_y = Inches(2.2)
        c_h = Inches(4.7)

        card1 = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, c_x, c_y, c_w, c_h)
        card1.fill.solid()
        card1.fill.fore_color.rgb = self.theme["card_bg"]
        card1.line.color.rgb = self.theme["card_border"]
        card1.line.width = Pt(1)

        tb1 = slide.shapes.add_textbox(c_x + Inches(0.3), c_y + Inches(0.3), c_w - Inches(0.6), c_h - Inches(0.6))
        tf1 = tb1.text_frame
        tf1.word_wrap = True

        p_head = tf1.paragraphs[0]
        p_head.text = "دستاوردهای کلیدی و نتایج اجرایی:"
        p_head.font.name = FONT_TITLE
        p_head.font.size = Pt(18)
        p_head.font.bold = True
        p_head.font.color.rgb = self.theme["accent2"]
        p_head.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
        if is_rtl:
            apply_rtl(p_head)

        for pt in key_points:
            p = tf1.add_paragraph()
            p.text = f"✔  {pt}"
            p.font.name = FONT_BODY
            p.font.size = Pt(14)
            p.font.color.rgb = self.theme["text_primary"]
            p.space_before = Pt(12)
            p.alignment = PP_ALIGN.RIGHT if is_rtl else PP_ALIGN.LEFT
            if is_rtl:
                apply_rtl(p)

        # CTA Callout Card
        cta_x = Inches(0.8 if is_rtl else 8.0)
        cta_w = Inches(4.5)
        card2 = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cta_x, c_y, cta_w, c_h)
        card2.fill.solid()
        card2.fill.fore_color.rgb = self.theme["card_muted"]
        card2.line.color.rgb = self.theme["accent"]
        card2.line.width = Pt(1.5)

        tb2 = slide.shapes.add_textbox(cta_x + Inches(0.3), c_y + Inches(1.2), cta_w - Inches(0.6), Inches(2.5))
        tf2 = tb2.text_frame
        tf2.word_wrap = True

        p_cta = tf2.paragraphs[0]
        p_cta.text = cta_text
        p_cta.font.name = FONT_TITLE
        p_cta.font.size = Pt(26)
        p_cta.font.bold = True
        p_cta.font.color.rgb = self.theme["accent"]
        p_cta.alignment = PP_ALIGN.CENTER

        p_sub = tf2.add_paragraph()
        p_sub.text = subtitle
        p_sub.font.name = FONT_BODY
        p_sub.font.size = Pt(14)
        p_sub.font.color.rgb = self.theme["text_secondary"]
        p_sub.alignment = PP_ALIGN.CENTER
        p_sub.space_before = Pt(14)

        return slide

    def save(self, output_path: str) -> str:
        """Save presentation to destination path."""
        abs_path = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        self.prs.save(abs_path)
        return abs_path
