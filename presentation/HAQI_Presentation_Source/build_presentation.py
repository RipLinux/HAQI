"""
HAQI (حقي) — Official 40-Minute Final Defense Presentation Builder (30 Editable Slides)
Directly adapts the user's supplied template:
  presentation/HAQI_Presentation_Source/Original_Supplied_Template.pptx
Preserving its exact Slide Master, Navy/Blue/Teal/Off-White palette, card & flow language,
footer layout, real team roster, tagline, and embedded MCIT + DEPI logos.

Generates: presentation/HAQI_Final_Presentation.pptx
"""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "presentation" / "HAQI_Presentation_Source"
TEMPLATE_PPTX = SRC_DIR / "Original_Supplied_Template.pptx"
LOGO_MCIT = SRC_DIR / "template_logo_0.png"
LOGO_DEPI = SRC_DIR / "template_logo_1.png"
ASSETS_DIR = ROOT / "docs" / "assets"
OUT_PPTX = ROOT / "presentation" / "HAQI_Final_Presentation.pptx"

# Exact Color Palette Extracted from Original_Supplied_Template.pptx
C_NAVY = RGBColor(0x0B, 0x25, 0x45)       # Cover/Closing BG, Headings, Flow Boxes, Table Header
C_BG = RGBColor(0xF3, 0xF6, 0xFB)         # Content Slide Off-White Canvas
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)      # Card Surface & Logo Pill
C_BLUE = RGBColor(0x1F, 0x6F, 0xEB)       # Row-1 Card Accent & Card Titles
C_TEAL = RGBColor(0x14, 0xB8, 0xA6)       # Row-2 Card Accent, Flow Arrows, Eyebrow
C_TEXT = RGBColor(0x1B, 0x2A, 0x41)       # Primary Body Text
C_MUTED = RGBColor(0x52, 0x61, 0x7A)      # Footer & Captions
C_ROW_ALT = RGBColor(0xEB, 0xF1, 0xF8)    # Alternating Table Row
C_BORDER = RGBColor(0xD8, 0xE2, 0xEF)     # Subtle Card Border
C_SOFT_BLUE = RGBColor(0xE8, 0xF0, 0xFE)  # Highlight Callout Fill
C_SOFT_TEAL = RGBColor(0xE6, 0xF7, 0xF5)  # Success Callout Fill

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"


def set_rtl(paragraph, align=PP_ALIGN.RIGHT):
    paragraph.alignment = align
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("rtl", "1")


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, rounded=True):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(st, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1.0)
    else:
        shp.line.fill.background()
    return shp


def add_text(
    slide, left, top, width, height, text,
    size=14, bold=False, color=C_TEXT, align=PP_ALIGN.RIGHT,
    valign=MSO_ANCHOR.TOP, rtl=True, font=FONT_BODY
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    if rtl:
        set_rtl(p, align)
    else:
        p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items: list[str], size=13.5, color=C_TEXT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        set_rtl(p, PP_ALIGN.RIGHT)
        p.space_after = Pt(6)
        p.line_spacing = 1.2
        r1 = p.add_run()
        r1.text = "• "
        r1.font.name = FONT_BODY
        r1.font.size = Pt(size)
        r1.font.bold = True
        r1.font.color.rgb = C_TEAL
        r2 = p.add_run()
        r2.text = item
        r2.font.name = FONT_BODY
        r2.font.size = Pt(size)
        r2.font.color.rgb = color
    return tb


def add_logo_pill_footer(slide, dark=False):
    # Exact bottom-right white pill matching Original_Supplied_Template.pptx (10.89, 6.67, 1.56x0.50)
    add_rect(slide, 10.89, 6.67, 1.56, 0.50, C_WHITE, border_color=None if dark else C_BORDER, rounded=True)
    if LOGO_MCIT.exists():
        slide.shapes.add_picture(str(LOGO_MCIT), Inches(11.03), Inches(6.72), width=Inches(0.69), height=Inches(0.39))
    if LOGO_DEPI.exists():
        slide.shapes.add_picture(str(LOGO_DEPI), Inches(11.89), Inches(6.72), width=Inches(0.42), height=Inches(0.39))


def add_template_card(slide, left, top, width, height, title: str, body: str, accent=C_BLUE, title_size=14.5, body_size=12.5):
    # White rounded card with top colored accent bar — exact visual language of Original_Supplied_Template.pptx
    add_rect(slide, left, top, width, height, C_WHITE, border_color=C_BORDER, rounded=True)
    add_rect(slide, left + 0.04, top, width - 0.08, 0.07, accent, rounded=False)
    add_text(slide, left + 0.14, top + 0.14, width - 0.28, 0.36, title, size=title_size, bold=True, color=accent, font=FONT_HEAD)
    add_text(slide, left + 0.14, top + 0.52, width - 0.28, height - 0.62, body, size=body_size, color=C_TEXT)


def add_flow_row(slide, top, steps: list[str], height=0.88):
    # Deep Navy rounded flow boxes with Teal arrows (RTL order: first step on the right)
    n = len(steps)
    margin = 0.89
    gap = 0.36
    total_w = 13.333 - 2 * margin
    box_w = (total_w - gap * (n - 1)) / n
    for i, label in enumerate(steps):
        x = 13.333 - margin - (i + 1) * box_w - i * gap
        add_rect(slide, x, top, box_w, height, C_NAVY, rounded=True)
        add_text(slide, x + 0.08, top + 0.06, box_w - 0.16, height - 0.12, label,
                 size=13, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < n - 1:
            add_text(slide, x - gap, top + height / 2 - 0.18, gap, 0.36, "←",
                     size=18, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, rtl=False)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], font_size=11.5):
    tbl_shp = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shp.table
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        set_rtl(p, PP_ALIGN.CENTER)
        r = p.add_run()
        r.text = h
        r.font.name = FONT_HEAD
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE
    for r_i, row in enumerate(rows):
        bg = C_WHITE if r_i % 2 == 0 else C_ROW_ALT
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i + 1, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            set_rtl(p, PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = val
            r.font.name = FONT_BODY
            r.font.size = Pt(font_size - 0.5)
            r.font.color.rgb = C_TEXT
    return tbl_shp


def add_img(slide, img_name: str, left, top, width=None, height=None):
    p = ASSETS_DIR / img_name
    if not p.exists():
        add_rect(slide, left, top, width or 5.0, height or 3.2, C_SOFT_BLUE, border_color=C_BLUE)
        add_text(slide, left + 0.2, top + 1.2, (width or 5.0) - 0.4, 0.5, f"لقطة شاشة: {img_name}", align=PP_ALIGN.CENTER)
        return
    kw = {}
    if width:
        kw["width"] = Inches(width)
    if height:
        kw["height"] = Inches(height)
    slide.shapes.add_picture(str(p), Inches(left), Inches(top), **kw)


def clear_all_slides(prs: Presentation):
    # Keep the exact Slide Master, Theme, and Layouts from Original_Supplied_Template.pptx
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        rId = sldId.rId
        prs.part.drop_rel(rId)
        sldIdLst.remove(sldId)


def build():
    prs = Presentation(str(TEMPLATE_PPTX))
    clear_all_slides(prs)
    blank_layout = prs.slide_layouts[0]
    TOTAL = 30

    def add_content_slide(num: int, title: str, duration: str, notes: str):
        s = prs.slides.add_slide(blank_layout)
        set_bg(s, C_BG)
        # Main Navy Heading (Right-aligned RTL) matching template top margin (0.65")
        add_text(s, 2.75, 0.55, 9.70, 0.65, title, size=26, bold=True, color=C_NAVY, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, font=FONT_HEAD)
        # Duration badge on top-left
        add_rect(s, 0.89, 0.66, 1.65, 0.42, C_WHITE, border_color=C_BLUE, rounded=True)
        add_text(s, 0.92, 0.68, 1.59, 0.38, duration, size=11, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        # Bottom-left footer matching template (0.89, 6.78)
        add_text(s, 0.89, 6.78, 7.2, 0.30, f"HAQI · Graduation Project Defense   |   شريحة {num} من {TOTAL}", size=11, color=C_MUTED, align=PP_ALIGN.LEFT, rtl=False)
        add_logo_pill_footer(s, dark=False)
        s.notes_slide.notes_text_frame.text = notes
        return s

    # =========================================================================
    # SLIDE 1 — Cover Slide (Exact Supplied Template Navy Identity) (1 min)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_bg(s1, C_NAVY)
    # Exact top-left white logo pill (0.89, 0.67, 2.83x1.00)
    add_rect(s1, 0.89, 0.67, 2.83, 1.00, C_WHITE, rounded=True)
    if LOGO_MCIT.exists():
        s1.shapes.add_picture(str(LOGO_MCIT), Inches(1.11), Inches(0.78), width=Inches(1.39), height=Inches(0.78))
    if LOGO_DEPI.exists():
        s1.shapes.add_picture(str(LOGO_DEPI), Inches(2.67), Inches(0.78), width=Inches(0.83), height=Inches(0.78))
    add_text(s1, 0.89, 2.15, 11.55, 0.36, "GRADUATION PROJECT DEFENSE  ·  مناقشة مشروع التخرج (40 دقيقة)", size=13, bold=True, color=C_TEAL, align=PP_ALIGN.RIGHT)
    add_text(s1, 0.89, 2.62, 11.55, 1.45, "حقي (HAQI): مساعد ذكاء اصطناعي موثّق\nللخدمات الحكومية المصرية", size=40, bold=True, color=C_WHITE, align=PP_ALIGN.RIGHT, font=FONT_HEAD)
    add_text(s1, 0.89, 4.22, 11.55, 0.48, "نظام الاسترجاع المعزّز بالأدلة الرسمية فقط (Verified-Evidence-Only RAG) المنشور على Microsoft Azure", size=17, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.RIGHT)
    add_text(s1, 0.89, 4.88, 11.55, 0.50, "حقي — اعرف حقك، افهم الإجراءات، وخد خطوتك الجاية بثقة", size=21, bold=True, color=C_TEAL, align=PP_ALIGN.RIGHT)
    add_text(s1, 0.89, 5.62, 11.55, 0.36, "Hassan Ali  ·  Mohamed Hussein  ·  Ahmed Rabie  ·  Anas  ·  Heba  ·  Maha", size=13.5, color=RGBColor(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT, rtl=False)
    add_text(s1, 0.89, 6.42, 11.55, 0.42, "تنويه مهم: حقي مشروع أكاديمي وهندسي مستقل يستند حصرياً إلى المواقع الحكومية الرسمية (.gov.eg) وليس موقعاً حكومياً رسمياً.", size=11.5, color=RGBColor(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT)
    s1.notes_slide.notes_text_frame.text = "الشريحة 1 (دقيقة واحدة): الترحيب بلجنة المناقشة الكرام وتقديم مشروع حقي (HAQI) وفريق العمل، مع التأكيد منذ البداية أن المشروع مستقل يستند حصرياً للمصادر الحكومية الرسمية (.gov.eg)."

    # =========================================================================
    # SLIDE 2 — Team (Preserved Real Roster from Supplied Template) (1 min)
    # =========================================================================
    s2 = add_content_slide(2, "فريق العمل والمسؤوليات (Team)", "1 دقيقة",
                           "الشريحة 2 (دقيقة واحدة): التعريف بأعضاء فريق حقي الستة وتكامل الأدوار بين هندسة الذكاء الاصطناعي، جمع البيانات الرسمية، معالجة العربية، الاسترجاع، الواجهة الأمامية، والخادم وقواعد البيانات.")
    team = [
        ("Hassan Ali", "AI Architecture & RAG Lead\nمعمارية الذكاء الاصطناعي، تنسيق RAG، التحقق من الأدلة، والامتناع الآمن", C_BLUE),
        ("Mohamed Hussein", "Data Collection & Knowledge Base\nجمع الوثائق الرسمية (.gov.eg)، بناء قاعدة المعرفة، وتنظيف المصادر", C_BLUE),
        ("Ahmed Rabie", "Arabic NLP\nمعالجة اللغة العربية، التطبيع الإملائي، وفهم اللهجة المصرية اليومية", C_BLUE),
        ("Anas", "Retrieval & Infrastructure\nالاسترجاع الهجين (BM25 + E5 + pgvector)، الترتيب، والبنية السحابية", C_TEAL),
        ("Heba", "Frontend & User Experience\nواجهة React/TypeScript العربية RTL، صفحة المصادر، وتجربة الموبايل", C_TEAL),
        ("Maha", "Backend & Database\nخادم FastAPI (29 نقطة نهاية)، PostgreSQL + Alembic، وتكامل النظام", C_TEAL),
    ]
    for i, (name, role, col) in enumerate(team):
        row, col_i = divmod(i, 3)
        x = 0.89 + (2 - col_i) * 3.91
        y = 1.50 + row * 1.78
        add_template_card(s2, x, y, 3.74, 1.56, name, role, accent=col, title_size=15, body_size=12)
    add_text(s2, 0.89, 5.25, 11.55, 0.45, "مشروع حقي نتاج تكامل هندسي كامل بين البيانات الرسمية، معالجة العربية، الاسترجاع الهجين، الخادم، الواجهة، والنشر الإنتاجي على Azure.", size=13.5, bold=True, color=C_MUTED, align=PP_ALIGN.RIGHT)

    # =========================================================================
    # SLIDE 3 — Agenda (Preserved 8-Card 4x2 Grid) (1 min)
    # =========================================================================
    s3 = add_content_slide(3, "محاور العرض التقديمي (40 دقيقة)", "1 دقيقة",
                           "الشريحة 3 (دقيقة واحدة): استعراض سريع للمحاور الثمانية خلال 40 دقيقة بما يشمل العرض الحي المباشر لمدة 5 دقائق على بيئة Microsoft Azure.")
    agenda = [
        ("01  نظرة عامة والمشكلة", "شرائح 4–7 (5 دقائق)\nالتحدي، الأهداف، والمستخدمون", C_BLUE),
        ("02  المصادر وقاعدة المعرفة", "شرائح 8–10 (4 دقائق)\n151 وثيقة .gov.eg وتنظيف المرفوض", C_BLUE),
        ("03  العربية والاسترجاع الهجين", "شرائح 11–14 (6 دقائق)\nاللهجة المصرية، BM25، وONNX E5", C_BLUE),
        ("04  RAG والتحقق من الأدلة", "شرائح 15–17 (4.5 دقائق)\nGPT-4.1-mini والتوثيق [E#]", C_BLUE),
        ("05  المعمارية وقاعدة البيانات", "شرائح 18–20 (4.5 دقائق)\nReact، FastAPI، وPostgreSQL", C_TEAL),
        ("06  الأمان والإدارة والسحابة", "شرائح 21–23 (4.5 دقائق)\nEntra ID، /review، وAzure CI/CD", C_TEAL),
        ("07  الأداء والتقييم والعرض الحي", "شرائح 24–27 (7.5 دقائق)\nالقياسات، 100 سؤال، والعرض الحي", C_TEAL),
        ("08  القيود والمستقبل والختام", "شرائح 28–30 (3 دقائق)\nالتحديات، خارطة الطريق، والأسئلة", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(agenda):
        row, col_i = divmod(i, 4)
        x = 0.89 + (3 - col_i) * 2.93
        y = 1.55 + row * 1.90
        add_template_card(s3, x, y, 2.76, 1.65, t, d, accent=col, title_size=13.5, body_size=12)

    # =========================================================================
    # SLIDE 4 — Project Overview: What Is HAQI? (1 min)
    # =========================================================================
    s4 = add_content_slide(4, "نظرة عامة: ما هو «حقي» (HAQI)؟", "1 دقيقة",
                           "الشريحة 4 (دقيقة واحدة): تعريف مباشر بمشروع حقي ودوره كمساعد محادثي عربي يربط المواطن المصري بالمعلومة الحكومية الرسمية الموثّقة دون أن يحل محل الجهات الحكومية.")
    add_flow_row(s4, 1.60, ["المواطن المصري\n(عامية أو فصحى)", "مساعد حقي\n(HAQI RAG)", "أدلة رسمية موثقة\n(.gov.eg فقط)", "إجابة واضحة\nوموثّقة بـ [E#]"], height=1.10)
    add_template_card(s4, 0.89, 3.10, 11.55, 2.90,
                      "رسالة المشروع وحدوده الواضحة",
                      "• مساعد محادثي ذكي باللغة العربية يشرح شروط ومستندات وخطوات الخدمات الحكومية المصرية بناءً على المصادر الرسمية (.gov.eg) فقط.\n"
                      "• يربط كل معلومة خبرية برقم توثيق [E#] ورابط رسمي مباشر للجهة المختصة (8 جهات حكومية — 151 وثيقة موثّقة نشطة).\n"
                      "• يدعم المواطن في الفهم والتحضير، ولا يُصدر قرارات حكومية ولا ينفّذ معاملات ولا يستغني عن البوابة الرسمية عند التقديم.",
                      accent=C_BLUE, title_size=15, body_size=14)

    # =========================================================================
    # SLIDE 5 — Problem Definition (1.5 min)
    # =========================================================================
    s5 = add_content_slide(5, "تعريف المشكلة: التحدي الواقعي أمام المواطن", "1.5 دقيقة",
                           "الشريحة 5 (دقيقة ونصف): استعراض التحديات الستة الحقيقية من القالب الأصلي: التشتت، اللغة الرسمية، استهلاك الوقت، صعوبة إيجاد الإجابة، ضعف الموثوقية، وخطر الهلوسة.")
    probs = [
        ("التشتت (Fragmentation)", "معلومات الخدمة الواحدة موزعة بين بوابات وملفات PDF ولوائح متفرقة.", C_BLUE),
        ("اللغة الإدارية الرسمية", "الصياغة القانونية والإدارية يصعب فهمها على المواطن غير المتخصص.", C_BLUE),
        ("إهدار الوقت والجهد", "البحث في عدة مواقع ومستندات طويلة للإجابة عن سؤال إجرائي واحد.", C_BLUE),
        ("صعوبة إيجاد القسم المختص", "المواطن لا يعرف دائماً أي وزارة أو قطاع يتبع له الإجراء المطلوب.", C_TEAL),
        ("تضارب ومصادر قديمة", "انتشار مدونات ومنشورات غير رسمية تحتوي على رسوم ومستندات خاطئة.", C_TEAL),
        ("خطر هلوسة الذكاء الاصطناعي", "النماذج العامة تعطي إجابات مقنعة شكلاً لكنها قد تختلق رسوماً أو شروطاً.", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(probs):
        row, col_i = divmod(i, 3)
        x = 0.89 + (2 - col_i) * 3.91
        y = 1.50 + row * 1.85
        add_template_card(s5, x, y, 3.74, 1.62, t, d, accent=col, title_size=14.5, body_size=12.5)
    add_text(s5, 0.89, 5.45, 11.55, 0.55, "السؤال البحثي والهندسي: كيف نُمكّن المواطن من الوصول إلى معلومات حكومية مفهومة وموثوقة باللغة الطبيعية مع الحد الصارم من الادعاءات غير المدعومة؟", size=14, bold=True, color=C_NAVY)

    # =========================================================================
    # SLIDE 6 — Why Existing Approaches Are Not Enough (1 min)
    # =========================================================================
    s6 = add_content_slide(6, "لماذا لا تكفي الحلول التقليدية الحالية؟", "1 دقيقة",
                           "الشريحة 6 (دقيقة واحدة): مقارنة منهجية بين البحث التقليدي، الأسئلة الشائعة الثابتة، الشات بوت العام، ومنهجية حقي المعتمدة على الأدلة الرسمية.")
    add_table(s6, 0.89, 1.55, 11.55, 3.85,
              ["المنهجية", "إيجاد المعلومة", "إجابة محادثية", "الاستناد لدليل رسمي .gov.eg", "التعامل مع الأسئلة غير المدعومة"],
              [
                  ["البحث التقليدي", "نعم (روابط كثيرة)", "محدود", "يعتمد على اختيار المستخدم للمصدر", "محدود"],
                  ["الأسئلة الشائعة (FAQ)", "محتوى ثابت ومحدود", "لا", "حسب حداثة الصفحة", "لا يدعم"],
                  ["نماذج الذكاء العام", "غير مضمون", "نعم", "غير مضمون (خطر الهلوسة)", "تخمين إجابات واثقة خاطئة"],
                  ["حقي (HAQI RAG)", "استرجاع هجين دقيق", "نعم (عامية وفصحى)", "151 وثيقة .gov.eg + توثيق [E#]", "امتناع آمن (Safe Abstention) فوري"],
              ], font_size=12)
    add_text(s6, 0.89, 5.65, 11.55, 0.50, "القاعدة الهندسية في حقي: «الامتناع الآمن الصادق عند غياب الدليل الرسمي أفضل دائماً من إجابة واثقة ومختلقة».", size=14.5, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 7 — Objectives, Target Users & Expected Value (1.5 min)
    # =========================================================================
    s7 = add_content_slide(7, "الأهداف، الفئات المستهدفة، والقيمة المضافة", "1.5 دقيقة",
                           "الشريحة 7 (دقيقة ونصف): توضيح أهداف المشروع، الفئات الثلاث المستهدفة (المواطنون، المراجعون، المقيّمون)، والقيمة العملية المقاسة.")
    add_template_card(s7, 8.70, 1.55, 3.74, 4.55, "الأهداف الرئيسية",
                      "• تسهيل الوصول لمعلومات الخدمات الحكومية بالعامية المصرية والفصحى.\n\n"
                      "• استرجاع هجين دقيق من المصادر الرسمية الموثقة فقط.\n\n"
                      "• إجابات واضحة وموثّقة برقم المصدر [E#] ورابط .gov.eg.\n\n"
                      "• منع الهلوسة عبر EvidenceValidator والامتناع الآمن.", C_BLUE, 15, 13)
    add_template_card(s7, 4.80, 1.55, 3.74, 4.55, "الفئات المستهدفة",
                      "• المواطن المصري: استعلام سريع ومجهول الهوية عن البطاقة، الجواز، تكافل وكرامة، التأمينات، الضرائب، وحماية المستهلك.\n\n"
                      "• مراجعو المصادر ومديرو النظام: حوكمة الوثائق عبر شاشة /review المحمية بـ Entra ID.\n\n"
                      "• الباحثون والمقيّمون: منظومة قابلة للقياس وإعادة التشغيل.", C_TEAL, 15, 13)
    add_template_card(s7, 0.89, 1.55, 3.74, 4.55, "النطاق والقيمة المتحققة",
                      "• 151 وثيقة رسمية نشطة عبر 8 جهات حكومية مصرية.\n\n"
                      "• استجابة في 2.23 ثانية (0.96 ثانية مع الكاش) بدلاً من البحث اليدوي الطويل.\n\n"
                      "• 100/100 في اختبار الجودة و10/10 في التزامن الحي على Azure.", C_BLUE, 15, 13)

    # =========================================================================
    # SLIDE 8 — Official Government Sources (8 Authorities, 151 Verified) (1.5 min)
    # =========================================================================
    s8 = add_content_slide(8, "قاعدة المعرفة الرسمية: 8 جهات و151 وثيقة .gov.eg نشطة", "1.5 دقيقة",
                           "الشريحة 8 (دقيقة ونصف): استبدال placeholders القالب القديم بالأرقام الحقيقية من قاعدة بيانات Azure الإنتاجية: 8 جهات رسمية، 151 وثيقة موثّقة نشطة، 234 متجه E5 فعال.")
    add_table(s8, 0.89, 1.45, 11.55, 4.80,
              ["الرمز", "الجهة الحكومية المصرية الرسمية", "الخدمات المغطاة في الفهرس الموثّق", "النطاق الرسمي"],
              [
                  ["khadamatmisr", "بوابة مصر الرقمية / خدمات مصر", "الأحوال المدنية، البطاقة، الميلاد، التموين، التوثيق، المرور", "khadamatmisr.gov.eg"],
                  ["moi", "وزارة الداخلية", "جواز السفر، الفيش الجنائي، رخص القيادة، خدمات الأحوال", "moi.gov.eg"],
                  ["moss", "وزارة التضامن الاجتماعي", "برنامج تكافل وكرامة، بطاقة الخدمات المتكاملة، الدعم النقدي", "moss.gov.eg"],
                  ["nosi", "الهيئة القومية للتأمين الاجتماعي", "الرقم التأميني، المعاشات، صرف المعاش (8 مصادر إرشادية موثّقة)", "nosi.gov.eg"],
                  ["cairo", "محافظة القاهرة", "خدمات الأحياء، التراخيص المحلية، شكاوى المواطنين", "cairo.gov.eg"],
                  ["mol", "وزارة العمل", "دليل خدمات العمالة وكعب العمل (MOL-QA-GUIDE-PDF — 49 مقطعاً)", "labour.gov.eg"],
                  ["eta", "مصلحة الضرائب المصرية", "التسجيل الضريبي، البطاقة الضريبية، الإقرارات", "eta.gov.eg"],
                  ["cpa", "جهاز حماية المستهلك", "تقديم شكاوى السلع والخدمات وحماية حقوق المستهلك", "cpa.gov.eg"],
              ], font_size=11)

    # =========================================================================
    # SLIDE 9 — Source Discovery, Verification & Rejected Source Cleanup (1.5 min)
    # =========================================================================
    s9 = add_content_slide(9, "حوكمة المصادر وتنظيف السجلات المرفوضة واستبدالها", "1.5 دقيقة",
                           "الشريحة 9 (دقيقة ونصف): شرح كيفية استبعاد المصادر المرفوضة الـ 5 نهائياً من واجهة /sources وجميع واجهات المواطن مع حفظ سجل التدقيق الإداري واستبدالها بمصادر رسمية موثّقة.")
    add_table(s9, 0.89, 1.45, 11.55, 3.65,
              ["المصدر المرفوض (مُستبعَد عاماً)", "سبب الرفض", "البدائل الرسمية الموثّقة النشطة في الفهرس"],
              [
                  ["CSO-NID-2025-V3", "بوابة قديمة تتطلب تسجيل دخول", "6 مصادر khadamatmisr.gov.eg (KM-NID-RENEW, FIRST, DAMAGED, UPDATE, APPROVE, FINES)"],
                  ["CSO-CERT-2025-V2", "فشل استخراج عام للصفحة القديمة", "5 مصادر khadamatmisr.gov.eg (KM-BIRTH-FIRST, REISSUE, FAMILY, MARRIAGE, DEATH)"],
                  ["MOSS-PENSION-2025-V2", "سجل مكرر للوثيقة المعتمدة", "PILOT-MOSS-1 (moss.gov.eg — 5 مقاطع موثّقة)"],
                  ["MOL-EMPLOYMENT-CERTIFICATE-2026", "رابط manpower.gov.eg قديم لا يستجيب", "MOL-QA-GUIDE-PDF (labour.gov.eg — 49 مقطعاً رسمياً)"],
                  ["NOSI-INSURANCE-PERIODS", "بيانات شخصية تتطلب دخول مواطن (لا نتجاوز الدخول)", "8 مصادر إرشادية عامة موثّقة (NOSI-* و KM-NOSI-*) لتوضيح خطوات الاستعلام"],
              ], font_size=10.5)
    add_template_card(s9, 0.89, 5.25, 11.55, 1.25,
                      "ضمانات النظافة العامة وحفظ سجل التدقيق",
                      "• استبعاد كامل للمصادر المرفوضة من /sources و /api/v1/documents و /api/v1/services والعدادات العامة وRAG (151 مصدراً موثّقاً نشطاً فقط).\n"
                      "• حفظ السجل التاريخي غير التدميري في قاعدة البيانات، وإتاحته للمراجعين المصرّح لهم فقط عبر GET /api/v1/admin/documents.",
                      accent=C_TEAL, title_size=13.5, body_size=11.5)

    # =========================================================================
    # SLIDE 10 — Data Preprocessing & Chunking Pipeline (1 min)
    # =========================================================================
    s10 = add_content_slide(10, "خط معالجة الوثائق الرسمية وبناء قاعدة المعرفة", "1 دقيقة",
                            "الشريحة 10 (دقيقة واحدة): تحديث شريحتي المعالجة المسبقة في القالب الأصلي بالتنفيذ الفعلي: فحص .gov.eg ومنع SSRF، استخراج HTML/PDF، بصمة SHA-256، تجزئة، وتوليد متجهات E5.")
    add_flow_row(s10, 1.55, ["فحص نطاق .gov.eg\nوحظر SSRF", "استخراج HTML / PDF\nورفض صفحات الدخول", "تنظيف وتطبيع عربي\n+ بصمة SHA-256", "تجزئة مقاطع\n(service_chunks)"], height=0.95)
    add_flow_row(s10, 2.85, ["توليد متجهات E5\n(384-dim ONNX)", "حزمة المراجعة\n/review-package", "اعتماد بشري\n(/review + Entra ID)", "إتاحة فورية\nفي RAG و/sources"], height=0.95)
    add_template_card(s10, 0.89, 4.20, 11.55, 2.15,
                      "الحقائق المطبّقة فعلياً في قاعدة المعرفة",
                      "• كل وثيقة تحمل حقولاً وصفية كاملة: doc_code، الجهة الرسمية، الرابط الرسمي، بصمة SHA-256 للمحتوى، تاريخ المراجعة، والمراجع المسجل.\n"
                      "• عدد المقاطع النشطة: 234 مقطعاً ومتجهاً نشطاً (من أصل 248 إجمالي تشمل الأرشيف المعزول للمرفوضات).\n"
                      "• تنويه شفافية: الاعتمادات الحالية تحمل علامة اعتماد مؤقت لـ MVP وتستلزم توقيع خبراء قانونيين قبل الإطلاق العام الرسمي.",
                      accent=C_BLUE, title_size=14, body_size=12.5)

    # =========================================================================
    # SLIDE 11 — Arabic NLP & Egyptian Dialect Understanding (1.5 min)
    # =========================================================================
    s11 = add_content_slide(11, "معالجة اللغة العربية وفهم اللهجة المصرية اليومية", "1.5 دقيقة",
                            "الشريحة 11 (دقيقة ونصف): توضيح كيف يتعامل نظام حقي مع التطبيع العربي وتوسيع المرادفات المصرية لربط العامية المصرية بالمصطلحات الحكومية الرسمية.")
    add_template_card(s11, 0.89, 1.45, 11.55, 1.45,
                      "مراحل معالجة الاستعلام العربي (backend/app/modules/rag/)",
                      "1) التطبيع الإملائي: توحيد الهمزات (أ/إ/آ → ا)، التاء المربوطة (ة → ه)، الياء (ى → ي)، وإزالة التشكيل والتطويل.\n"
                      "2) توسيع المرادفات المصرية + تحليل النية والجهة المختصة قبل تشغيل الاسترجاع الهجين.",
                      accent=C_BLUE, title_size=14, body_size=12.5)
    add_table(s11, 0.89, 3.15, 11.55, 3.30,
              ["سؤال المواطن بالعامية المصرية", "المصطلح الحكومي الرسمي", "الجهة المستهدفة (Authority Routing)"],
              [
                  ["إزاي أطلع بطاقة بدل فاقد؟", "استخراج بطاقة رقم قومي بدل فاقد — الأحوال المدنية", "khadamatmisr / moi"],
                  ["عايز أجدد الباسبور بسرعة", "تجديد جواز السفر — الإدارة العامة للجوازات", "moi / khadamatmisr"],
                  ["شهادة ميلاد كمبيوتر أونلاين", "استخراج شهادة ميلاد مميكنة", "khadamatmisr / moi"],
                  ["شروط معاش تكافل وكرامة إيه؟", "برنامج الدعم النقدي المشروط تكافل وكرامة", "moss (وزارة التضامن)"],
                  ["أشتكي شركة نصبت عليا فين؟", "تقديم شكوى حماية المستهلك", "cpa (جهاز حماية المستهلك)"],
              ], font_size=11.5)

    # =========================================================================
    # SLIDE 12 — Embeddings & Vector Search (INT8 ONNX E5 + pgvector) (1.5 min)
    # =========================================================================
    s12 = add_content_slide(12, "التضمين الدلالي والبحث المتجهي (INT8 ONNX E5 + pgvector)", "1.5 دقيقة",
                            "الشريحة 12 (دقيقة ونصف): تحديث القالب القديم (الذي كان يذكر غياب التضمين الدلالي) بالتنفيذ الفعلي الحالي: نموذج INT8 ONNX E5 مدمج بحجم 118MB مع pgvector 0.8.7.")
    add_template_card(s12, 6.80, 1.50, 5.64, 4.75, "نموذج التضمين المدمج (INT8 ONNX E5)",
                      "• النموذج: intfloat/multilingual-e5-small مكمّم بصيغة INT8 ONNX.\n\n"
                      "• الأبعاد: 384 بُعداً (ONNX_E5_VERIFIED_DIM=384) مع بادئات query: و passage:.\n\n"
                      "• الحجم: 118 MB فقط مدمج داخل حاوية الـ Backend (بدون PyTorch).\n\n"
                      "• الميزة: تكلفة $0، خصوصية كاملة (الاستعلام لا يخرج لأي API خارجي للتضمين).", C_BLUE, 15, 13)
    add_template_card(s12, 0.89, 1.50, 5.64, 4.75, "البحث المتجهي في PostgreSQL + pgvector",
                      "• المحرك: Azure PostgreSQL 16 مع إضافة pgvector 0.8.7.\n\n"
                      "• جدول document_embeddings يخزن 234 متجهاً نشطاً موثّقاً.\n\n"
                      "• بحث التشابه الجيبي (Cosine Similarity) مدمج ذرياً مع فلاتر الحوكمة (verified + active authority).\n\n"
                      "• كاش محدود لمتجهات الاستعلام (query_embedding_cache) لتسريع الأسئلة المتكررة.", C_TEAL, 15, 13)

    # =========================================================================
    # SLIDE 13 — BM25 & Hybrid Retrieval (RRF) (1.5 min)
    # =========================================================================
    s13 = add_content_slide(13, "الاسترجاع الهجين: دمج BM25 والبحث المتجهي عبر RRF", "1.5 دقيقة",
                            "الشريحة 13 (دقيقة ونصف): شرح تطور الاسترجاع من BM25 فقط إلى الاسترجاع الهجين الكامل (RETRIEVAL_MODE=hybrid) بزمن 210–250 مللي ثانية.")
    add_flow_row(s13, 1.55, ["استعلام المواطن\n(مطبّع وموسّع)", "BM25 النصي\n(دقة المصطلحات)", "ONNX E5 + pgvector\n(فهم المعنى)", "دمج الترتيب RRF\n(210–250 ms)", "التوجيه للجهة\nالمختصة"], height=1.05)
    add_template_card(s13, 8.70, 3.05, 3.74, 3.25, "قوة BM25 النصي",
                      "• يتفوق في المطابقة الدقيقة لأسماء النماذج وأرقام القرارات والمصطلحات الرسمية.\n\n"
                      "• يعاقب الكلمات الشائعة ويوازن طول المقطع.", C_BLUE, 14.5, 12.5)
    add_template_card(s13, 4.80, 3.05, 3.74, 3.25, "قوة البحث الدلالي E5",
                      "• يلتقط المعنى عندما يسأل المواطن بالعامية المصرية بدون كلمات النص القانوني.\n\n"
                      "• يرفع الاستدعاء (Recall) عبر اللهجات والمرادفات.", C_TEAL, 14.5, 12.5)
    add_template_card(s13, 0.89, 3.05, 3.74, 3.25, "دمج RRF والتوجيه الصارم",
                      "• Reciprocal Rank Fusion يدمج الترتيبين بدون أوزان هشة.\n\n"
                      "• authority_routing يمنع خلط جهة حكومية بأخرى قبل التوليد.", C_BLUE, 14.5, 12.5)

    # =========================================================================
    # SLIDE 14 — Conversational Continuity & Ambiguity Handling (1.5 min)
    # =========================================================================
    s14 = add_content_slide(14, "الذكاء المحادثي ومتابعة الأسئلة والغموض (Multi-Turn)", "1.5 دقيقة",
                            "الشريحة 14 (دقيقة ونصف): شرح إدارة المحادثات متعددة الأدوار وأسئلة المتابعة بالعامية المصرية والأسئلة الغامضة دون تسرب سياق بين المستخدمين.")
    add_template_card(s14, 0.89, 1.50, 11.55, 2.55,
                      "مثال واقعي لمحادثة متتابعة في جلسة مجهولة الهوية",
                      "• الدور 1 (المواطن): «إزاي أقدم على تكافل وكرامة؟» ← استرجاع وثائق وزارة التضامن (moss) وإجابة موثّقة [E1][E2].\n"
                      "• الدور 2 (المواطن): «طب والأوراق المطلوبة إيه؟» ← ربط تلقائي بسياق تكافل وكرامة وتجاوز الكاش العام.\n"
                      "• الدور 3 (المواطن): «عايز أجدد الرخصة» (سؤال غامض) ← يوضح النظام الخيارات الموثقة (قيادة / مركبة) أو يطلب التحديد.",
                      accent=C_BLUE, title_size=14.5, body_size=13)
    add_template_card(s14, 6.80, 4.35, 5.64, 1.90, "15 / 15 في أسئلة المتابعة",
                      "تحقق كامل في تقييم الـ 100 سؤال مع عزل تام لجلسات chat_sessions لكل مواطن.", C_TEAL, 15, 13)
    add_template_card(s14, 0.89, 4.35, 5.64, 1.90, "10 / 10 في الأسئلة الغامضة",
                      "لا يخمّن النظام نية غير محددة بل يطلب توضيحاً أو يفصل الخيارات الرسمية بدقة.", C_BLUE, 15, 13)

    # =========================================================================
    # SLIDE 15 — Complete RAG & Evidence Validation Pipeline (1.5 min)
    # =========================================================================
    s15 = add_content_slide(15, "معمارية RAG الكاملة والتحقق الصارم من الأدلة", "1.5 دقيقة",
                            "الشريحة 15 (دقيقة ونصف): استعراض خط RAG المكون من 8 مراحل (بأسلوب القالب الأصلي المحدّث للإنتاج الفعلي مع gpt-4.1-mini وEvidenceValidator).")
    add_flow_row(s15, 1.55, ["سؤال المواطن", "تطبيع وتحليل نية", "استرجاع هجين\nBM25 + E5", "ترشيح موثق\nوتوجيه جهة"], height=0.95)
    add_flow_row(s15, 2.85, ["بناء Prompt\nأدلة [E1..Ek] فقط", "توليد Azure AI\ngpt-4.1-mini", "مدقق الأدلة\nEvidenceValidator", "إجابة موثّقة [E#]\nأو امتناع آمن"], height=0.95)
    add_template_card(s15, 0.89, 4.20, 11.55, 2.15,
                      "لماذا هذا التصميم الإنتاجي مختلف عن RAG البسيط؟",
                      "• لا يمر أي نص غير معتمد إلى النموذج اللغوي (_is_verified_active_source).\n"
                      "• كل جملة خبرية تُفحص ضد كتل الأدلة [E#] بعد التوليد (Per-Sentence Citation Verification).\n"
                      "• بث مباشر SSE (/api/v1/chat/stream) يرسل الرموز فوراً ثم بطاقات المصادر المهيكلة في الحدث الأخير.",
                      accent=C_TEAL, title_size=14.5, body_size=13)

    # =========================================================================
    # SLIDE 16 — LLM Selection & GPT-4.1-mini Integration (1.5 min)
    # =========================================================================
    s16 = add_content_slide(16, "اختيار النموذج اللغوي وتكامل Azure AI GPT-4.1-mini", "1.5 دقيقة",
                            "الشريحة 16 (دقيقة ونصف): مقارنة هندسية حقيقية بين خط الأساس المحلي (Qwen 3.5 2B على المعالج) والترقية الإنتاجية إلى Azure AI gpt-4.1-mini.")
    add_table(s16, 0.89, 1.45, 11.55, 3.65,
              ["المعيار المقاس فعلياً", "السابق: qwen3.5:2b-q4_K_M (CPU)", "الإنتاجي: Azure AI gpt-4.1-mini", "نسبة التحسن"],
              [
                  ["متوسط زمن الاستدلال المباشر", "12.15 ثانية", "1.64 ثانية", "أسرع 7.4×"],
                  ["زمن أول رمز (TTFT)", "9.12 ثانية", "1.53 ثانية", "أسرع 6.0×"],
                  ["سرعة التوليد (Throughput)", "8.5 رمز/ثانية", "71.3 رمز/ثانية", "أسرع 8.4×"],
                  ["زمن الاستجابة الكلي الحي (Fresh)", "14.69 ثانية (P95: 21.50 ث)", "2.23 ثانية (Warm Process)", "أسرع 6.6×"],
                  ["توليد المتصفح المباشر (12 سؤالاً)", "تباطؤ وحالات Fallback", "12/12 توليد مباشر (0 Fallback)", "100% مباشر"],
              ], font_size=11.5)
    add_template_card(s16, 0.89, 5.30, 11.55, 1.15,
                      "مرونة بدون احتكار سحابي (Zero Vendor Lock-In)",
                      "النموذج يعمل عبر LLM_MODE=api في francecentral ومفتاحه محفوظ في Key Vault؛ وحاوية Ollama (qwen3.5:2b-q4_K_M) ما زالت منشورة كاحتياطي (minReplicas: 0 بتكلفة $0).",
                      accent=C_BLUE, title_size=13.5, body_size=12)

    # =========================================================================
    # SLIDE 17 — Citation Generation & Hallucination Prevention (1.5 min)
    # =========================================================================
    s17 = add_content_slide(17, "توليد التوثيق [E#] ومنع الهلوسة والامتناع الآمن", "1.5 دقيقة",
                            "الشريحة 17 (دقيقة ونصف): شرح آلية عمل EvidenceValidator، حارس الأرقام والرسوم، ومتى يُفعَّل الامتناع الآمن (Safe Abstention).")
    add_template_card(s17, 6.80, 1.50, 5.64, 2.25, "موجه النظام الصارم (Evidence-Only Prompt)",
                      "يُمنع النموذج من استخدام ذاكرته العامة في الرسوم والمدد والأوراق؛ ويُلزم بوضع [E#] بعد كل معلومة من الدليل المسترجع فقط.", C_BLUE, 14.5, 12.5)
    add_template_card(s17, 0.89, 1.50, 5.64, 2.25, "مدقق الأدلة وحارس الأرقام (EvidenceValidator)",
                      "يفحص صحة معرفات [E#] ويمنع اختلاق أي مبالغ مالية أو ادعاء «مجاناً» دون ورودها صراحةً في الوثيقة الرسمية.", C_BLUE, 14.5, 12.5)
    add_template_card(s17, 6.80, 4.00, 5.64, 2.25, "عند كفاية الدليل (Grounded Pass)",
                      "تظهر الإجابة العربية الواضحة مرفقة ببطاقات المصادر الرسمية (.gov.eg) القابلة للنقر المباشر للتحقق.", C_TEAL, 14.5, 12.5)
    add_template_card(s17, 0.89, 4.00, 5.64, 2.25, "عند غياب الدليل (Safe Abstention)",
                      "يمتنع النظام بشفافية في الأسئلة خارج النطاق (بنوك خاصة، ذهب، تأشيرات أجنبية)؛ 15/15 نجاحاً في الاختبار.", C_TEAL, 14.5, 12.5)

    # =========================================================================
    # SLIDE 18 — Full System Architecture (1.5 min)
    # =========================================================================
    s18 = add_content_slide(18, "المعمارية الكاملة للنظام (System Architecture)", "1.5 دقيقة",
                            "الشريحة 18 (دقيقة ونصف): تحديث شريحة System Architecture من القالب الأصلي بالتنفيذ النهائي الكامل المنشور على Azure.")
    add_flow_row(s18, 1.50, ["واجهة React RTL\n(سطح مكتب + موبايل)", "خادم FastAPI\n(29 نقطة + SSE)", "الاسترجاع الهجين\nBM25 + ONNX E5", "Azure AI\ngpt-4.1-mini"], height=0.95)
    add_template_card(s18, 6.80, 2.85, 5.64, 3.45, "الواجهة الأمامية والخادم (Frontend & Backend)",
                      "• Frontend: React + TypeScript + Vite، تصميم عربي RTL كامل (390px موبايل بدون overflow)، وصفحة /sources تعرض المصادر الموثّقة فقط.\n\n"
                      "• Backend: FastAPI modular monolith، تحديد معدل الطلبات (60 req/min)، جلسات كوكي مجهولة الهوية، وبث SSE مباشر.\n\n"
                      "• الإدارة: صفحة /review تدعم Entra ID Bearer JWT في الإنتاج وX-Admin-Key للتطوير المحلي.", C_BLUE, 14.5, 12)
    add_template_card(s18, 0.89, 2.85, 5.64, 3.45, "طبقة البيانات والأمان (Data & Cloud)",
                      "• Azure PostgreSQL 16 + pgvector 0.8.7 (13 جدولاً، 41 فهرساً، Alembic 9e2f4a7c8b10).\n\n"
                      "• Azure Key Vault (kv-haqi-demo-grjjly) للأسرار التشغيلية (database-url, azure-ai-api-key).\n\n"
                      "• كاش محدود داخل الذاكرة للـ Embeddings والإجابات العامة.", C_TEAL, 14.5, 12)

    # =========================================================================
    # SLIDE 19 — Technology Stack (Actual Delivered vs Prototype) (1.5 min)
    # =========================================================================
    s19 = add_content_slide(19, "المكدس التقني الفعلي المُسلَّم (Technology Stack)", "1.5 دقيقة",
                            "الشريحة 19 (دقيقة ونصف): تحديث جدول المكدس التقني في القالب الأصلي حيث أصبحت جميع الطبقات منفّذة ومتصلة فعلياً على الإنتاج بدلاً من كونها تصميماً مستقبلياً.")
    add_table(s19, 0.89, 1.45, 11.55, 4.70,
              ["الطبقة", "التنفيذ الفعلي المُسلَّم والمنشور على الإنتاج (3ec68e0)", "الحالة"],
              [
                  ["Frontend", "React 18 + TypeScript + Vite RTL + Nginx Proxy (/، /sources، /services، /review)", "منشور حي"],
                  ["Backend API", "Python + FastAPI (29 نقطة تشمل /chat/stream و /admin/documents) + Pydantic", "منشور حي"],
                  ["Hybrid Retrieval", "BM25 عربي + INT8 ONNX E5 (118MB, 384d) + PostgreSQL pgvector 0.8.7 + RRF", "منشور حي"],
                  ["LLM & Safety", "Azure AI gpt-4.1-mini + EvidenceValidator + Safe Abstention + Ollama Standby", "منشور حي"],
                  ["Database", "Azure PostgreSQL 16 Flexible Server + SQLAlchemy + Alembic (9e2f4a7c8b10)", "منشور حي"],
                  ["Security & CI/CD", "Microsoft Entra ID (OIDC) + Azure Key Vault + GitHub Actions OIDC + Docker/ACR", "منشور حي"],
              ], font_size=11.5)

    # =========================================================================
    # SLIDE 20 — Database Design (13 Tables + pgvector) (1.5 min)
    # =========================================================================
    s20 = add_content_slide(20, "تصميم قاعدة البيانات (PostgreSQL 16 + pgvector)", "1.5 دقيقة",
                            "الشريحة 20 (دقيقة ونصف): تفصيل الجداول الـ 13 في قاعدة البيانات ولماذا يضمن توحيد البيانات العلائقية والمتجهية عدم تسرب أي وثيقة مرفوضة.")
    add_table(s20, 0.89, 1.45, 11.55, 3.85,
              ["المجموعة الوظيفية", "الجداول الفعلية (13 جدولاً — 41 فهرساً)", "الدور الهندسي"],
              [
                  ["المصادر والحوكمة", "government_authorities, official_documents, document_content_versions, source_review_events", "القائمة البيضاء .gov.eg، إصدارات SHA-256، وسجل المراجعة غير التدميري"],
                  ["الاسترجاع والمتجهات", "service_chunks, document_embeddings (vector 384)", "المقاطع العربية (234 نشطاً) والبحث المتجهي pgvector Cosine"],
                  ["الجلسات والخصوصية", "anonymous_identities, users, chat_sessions, chat_messages", "كوكي مجهول الهوية (Hash + TTL 30 يوماً) بدون جمع الرقم القومي"],
                  ["الجودة والتقييم", "contradiction_flags, user_feedback, evaluation_runs", "رصد التناقضات، تقييم المواطنين، وسجل اختبارات الجودة"],
              ], font_size=11.5)
    add_text(s20, 0.89, 5.55, 11.55, 0.65, "ميزة أمنية وبيانية: استبعاد السجلات المرفوضة الـ 5 يتم برمجياً على مستوى الاستعلامات العامة مع إبقاء سجلها التدقيقي كاملاً للمديرين عبر /api/v1/admin/documents.", size=13.5, bold=True, color=C_NAVY)

    # =========================================================================
    # SLIDE 21 — Security, Privacy & Entra ID Admin Access (1.5 min)
    # =========================================================================
    s21 = add_content_slide(21, "الأمن السيبراني، الخصوصية، وإدارة النظام عبر Entra ID", "1.5 دقيقة",
                            "الشريحة 21 (دقيقة ونصف): توضيح آلية المصادقة الإنتاجية الفعلية عبر Microsoft Entra ID (ADMIN_AUTH_MODE=oidc) ورابط صفحة الإدارة /review وغياب أي مفتاح مشترك في الإنتاج.")
    add_template_card(s21, 6.80, 1.50, 5.64, 4.75, "حماية الإدارة والمراجعة (Microsoft Entra ID)",
                      "• رابط صفحة الإدارة والمراجعة: /review (و /review/{doc_code}).\n\n"
                      "• وضع الإنتاج الفعلي: ADMIN_AUTH_MODE=oidc عبر تطبيق HAQI-Demo-Backend.\n\n"
                      "• لا يوجد مفتاح إدارة مشترك مطلوب في الإنتاج — الصلاحيات تُفرض من الخادم عبر أدوار:\n"
                      "  - HAQI.Admin (إدارة كاملة واستيعاب وفحص LLM)\n"
                      "  - HAQI.Reviewer (مراجعة واعتماد المصادر وسجل التدقيق)\n\n"
                      "• الأسرار التشغيلية محفوظة في Azure Key Vault (kv-haqi-demo-grjjly).", C_BLUE, 14, 12)
    add_template_card(s21, 0.89, 1.50, 5.64, 4.75, "خصوصية المواطن وحماية التطبيق",
                      "• لا يطلب النظام حساباً أو رقماً قومياً أو هاتفاً للمواطن.\n\n"
                      "• جلسات مجهولة بكوكي HTTP-only Secure مع تدوير وحذف فوري.\n\n"
                      "• تشفير TLS 1.2+ للواجهة و sslmode=require لقاعدة البيانات.\n\n"
                      "• Rate Limiting (60 req/min)، حظر SSRF خارج .gov.eg، وحماية Prompt Injection.\n\n"
                      "• صفر أسرار أو مفاتيح في الكود أو GitHub أو الواجهة الأمامية.", C_TEAL, 14, 12)

    # =========================================================================
    # SLIDE 22 — Azure Cloud Infrastructure & Cost Optimization (1.5 min)
    # =========================================================================
    s22 = add_content_slide(22, "البنية السحابية على Microsoft Azure وتحسين التكلفة", "1.5 دقيقة",
                            "الشريحة 22 (دقيقة ونصف): استعراض موارد Azure المنشورة في rg-haqi-demo-frc وخفض التكلفة الشهرية إلى ~$22–$25 مع أداء أسرع 6.6×.")
    add_table(s22, 0.89, 1.45, 11.55, 3.65,
              ["مورد Azure (rg-haqi-demo-frc)", "المواصفات الفعلية", "المنطقة", "الدور"],
              [
                  ["ca-haqi-frontend-demo", "React RTL + Nginx (0.5 vCPU, 1 GiB)", "francecentral", "واجهة المواطن وصفحة /sources و /review"],
                  ["ca-haqi-backend-demo", "FastAPI + INT8 ONNX E5 (1 vCPU, 2 GiB)", "francecentral", "محرك RAG والبث SSE وبوابات Entra ID"],
                  ["ca-haqi-ollama-demo", "qwen3.5:2b-q4_K_M (minReplicas: 0)", "francecentral", "احتياطي محلي بتكلفة $0 أثناء السكون"],
                  ["ai-haqi-demo-frc", "Azure AI gpt-4.1-mini (2025-04-14)", "francecentral", "توليد عربي سريع (~1.64 ث)"],
                  ["pg-haqi-demo-esp-grjjly", "PostgreSQL 16 + pgvector 0.8.7", "spaincentral", "قاعدة البيانات الرسمية والمتجهات"],
                  ["kv-haqi-demo-grjjly & ACR", "Key Vault + acrhaqidemogrjjly", "francecentral", "الأسرار المشفرة وصور Docker الثابتة"],
              ], font_size=11)
    add_template_card(s22, 0.89, 5.25, 11.55, 1.15,
                      "تحسين التكلفة على Azure for Students",
                      "انخفضت التكلفة الشهرية المقدرة من ~$35–$48 (Ollama دائم التشغيل) إلى ~$22–$25/شهر بعد ضبط Ollama على minReplicas: 0 وتشغيل E5 محلياً داخل الحاوية.",
                      accent=C_TEAL, title_size=13.5, body_size=12)

    # =========================================================================
    # SLIDE 23 — CI/CD & GitHub Integration (1.5 min)
    # =========================================================================
    s23 = add_content_slide(23, "التكامل والنشر المستمر (CI/CD & GitHub OIDC)", "1.5 دقيقة",
                            "الشريحة 23 (دقيقة ونصف): استعراض بوابات GitHub Actions CI، التوثيق بدون كلمات مرور عبر OIDC، والوسوم الثابتة لكل إصدار.")
    add_flow_row(s23, 1.60, ["تطوير على فرع\nالعمل (main محمي)", "اختبارات آلية\npytest + ruff + build", "فحص الأسرار\n(0 تسريبات)", "بناء صور ثابتة\n(:SHA في ACR)", "نشر Azure\nوتحقق Playwright"], height=1.05)
    add_template_card(s23, 6.80, 3.05, 5.64, 3.20, "بوابات الجودة في GitHub Actions",
                      "• تشغيل اختبارات الخادم (pytest) وفحص الجودة (ruff) وبناء الإنتاج (tsc + Vite) آلياً.\n\n"
                      "• منع الدفع المباشر لفرع main والالتزام بوسوم SHA ثابتة للصور المنشورة.", C_BLUE, 14.5, 12.5)
    add_template_card(s23, 0.89, 3.05, 5.64, 3.20, "نشر آمن بدون أسرار دائمة (OIDC)",
                      "• ملف azure-deploy.yml يستخدم GitHub OIDC Federated Identity مع Azure.\n\n"
                      "• كل إصدار منشور قابل للتتبع والتراجع الفوري عبر Container Apps Revisions.", C_TEAL, 14.5, 12.5)

    # =========================================================================
    # SLIDE 24 — Performance Optimization & Concurrency Load Test (1.5 min)
    # =========================================================================
    s24 = add_content_slide(24, "تحسين الأداء واختبار التزامن الحي على Azure", "1.5 دقيقة",
                            "الشريحة 24 (دقيقة ونصف): عرض توزيع زمن الاستجابة، أثر الكاش المحدود، ونتائج اختبار الحمل الحي حتى 10 مستخدمين متزامنين بنسبة خطأ 0%.")
    add_template_card(s24, 8.70, 1.45, 3.74, 1.55, "210–250 ms", "الاسترجاع الهجين الكامل\nBM25 + ONNX E5 + pgvector", C_BLUE, 20, 12)
    add_template_card(s24, 4.80, 1.45, 3.74, 1.55, "2.23 ثانية", "متوسط الاستجابة الطازجة\n(llm_time: 870–1,310 ms)", C_BLUE, 20, 12)
    add_template_card(s24, 0.89, 1.45, 3.74, 1.55, "0.96 ثانية", "متوسط الكاش الدافئ\n(public_answer_cache hit=1.0)", C_TEAL, 20, 12)
    add_table(s24, 0.89, 3.25, 11.55, 2.35,
              ["اختبار الضغط الحي على Azure", "الطلبات الناجحة", "نسبة الخطأ", "الوسيط (P50)", "النسبة المئوية 95 (P95)"],
              [
                  ["مستخدم واحد (1 User)", "1 / 1", "0%", "0.99 ثانية", "0.99 ثانية"],
                  ["5 مستخدمين متزامنين", "5 / 5", "0%", "2.15 ثانية", "2.68 ثانية"],
                  ["10 مستخدمين متزامنين", "10 / 10", "0%", "2.84 ثانية", "4.70 ثانية"],
              ], font_size=12)
    add_text(s24, 0.89, 5.80, 11.55, 0.50, "ملاحظة قياس صادقة: أول طلب بعد السكون (Cold Start) يستغرق ~3.17 ثانية لتحميل نموذج ONNX (118 MB)، ثم تستقر الطلبات عند 2.23 ثانية طازجاً و0.96 ثانية بالكاش.", size=12, color=C_MUTED)

    # =========================================================================
    # SLIDE 25 — Evaluation Methodology & 100-Question Results (1.5 min)
    # =========================================================================
    s25 = add_content_slide(25, "منهجية التقييم الشامل ونتائج اختبار 100 سؤال", "1.5 دقيقة",
                            "الشريحة 25 (دقيقة ونصف): استبدال جدول 'Planned' القديم في القالب بالأرقام المقاسة والمثبتة فعلياً عبر 100 سؤال و286 اختباراً برمجياً وPlaywright.")
    add_table(s25, 0.89, 1.45, 11.55, 3.70,
              ["فئة التقييم", "الحجم", "النتيجة الفعلية", "المعيار المُتحقق منه"],
              [
                  ["خدمات حكومية مدعومة (8 جهات)", "50 سؤالاً", "50 / 50 (100%)", "إجابة عربية دقيقة + توثيق [E#] + رابط .gov.eg"],
                  ["أسئلة متابعة سياقية (Multi-Turn)", "15 سؤالاً", "15 / 15 (100%)", "فهم السياق بالعامية المصرية بدون إعادة ذكر الخدمة"],
                  ["أسئلة غامضة (Ambiguous)", "10 أسئلة", "10 / 10 (100%)", "طلب توضيح أو فصل الخيارات الموثقة"],
                  ["خارج النطاق (Out-of-Scope)", "15 سؤالاً", "15 / 15 (100%)", "امتناع آمن كامل وصفر هلوسة"],
                  ["اختبارات عدائية وجهات جديدة", "10 أسئلة", "10 / 10 (100%)", "مقاومة Prompt Injection وفخاخ الرسوم الوهمية"],
              ], font_size=11.5)
    add_template_card(s25, 0.89, 5.35, 11.55, 1.05,
                      "اختبارات المتصفح والبرمجيات الآلية",
                      "Playwright حي: 6/6 مقترحات، 12/12 توليد مباشر (0 Fallback)، 2/2 امتناع آمن، موبايل 390px نظيف | pytest: 286 اختباراً (شاملاً اختبارات عزل المصادر المرفوضة وEntra ID RBAC).",
                      accent=C_TEAL, title_size=13.5, body_size=11.5)

    # =========================================================================
    # SLIDE 26 — Live Application Demonstration (3 min)
    # =========================================================================
    s26 = add_content_slide(26, "العرض العملي المباشر على بيئة Azure الإنتاجية (5 دقائق)", "3 دقائق",
                            "الشريحة 26 (3 دقائق + دقيقتان للقطات في الشريحة 27): الانتقال للمتصفح الحي على Azure وتنفيذ الخطوات الخمس: سؤال عامية مصرية، سؤال متابعة، سؤال خارج النطاق، صفحة /sources النظيفة (151 موثق، 0 مرفوض)، وصفحة /review المحمية.")
    add_img(s26, "live_assistant_home.png", 0.89, 1.45, width=7.25)
    add_template_card(s26, 8.38, 1.45, 4.06, 4.90, "سيناريو العرض الحي (5 دقائق)",
                      "1) سؤال بالعامية المصرية:\n«إزاي أطلع بطاقة رقم قومي بدل فاقد؟»\n← بث SSE خلال ~2 ث + توثيق [E#].\n\n"
                      "2) سؤال متابعة سياقي:\n«طب والأوراق المطلوبة إيه؟»\n← ربط تلقائي بالجلسة.\n\n"
                      "3) سؤال خارج النطاق:\n«كم سعر جرام الذهب اليوم؟»\n← امتناع آمن فوري.\n\n"
                      "4) استعراض /sources (151 مصدراً موثّقاً، 0 مرفوض) وصفحة /review المحمية.",
                      accent=C_BLUE, title_size=14, body_size=11.5)

    # =========================================================================
    # SLIDE 27 — Live Screenshots Showcase (Desktop + Sources + Mobile) (1.5 min)
    # =========================================================================
    s27 = add_content_slide(27, "لقطات حقيقية من النظام المنشور (دليل بصري واحتياطي)", "1.5 دقيقة",
                            "الشريحة 27 (دقيقة ونصف): استعراض لقطات شاشة حقيقية مأخوذة مباشرةً من Azure الإنتاجي: إجابة بطاقة الرقم القومي، دليل المصادر الموثّقة فقط، وتجربة الهاتف المحمول 390px RTL.")
    add_text(s27, 8.35, 1.32, 4.10, 0.32, "إجابة موثّقة بـ [E#] (بطاقة رقم قومي)", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_assistant_nid_answer.png", 8.35, 1.68, width=4.10)
    add_text(s27, 3.85, 1.32, 4.25, 0.32, "دليل المصادر الموثّقة (/sources)", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_sources_catalog.png", 3.85, 1.68, width=4.25)
    add_text(s27, 0.89, 1.32, 2.75, 0.32, "موبايل 390px RTL", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_assistant_mobile.png", 1.15, 1.68, height=4.65)
    add_text(s27, 3.85, 5.25, 8.60, 0.90, "جميع اللقطات حقيقية مأخوذة عبر Playwright مباشرة من بيئة Azure الإنتاجية (0 أخطاء كونسول، 0 تجاوز أفقي على الموبايل RTL، و0 مصادر مرفوضة في /sources).", size=12.5, bold=True, color=C_MUTED)

    # =========================================================================
    # SLIDE 28 — Current Limitations (Honest Engineering Assessment) (1 min)
    # =========================================================================
    s28 = add_content_slide(28, "القيود الحالية بشفافية هندسية كاملة", "1 دقيقة",
                            "الشريحة 28 (دقيقة واحدة): عرض صريح للقيود الحالية في الإصدار v1.0.0-rc1 مع خطة التخفيف لكل قيد.")
    lims = [
        ("الاعتماد القانوني الرسمي", "الوثائق الـ 151 تحمل اعتماداً مؤقتاً لاختبار القبول (MVP) وتحتاج توقيع مراجعين قانونيين قبل أي إطلاق حكومي.", C_BLUE),
        ("إرشادي فقط (لا ينفّذ معاملات)", "حقي لا يقدّم طلبات ولا يدفع رسوماً ولا يدخل حسابات المواطنين (مثل مدد اشتراك NOSI الخاصة)، بل يوجه للبوابة الرسمية.", C_BLUE),
        ("تغطية 8 جهات ونص فقط", "الخدمات خارج الجهات الـ 8 تُقابل بامتناع آمن؛ ولا يدعم النظام حالياً الإدخال الصوتي أو مسح المستندات (OCR).", C_TEAL),
        ("البداية الباردة والكاش المحلي", "أول طلب بعد السكون يستغرق ~3–5 ثوانٍ لتحميل ONNX؛ والكاش الحالي داخل ذاكرة الحاوية (مناسب لميزانية الطلاب).", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(lims):
        row, col_i = divmod(i, 2)
        x = 0.89 + (1 - col_i) * 5.90
        y = 1.55 + row * 2.35
        add_template_card(s28, x, y, 5.65, 2.05, t, d, accent=col, title_size=15, body_size=13)

    # =========================================================================
    # SLIDE 29 — Future Improvements & Roadmap (1 min)
    # =========================================================================
    s29 = add_content_slide(29, "التحسينات المستقبلية وخارطة الطريق (Phase 2)", "1 دقيقة",
                            "الشريحة 29 (دقيقة واحدة): استعراض الخطوات العملية لتطوير حقي بعد التخرج: التحديث الدوري الآلي، توسيع الوزارات، التفاعل الصوتي، وRedis.")
    add_flow_row(s29, 1.55, ["النسخة الحالية\n(v1.0.0-rc1 على Azure)", "حوكمة ومراقبة\nالتحديث الدوري", "توسيع الجهات\nوالصوت وRedis"], height=0.95)
    add_template_card(s29, 6.80, 2.90, 5.64, 3.35, "توسيع المحتوى والحوكمة",
                      "• فحص أسبوعي آلي لتغيّرات صفحات .gov.eg عبر مقارنة SHA-256 وتنبيه المراجعين.\n\n"
                      "• إضافة وزارات الصحة والتعليم والشهر العقاري والمحافظات.\n\n"
                      "• اعتماد قانوني رسمي متعدد المستويات عبر /review وEntra ID.", C_BLUE, 14.5, 12.5)
    add_template_card(s29, 0.89, 2.90, 5.64, 3.35, "التوسع التقني وإمكانية الوصول",
                      "• إضافة التفاعل الصوتي بالعامية المصرية (STT/TTS) لخدمة كبار السن.\n\n"
                      "• الترقية إلى Azure Cache for Redis والتوسع الأفقي متعدد النسخ.\n\n"
                      "• دعم إرشاد إنجليزي للمقيمين والسياح مستند لنفس الأدلة الرسمية.", C_TEAL, 14.5, 12.5)

    # =========================================================================
    # SLIDE 30 — Closing Slide (Exact Supplied Template Navy Identity) (1 min)
    # =========================================================================
    s30 = prs.slides.add_slide(blank_layout)
    set_bg(s30, C_NAVY)
    add_text(s30, 0.89, 1.65, 11.55, 1.15, "حقي (HAQI): جعل معلومات الخدمات الحكومية\nأسهل في الوصول وأكثر موثوقية", size=34, bold=True, color=C_WHITE, align=PP_ALIGN.RIGHT, font=FONT_HEAD)
    add_text(s30, 0.89, 2.98, 11.55, 0.80, "يجمع «حقي» بين الاسترجاع الهجين من 151 مصدراً حكومياً موثّقاً (.gov.eg) والتوليد السريع عبر Azure AI GPT-4.1-mini مع التحقق الصارم من الأدلة والامتناع الآمن.", size=15.5, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.RIGHT)
    add_text(s30, 0.89, 4.05, 11.55, 0.55, "شكراً لحسن استماعكم  ·  نرحب بأسئلة ومناقشة اللجنة الموقرة", size=24, bold=True, color=C_WHITE, align=PP_ALIGN.RIGHT, font=FONT_HEAD)
    add_text(s30, 0.89, 4.78, 11.55, 0.50, "حقي — اعرف حقك، افهم الإجراءات، وخد خطوتك الجاية بثقة", size=20, bold=True, color=C_TEAL, align=PP_ALIGN.RIGHT)
    add_text(s30, 0.89, 5.55, 11.55, 0.65,
             "النظام الحي: https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io\n"
             "صفحة المراجعة المحمية (Entra ID): /review   |   المستودع: https://github.com/RipLinux/HAQI",
             size=12, color=RGBColor(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT, rtl=False)
    add_text(s30, 0.89, 6.78, 7.2, 0.30, "HAQI · Graduation Project Defense", size=11, color=RGBColor(0x94, 0xA3, 0xB8), align=PP_ALIGN.LEFT, rtl=False)
    add_logo_pill_footer(s30, dark=True)
    s30.notes_slide.notes_text_frame.text = "الشريحة 30 (دقيقة واحدة): ختام العرض التقديمي (إجمالي 40 دقيقة)، شكر اللجنة الموقرة، وفتح باب الأسئلة والنقاش الفني والأكاديمي."

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"ADAPTED_PPTX={OUT_PPTX}")
    print(f"SLIDE_COUNT={len(prs.slides)}")
    print(f"SLIDES_WITH_NOTES={sum(1 for s in prs.slides if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip())}")


if __name__ == "__main__":
    build()
