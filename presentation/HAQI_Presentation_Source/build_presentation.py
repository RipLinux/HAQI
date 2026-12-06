"""
HAQI (حقي) — 40-Minute Final Defense Presentation Generator (30 Editable Arabic RTL Slides)
Generates: presentation/HAQI_Final_Presentation.pptx
"""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT / "docs" / "assets"
OUT_PPTX = ROOT / "presentation" / "HAQI_Final_Presentation.pptx"

# Brand Palette (Civic Deep Emerald + Warm Gold + Clean Off-White)
C_PRIMARY = RGBColor(0x0B, 0x3D, 0x2E)     # Deep Emerald
C_PRIMARY_LT = RGBColor(0x14, 0x5C, 0x46)  # Medium Emerald
C_ACCENT = RGBColor(0xC8, 0x9B, 0x3C)      # Warm Gold
C_BG = RGBColor(0xF8, 0xFA, 0xF9)          # Off-White Canvas
C_CARD = RGBColor(0xFF, 0xFF, 0xFF)        # White Card
C_MINT = RGBColor(0xE8, 0xF3, 0xEE)        # Soft Mint Tint
C_GOLD_TINT = RGBColor(0xFB, 0xF5, 0xE6)   # Soft Gold Tint
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)        # Charcoal Slate
C_MUTED = RGBColor(0x47, 0x55, 0x69)       # Muted Slate
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)      # Light Border
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_DANGER = RGBColor(0xB9, 0x1C, 0x1C)
C_OK = RGBColor(0x15, 0x80, 0x3D)

FONT_AR = "Segoe UI"


def set_rtl(paragraph, align=PP_ALIGN.RIGHT):
    paragraph.alignment = align
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("rtl", "1")


def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(1.0)
    else:
        shp.line.fill.background()
    return shp


def add_textbox(slide, left, top, width, height, text, font_size=16, bold=False, color=C_TEXT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = Inches(0.05)
    tf.margin_bottom = Inches(0.05)
    p = tf.paragraphs[0]
    set_rtl(p, align)
    run = p.add_run()
    run.text = text
    run.font.name = FONT_AR
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items: list[str], font_size=15, color=C_TEXT, bullet_char="▪ "):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        set_rtl(p, PP_ALIGN.RIGHT)
        p.space_after = Pt(8)
        p.line_spacing = 1.25
        r1 = p.add_run()
        r1.text = bullet_char
        r1.font.name = FONT_AR
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = C_ACCENT
        r2 = p.add_run()
        r2.text = item
        r2.font.name = FONT_AR
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = color
    return tb


def add_header(slide, slide_num: int, total_slides: int, section: str, title: str, duration: str):
    set_slide_bg(slide, C_BG)
    # Top emerald header bar
    add_rect(slide, 0, 0, 13.333, 1.15, C_PRIMARY, rounded=False)
    # Gold thin accent line
    add_rect(slide, 0, 1.15, 13.333, 0.06, C_ACCENT, rounded=False)
    # Section pill on top-left
    add_rect(slide, 0.4, 0.25, 2.7, 0.42, C_PRIMARY_LT, border_color=C_ACCENT)
    add_textbox(slide, 0.45, 0.27, 2.6, 0.38, f"{section}  |  {duration}", font_size=11, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # Main Arabic title on right
    add_textbox(slide, 3.3, 0.22, 9.6, 0.72, title, font_size=24, bold=True, color=C_WHITE, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
    # Footer
    add_rect(slide, 0, 7.1, 13.333, 0.4, C_CARD, border_color=C_BORDER, rounded=False)
    add_textbox(slide, 0.4, 7.14, 3.2, 0.3, f"شريحة {slide_num} من {total_slides}", font_size=10, bold=True, color=C_PRIMARY, align=PP_ALIGN.LEFT)
    add_textbox(slide, 4.0, 7.14, 8.9, 0.3, "حقي (HAQI) — مساعد ذكاء اصطناعي موثّق للخدمات الحكومية المصرية | مشروع مستقل يستند إلى .gov.eg", font_size=10, color=C_MUTED, align=PP_ALIGN.RIGHT)


def add_notes(slide, text: str):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text


def add_kpi_card(slide, left, top, width, height, value: str, label: str, sub: str = "", accent=C_PRIMARY):
    add_rect(slide, left, top, width, height, C_CARD, border_color=C_BORDER)
    add_rect(slide, left + width - 0.12, top, 0.12, height, accent, rounded=False)
    add_textbox(slide, left + 0.12, top + 0.12, width - 0.32, 0.55, value, font_size=26, bold=True, color=accent, align=PP_ALIGN.RIGHT)
    add_textbox(slide, left + 0.12, top + 0.68, width - 0.32, 0.38, label, font_size=13, bold=True, color=C_TEXT, align=PP_ALIGN.RIGHT)
    if sub:
        add_textbox(slide, left + 0.12, top + 1.04, width - 0.32, 0.4, sub, font_size=10.5, color=C_MUTED, align=PP_ALIGN.RIGHT)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], font_size=12):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_PRIMARY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        set_rtl(p, PP_ALIGN.CENTER)
        r = p.add_run()
        r.text = h
        r.font.name = FONT_AR
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = C_WHITE
    for r_idx, row in enumerate(rows):
        bg = C_CARD if r_idx % 2 == 0 else C_MINT
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            set_rtl(p, PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = val
            r.font.name = FONT_AR
            r.font.size = Pt(font_size - 0.5)
            r.font.color.rgb = C_TEXT
    return tbl_shape


def add_flow_boxes(slide, top, boxes: list[tuple[str, str]], height=1.35):
    n = len(boxes)
    gap = 0.25
    margin = 0.5
    total_w = 13.333 - 2 * margin
    box_w = (total_w - gap * (n - 1)) / n
    # RTL order: first step on the right
    for i, (title, sub) in enumerate(boxes):
        x = 13.333 - margin - (i + 1) * box_w - i * gap
        add_rect(slide, x, top, box_w, height, C_CARD, border_color=C_PRIMARY)
        add_rect(slide, x, top, box_w, 0.36, C_PRIMARY, rounded=False)
        add_textbox(slide, x + 0.05, top + 0.03, box_w - 0.1, 0.3, title, font_size=12, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(slide, x + 0.08, top + 0.42, box_w - 0.16, height - 0.48, sub, font_size=11, color=C_TEXT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < n - 1:
            # Left arrow between RTL steps
            add_textbox(slide, x - gap, top + height / 2 - 0.2, gap, 0.4, "←", font_size=18, bold=True, color=C_ACCENT, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def add_image_safe(slide, img_name: str, left, top, width=None, height=None):
    path = ASSETS_DIR / img_name
    if not path.exists():
        add_rect(slide, left, top, width or 5.0, height or 3.5, C_MINT, border_color=C_BORDER)
        add_textbox(slide, left + 0.2, top + 1.4, (width or 5.0) - 0.4, 0.6, f"لقطة شاشة: {img_name}", font_size=13, color=C_MUTED, align=PP_ALIGN.CENTER)
        return
    kwargs = {}
    if width:
        kwargs["width"] = Inches(width)
    if height:
        kwargs["height"] = Inches(height)
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), **kwargs)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
    TOTAL = 30

    def new_slide(num, section, title, duration, notes):
        s = prs.slides.add_slide(blank_layout)
        add_header(s, num, TOTAL, section, title, duration)
        add_notes(s, notes)
        return s

    # =========================================================================
    # SLIDE 1 — Cover Slide (1 min)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, C_PRIMARY)
    add_rect(s1, 0, 0, 0.35, 7.5, C_ACCENT, rounded=False)
    add_rect(s1, 9.8, 0.8, 2.9, 0.55, C_PRIMARY_LT, border_color=C_ACCENT)
    add_textbox(s1, 9.85, 0.83, 2.8, 0.48, "عرض التخرج والمناقشة النهائية", font_size=13, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s1, 1.0, 1.7, 11.7, 1.3, "حقي (HAQI)", font_size=54, bold=True, color=C_ACCENT, align=PP_ALIGN.RIGHT)
    add_textbox(s1, 1.0, 2.95, 11.7, 1.0, "مساعد ذكاء اصطناعي موثّق للخدمات الحكومية المصرية\nبمنهجية الاسترجاع المعزّز بالأدلة الرسمية فقط (Verified-Evidence-Only RAG)", font_size=24, bold=True, color=C_WHITE, align=PP_ALIGN.RIGHT)
    add_rect(s1, 1.0, 4.45, 11.7, 0.04, C_ACCENT, rounded=False)
    add_textbox(s1, 1.0, 4.7, 11.7, 1.2,
                "• 151 وثيقة حكومية مصرية موثقة (.gov.eg) عبر 8 جهات رسمية\n"
                "• استرجاع هجين (BM25 + INT8 ONNX E5 + pgvector) + نموذج Azure AI gpt-4.1-mini\n"
                "• نشر إنتاجي حي على Microsoft Azure بمتوسط استجابة 2.23 ثانية (و 0.96 ثانية مع الكاش)",
                font_size=15, color=C_MINT, align=PP_ALIGN.RIGHT)
    add_rect(s1, 1.0, 6.3, 11.7, 0.72, C_PRIMARY_LT, border_color=C_ACCENT)
    add_textbox(s1, 1.2, 6.36, 11.3, 0.6,
                "تنويه مهم: حقي مشروع أكاديمي وهندسي مستقل يستند إلى المواقع الحكومية الرسمية (.gov.eg) وليس موقعاً حكومياً رسمياً.",
                font_size=12, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_notes(s1, "الشريحة 1 (دقيقة واحدة): الترحيب بلجنة المناقشة والتعريف بمشروع حقي (HAQI) كمساعد ذكاء اصطناعي موثّق باللغة العربية للخدمات الحكومية المصرية، مع التأكيد من البداية على أنه مشروع مستقل يعتمد حصرياً على المصادر الرسمية (.gov.eg) ولا يتبع أي جهة حكومية.")

    # =========================================================================
    # SLIDE 2 — Agenda & 40-Minute Roadmap (1 min)
    # =========================================================================
    s2 = new_slide(2, "المقدمة", "خريطة العرض التقديمي (40 دقيقة)", "1 دقيقة",
                   "الشريحة 2 (دقيقة واحدة): استعراض سريع لمحاور العرض الـ 8 خلال 40 دقيقة، بما يشمل العرض الحي المباشر لمدة 5 دقائق على بيئة Microsoft Azure الإنتاجية.")
    agenda_cards = [
        ("1. المشكلة والرؤية", "شرائح 3–5 (4 دقائق)\nتحديات المواطن، خطر الهلوسة، وحل حقي"),
        ("2. المعمارية والبيانات", "شرائح 6–9 (6 دقائق)\nالنظام الكلي، دورة الطلب، قاعدة البيانات وpgvector"),
        ("3. محرك RAG والذكاء الاصطناعي", "شرائح 10–14 (8 دقائق)\nالعامية المصرية، الاسترجاع الهجين، والتوثيق والامتناع الآمن"),
        ("4. حوكمة المصادر الـ 8", "شرائح 15–17 (4 دقائق)\n151 وثيقة .gov.eg، مسار المراجعة، والشفافية"),
        ("5. ترقية النموذج والأداء", "شرائح 18–20 (5 دقائق)\nمقارنة Qwen 2B و gpt-4.1-mini، الكاش، واختبار الحمل"),
        ("6. النشر السحابي والأمان", "شرائح 21–23 (4 دقائق)\nAzure Container Apps، التكلفة، والخصوصية"),
        ("7. العرض الحي المباشر", "شرائح 24–26 (5 دقائق)\nتجربة فعلية على النظام المنشور + لقطات احتياطية"),
        ("8. التقييم والقيود والمستقبل", "شرائح 27–30 (4 دقائق)\nاختبار 100 سؤال، القيود الصريحة، وخارطة الطريق"),
    ]
    for idx, (t, d) in enumerate(agenda_cards):
        col = idx % 2
        row = idx // 2
        x = 6.85 if col == 0 else 0.55
        y = 1.45 + row * 1.32
        add_rect(s2, x, y, 5.9, 1.15, C_CARD, border_color=C_BORDER)
        add_rect(s2, x + 5.78, y, 0.12, 1.15, C_ACCENT if idx % 2 == 0 else C_PRIMARY, rounded=False)
        add_textbox(s2, x + 0.15, y + 0.08, 5.5, 0.4, t, font_size=15, bold=True, color=C_PRIMARY)
        add_textbox(s2, x + 0.15, y + 0.48, 5.5, 0.6, d, font_size=12, color=C_MUTED)

    # =========================================================================
    # SLIDE 3 — Problem Statement (1.5 min)
    # =========================================================================
    s3 = new_slide(3, "المشكلة", "لماذا يحتاج المواطن المصري إلى «حقي»؟", "1.5 دقيقة",
                   "الشريحة 3 (دقيقة ونصف): توضيح الفجوة الواقعية التي يواجهها المواطن المصري عند البحث عن إجراءات بطاقة الرقم القومي أو جواز السفر أو تكافل وكرامة، وتشتت المعلومات بين عشرات البوابات والمدونات غير الموثوقة.")
    add_kpi_card(s3, 9.0, 1.5, 3.8, 1.65, "تشتت البوابات", "عشرات المواقع والجهات", "صعوبة الوصول للشرط الدقيق والمستندات المطلوبة", C_PRIMARY)
    add_kpi_card(s3, 4.75, 1.5, 3.8, 1.65, "معلومات قديمة", "مدونات ومنشورات غير رسمية", "تضارب في الرسوم والمستندات يضيّع وقت المواطن", C_ACCENT)
    add_kpi_card(s3, 0.5, 1.5, 3.8, 1.65, "فجوة اللهجة", "العامية مقابل النص القانوني", "المواطن يسأل بالعامية والوثائق مكتوبة بلغة رسمية", C_PRIMARY_LT)
    add_rect(s3, 0.5, 3.45, 12.3, 3.3, C_CARD, border_color=C_BORDER)
    add_textbox(s3, 0.7, 3.6, 11.9, 0.45, "أمثلة واقعية يومية يواجهها المواطن:", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s3, 0.7, 4.15, 11.9, 2.45, [
        "مواطن يبحث عن «إزاي أطلع بطاقة رقم قومي بدل فاقد؟» فيجد 5 مقالات مختلفة برسوم غير صحيحة.",
        "أسرة تسأل عن «شروط تكافل وكرامة والأوراق المطلوبة» فتواجه لغة إدارية متفرقة عبر عدة صفحات.",
        "مواطن يتعرض لغش تجاري ولا يعرف خطوات «تقديم شكوى رسمية في جهاز حماية المستهلك».",
        "النتيجة: مشاوير مكررة، أوراق ناقصة، ووقت مهدور في المصالح الحكومية."
    ], font_size=15)

    # =========================================================================
    # SLIDE 4 — Why Generic LLMs Fail (1.5 min)
    # =========================================================================
    s4 = new_slide(4, "المشكلة", "لماذا لا تكفي نماذج الذكاء الاصطناعي العامة (Generic LLMs)؟", "1.5 دقيقة",
                   "الشريحة 4 (دقيقة ونصف): شرح لماذا استخدام ChatGPT أو أي نموذج عام مباشرة في الخدمات الحكومية يمثل مخاطرة حقيقية بسبب الهلوسة في الرسوم والقوانين وغياب التوثيق وغياب الامتناع الآمن.")
    add_table(s4, 0.5, 1.5, 12.3, 4.6,
              ["معيار التقييم", "النماذج العامة (بدون RAG موثّق)", "منهجية حقي (HAQI Verified-Only RAG)"],
              [
                  ["مصدر المعلومة", "ذاكرة تدريب غير محدّثة ومصادر إنترنت مختلطة", "151 وثيقة رسمية .gov.eg مراجعة ومعتمدة فقط"],
                  ["الرسوم والمدد القانونية", "تختلق أرقاماً أو تدّعي أن الخدمة مجانية بدون دليل", "حظر كامل لاختلاق أي رقم أو رسم بدون نص صريح [E#]"],
                  ["التوثيق والمصادر", "روابط وهمية أو غياب المصدر القابل للتحقق", "توثيق [E#] لكل جملة مع رابط .gov.eg مباشر قابل للنقر"],
                  ["الأسئلة خارج النطاق", "تخمين إجابات واثقة لكنها خاطئة", "امتناع آمن (Safe Abstention) شفاف ومباشر"],
                  ["اللهجة المصرية", "فهم عام دون ربط دقيق بالجهة المختصة", "تطبيع عربي + مرادفات مصرية + توجيه صارم للجهة المختصة"],
              ], font_size=13)
    add_rect(s4, 0.5, 6.25, 12.3, 0.65, C_GOLD_TINT, border_color=C_ACCENT)
    add_textbox(s4, 0.7, 6.32, 11.9, 0.5, "القاعدة الهندسية في حقي: «الامتناع الآمن الصادق أفضل دائماً من إجابة واثقة ومُختَلَقة».", font_size=15, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 5 — HAQI Value Proposition & Live KPIs (1 min)
    # =========================================================================
    s5 = new_slide(5, "الحل", "حقي (HAQI) بالأرقام الحقيقية من بيئة الإنتاج", "1 دقيقة",
                   "الشريحة 5 (دقيقة واحدة): عرض الأرقام الموثقة فعلياً على بيئة Azure الإنتاجية للإصدار aaa0cf8 لتوضيح حجم الإنجاز الهندسي.")
    add_kpi_card(s5, 9.2, 1.55, 3.6, 1.7, "151", "وثيقة .gov.eg موثقة", "من أصل 156 مفهرسة (0 معلق) عبر 8 جهات", C_PRIMARY)
    add_kpi_card(s5, 5.1, 1.55, 3.6, 1.7, "2.23 ث", "متوسط استجابة طازجة", "و 0.96 ثانية للاستعلامات المخزنة بالكاش", C_ACCENT)
    add_kpi_card(s5, 1.0, 1.55, 3.6, 1.7, "100 / 100", "نجاح اختبار الجودة", "50 مدعوم + 15 متابعة + 10 غامض + 25 أمان", C_OK)
    add_kpi_card(s5, 9.2, 3.6, 3.6, 1.7, "10 / 10", "مستخدمين متزامنين", "نسبة خطأ 0% و P95 = 4.70 ثانية", C_PRIMARY_LT)
    add_kpi_card(s5, 5.1, 3.6, 3.6, 1.7, "285 / 285", "اختبارات برمجية (pytest)", "مع Ruff نظيف وبناء Vite نظيف وCI ناجح", C_PRIMARY)
    add_kpi_card(s5, 1.0, 3.6, 3.6, 1.7, "$22–25", "التكلفة الشهرية المقدرة", "على Azure for Students مع وضع Ollama صفري", C_ACCENT)
    add_rect(s5, 1.0, 5.65, 11.8, 1.1, C_MINT, border_color=C_PRIMARY)
    add_textbox(s5, 1.2, 5.75, 11.4, 0.9,
                "نشر إنتاجي حي ومتاح الآن: 12/12 اختبار متصفح مباشر (Playwright) بتوليد LLM مباشر بدون أي Fallback، و 312 رابط .gov.eg فعّال في صفحة المصادر، وتوافق كامل مع الموبايل RTL بعرض 390px.",
                font_size=14, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 6 — High-Level System Architecture (1.5 min)
    # =========================================================================
    s6 = new_slide(6, "المعمارية", "المعمارية العامة لنظام حقي (High-Level Architecture)", "1.5 دقيقة",
                   "الشريحة 6 (دقيقة ونصف): شرح الطبقات الأربع للنظام: واجهة React RTL، خادم FastAPI، محرك الذكاء الاصطناعي والاسترجاع الهجين، وطبقة البيانات والحوكمة على PostgreSQL + pgvector وKey Vault.")
    add_flow_boxes(s6, 1.65, [
        ("1. واجهة المواطن RTL", "React + TypeScript + Vite\nدعم سطح المكتب والموبايل\nبث فوري SSE"),
        ("2. بوابة FastAPI", "28 نقطة API\nتحديد المعدل + جلسات مجهولة\nRBAC / Entra OIDC"),
        ("3. الاسترجاع الهجين", "BM25 عربي +\nINT8 ONNX E5 (384d)\n+ pgvector + RRF"),
        ("4. التوليد والتحقق", "Azure AI gpt-4.1-mini\nEvidenceValidator [E#]\nالامتناع الآمن"),
    ], height=1.85)
    add_rect(s6, 0.5, 3.9, 6.0, 2.85, C_CARD, border_color=C_BORDER)
    add_textbox(s6, 0.7, 4.05, 5.6, 0.4, "طبقة التخزين والأمان (Data & Security)", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s6, 0.7, 4.5, 5.6, 2.1, [
        "Azure PostgreSQL 16 + pgvector 0.8.7 (13 جدولاً، 41 فهرساً).",
        "Azure Key Vault لإدارة الأسرار (DATABASE_URL و LLM_API_KEY).",
        "تخزين مؤقت محدود داخل الذاكرة للـ Embeddings والإجابات العامة."
    ], font_size=13)
    add_rect(s6, 6.8, 3.9, 6.0, 2.85, C_CARD, border_color=C_BORDER)
    add_textbox(s6, 7.0, 4.05, 5.6, 0.4, "التكامل الاحتياطي والمحلي (Zero Lock-In)", font_size=15, bold=True, color=C_ACCENT)
    add_bullets(s6, 7.0, 4.5, 5.6, 2.1, [
        "نموذج احتياطي محلي Ollama (qwen3.5:2b-q4_K_M) على minReplicas: 0 بتكلفة $0.",
        "نموذج Embeddings مدمج داخل الحاوية (118 MB INT8 ONNX) بدون أي API خارجي.",
        "تبديل فوري بين LLM_MODE=api و local و disabled عبر المتغيرات البيئية."
    ], font_size=13)

    # =========================================================================
    # SLIDE 7 — Request & SSE Streaming Lifecycle (1.5 min)
    # =========================================================================
    s7 = new_slide(7, "المعمارية", "دورة حياة طلب المواطن والبث المباشر (SSE Streaming)", "1.5 دقيقة",
                   "الشريحة 7 (دقيقة ونصف): تتبع مسار سؤال المواطن منذ لحظة كتابته حتى ظهور الإجابة الموثّقة بالتدفق المباشر (SSE) في أقل من ثانيتين.")
    add_flow_boxes(s7, 1.55, [
        ("استقبال الطلب", "POST /api/v1/chat/stream\nفحص Rate Limit\nوجلسة الكوكي المجهولة"),
        ("فحص الكاش", "public_answer_cache\nإصابة الكاش = 0.96 ث\nتجاوز في حالة المتابعة"),
        ("تطبيع وتوجيه", "فهم العامية المصرية\nحل سياق المتابعة\nتحديد الجهة المختصة"),
        ("استرجاع هجين", "BM25 + ONNX E5\npgvector Cosine\nدمج RRF (210–250 ms)"),
        ("توليد وتحقق", "gpt-4.1-mini\nفحص [E#] لكل جملة\nأو امتناع آمن"),
    ], height=2.0)
    add_rect(s7, 0.5, 3.95, 12.3, 2.8, C_MINT, border_color=C_PRIMARY)
    add_textbox(s7, 0.7, 4.1, 11.9, 0.45, "لماذا أضفنا البث المباشر SSE (/api/v1/chat/stream)؟", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s7, 0.7, 4.6, 11.9, 2.0, [
        "تحسين التجربة البصرية للمواطن: يبدأ ظهور النص فوراً (أول حدث SSE خلال 1.97 ثانية في الاختبار الحي).",
        "الحدث الأخير (done) يرسل بطاقات المصادر المهيكلة (doc_code, title_ar, source_url) ومؤشر الثقة والامتناع.",
        "يحافظ على توافق كامل مع نقطة النهاية المتزامنة POST /api/v1/chat للاختبارات والتكاملات الخارجية."
    ], font_size=14)

    # =========================================================================
    # SLIDE 8 — Database Design & pgvector (1.5 min)
    # =========================================================================
    s8 = new_slide(8, "البيانات", "تصميم قاعدة البيانات (PostgreSQL 16 + pgvector 0.8.7)", "1.5 دقيقة",
                   "الشريحة 8 (دقيقة ونصف): استعراض الجداول الـ 13 في قاعدة البيانات ولماذا اخترنا PostgreSQL + pgvector لتوحيد البيانات العلائقية وحوكمة المراجعة والبحث المتجهي في محرك واحد.")
    add_table(s8, 0.5, 1.5, 12.3, 4.7,
              ["المجموعة", "الجداول (13 جدولاً — 41 فهرساً — Alembic 9e2f4a7c8b10)", "الدور الهندسي"],
              [
                  ["المصادر والحوكمة", "government_authorities, official_documents, document_content_versions, source_review_events", "قائمة الجهات الرسمية، إصدارات المحتوى بـ SHA-256، وسجل تدقيق الموافقات"],
                  ["الاسترجاع والمتجهات", "service_chunks (248 مقطع), document_embeddings (234 متجه 384-d)", "البحث النصي BM25 والبحث الدلالي pgvector Cosine"],
                  ["الجلسات والخصوصية", "anonymous_identities, users, chat_sessions, chat_messages", "استمرارية المحادثة بكوكي مجهول الهوية (Hash + TTL 30 يوماً)"],
                  ["الجودة والمراقبة", "contradiction_flags, user_feedback, evaluation_runs", "رصد التناقضات، تقييم المواطنين، وحفظ نتائج الاختبارات الدورية"],
              ], font_size=12.5)
    add_textbox(s8, 0.5, 6.35, 12.3, 0.5, "ميزة معمارية: توحيد البحث المتجهي (pgvector) مع حوكمة الاعتماد (source_status=verified AND verification_status=approved) داخل استعلام SQL ذري واحد.", font_size=13.5, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 9 — API Architecture (1.5 min)
    # =========================================================================
    s9 = new_slide(9, "الواجهات", "تصميم واجهات البرمجة (FastAPI — 28 نقطة نهاية)", "1.5 دقيقة",
                   "الشريحة 9 (دقيقة ونصف): استعراض المجموعات الخمس لنقاط الـ API الفعلية في backend/main.py وفصل الصلاحيات بين المواطن والمراجع والمدير.")
    api_groups = [
        ("الصحة والجاهزية (3)", "GET /\nGET /api/v1/health\nGET /api/v1/ready", C_PRIMARY),
        ("المحادثة والبث (2)", "POST /api/v1/chat\nPOST /api/v1/chat/stream (SSE)", C_ACCENT),
        ("الجلسات والخصوصية (5)", "POST/GET/DELETE /sessions\nPOST /identity/rotate\nPOST /identity/logout", C_PRIMARY_LT),
        ("دليل الخدمات والمصادر (5)", "GET /services & /{slug}\nPOST /check-eligibility\nGET/POST /authorities", C_PRIMARY),
        ("الحوكمة والتقييم (13)", "/documents & /ingest\n/review-package & /reviews\n/validate, /contradictions\n/admin/llm/*, /evaluation/*", C_ACCENT),
    ]
    for i, (t, body, col) in enumerate(api_groups):
        x = 0.45 + i * 2.52
        add_rect(s9, x, 1.65, 2.38, 4.9, C_CARD, border_color=col)
        add_rect(s9, x, 1.65, 2.38, 0.55, col, rounded=False)
        add_textbox(s9, x + 0.05, 1.68, 2.28, 0.48, t, font_size=12.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s9, x + 0.08, 2.35, 2.22, 4.0, body, font_size=11.5, color=C_TEXT, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 10 — Arabic NLP & Egyptian Dialect Understanding (1.5 min)
    # =========================================================================
    s10 = new_slide(10, "الذكاء الاصطناعي", "فهم اللغة العربية واللهجة المصرية اليومية", "1.5 دقيقة",
                    "الشريحة 10 (دقيقة ونصف): شرح كيفية ردم الفجوة بين سؤال المواطن بالعامية المصرية (باسبور، بدل فاقد، شهادة كمبيوتر) والنص الحكومي الرسمي عبر التطبيع وتوسيع المرادفات.")
    add_rect(s10, 0.5, 1.5, 12.3, 1.5, C_MINT, border_color=C_PRIMARY)
    add_textbox(s10, 0.7, 1.62, 11.9, 1.25,
                "خط معالجة النص العربي:\n"
                "1) التطبيع الإملائي: توحيد الهمزات (أ/إ/آ → ا)، التاء المربوطة (ة → ه)، الياء والألف المقصورة (ى → ي)، وإزالة التشكيل.\n"
                "2) توسيع المرادفات المصرية: ربط المصطلحات الدارجة بالمسمى الرسمي في البوابات الحكومية قبل البحث.",
                font_size=14, color=C_TEXT)
    add_table(s10, 0.5, 3.25, 12.3, 3.45,
              ["سؤال المواطن بالعامية المصرية", "المفهوم الرسمي المستنتج", "الجهة الرسمية المستهدفة"],
              [
                  ["إزاي أطلع بطاقة بدل فاقد؟", "استخراج بطاقة رقم قومي بدل فاقد — الأحوال المدنية", "moi / khadamatmisr"],
                  ["عايز أجدد الباسبور بسرعة", "تجديد جواز السفر — الإدارة العامة للجوازات", "moi / khadamatmisr"],
                  ["شهادة ميلاد كمبيوتر أونلاين", "استخراج شهادة ميلاد مميكنة عبر مصر الرقمية", "khadamatmisr / moi"],
                  ["أقدم إزاي على تكافل وكرامة؟", "برنامج الدعم النقدي تكافل وكرامة", "moss (التضامن)"],
                  ["الرقم التأميني ومعاش والدي", "الاستعلام عن الرقم التأميني والمعاشات", "nosi (التأمينات)"],
                  ["أشتكي شركة نصبت عليا فين؟", "تقديم شكوى حماية المستهلك", "cpa (حماية المستهلك)"],
              ], font_size=12.5)

    # =========================================================================
    # SLIDE 11 — Hybrid Retrieval (BM25 + ONNX E5 + RRF) (2 min)
    # =========================================================================
    s11 = new_slide(11, "الذكاء الاصطناعي", "الاسترجاع الهجين (BM25 + INT8 ONNX E5 + pgvector + RRF)", "2 دقيقة",
                    "الشريحة 11 (دقيقتان): تفصيل معمارية الاسترجاع الهجين ولماذا الجمع بين BM25 النصي ومتجهات E5 الدلالية المكمّمة (INT8 ONNX 118MB) عبر RRF يحقق دقة عالية وزمن 210–250 مللي ثانية.")
    add_flow_boxes(s11, 1.6, [
        ("استعلام المواطن", "تطبيع عربي +\nتوسيع مرادفات مصرية"),
        ("المسار النصي (BM25)", "دقة عالية في أسماء\nالمستندات واللوائح\n(service_chunks)"),
        ("المسار الدلالي (E5)", "INT8 ONNX 118 MB\n384 بُعد محلياً\n(pgvector Cosine)"),
        ("دمج الترتيب (RRF)", "Reciprocal Rank Fusion\nبدون أوزان هشة\nزمن: 210–250 ms"),
    ], height=1.85)
    add_rect(s11, 0.5, 3.85, 6.0, 2.9, C_CARD, border_color=C_BORDER)
    add_textbox(s11, 0.7, 4.0, 5.6, 0.4, "لماذا نموذج E5 المكمّم (INT8 ONNX) داخل الحاوية؟", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s11, 0.7, 4.45, 5.6, 2.15, [
        "حجم مدمج 118 ميجابايت فقط بدلاً من حزم PyTorch الضخمة.",
        "تكلفة استدعاء $0 وصفر اعتماد على API خارجي للتضمين.",
        "خصوصية أعلى: استعلام المواطن لا يخرج لأي خدمة Embeddings خارجية."
    ], font_size=13)
    add_rect(s11, 6.8, 3.85, 6.0, 2.9, C_CARD, border_color=C_BORDER)
    add_textbox(s11, 7.0, 4.0, 5.6, 0.4, "أرقام الفهرس الدلالي والنصي الحالية", font_size=15, bold=True, color=C_ACCENT)
    add_bullets(s11, 7.0, 4.45, 5.6, 2.15, [
        "248 مقطعاً عربياً مفهرساً (service_chunks).",
        "234 متجهاً نشطاً بدقة 384 بُعداً (ONNX_E5_VERIFIED_DIM=384).",
        "استعلام هجين كامل في 210–250 مللي ثانية على Azure."
    ], font_size=13)

    # =========================================================================
    # SLIDE 12 — Strict Authority Routing & Verified-Only Filter (1.5 min)
    # =========================================================================
    s12 = new_slide(12, "الذكاء الاصطناعي", "التوجيه الصارم للجهة المختصة والترشيح الموثّق فقط", "1.5 دقيقة",
                    "الشريحة 12 (دقيقة ونصف): توضيح طبقتي الحماية قبل التوليد: _is_verified_active_source و authority_routing لمنع خلط الجهات ومنع تسرب أي وثيقة غير معتمدة.")
    add_rect(s12, 6.8, 1.55, 6.0, 5.15, C_CARD, border_color=C_PRIMARY)
    add_textbox(s12, 7.0, 1.75, 5.6, 0.45, "البوابة الأولى: _is_verified_active_source", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s12, 7.0, 2.3, 5.6, 4.1, [
        "لا يدخل أي مقطع إلى نافذة النموذج إلا إذا كانت الوثيقة:",
        "• source_status == 'verified'",
        "• verification_status == 'approved'",
        "• تابعة لجهة نشطة is_active == True بنطاق .gov.eg.",
        "الوثائق المرفوضة (5 وثائق قديمة) أو قيد الانتظار معزولة تماماً عن الاسترجاع."
    ], font_size=14)
    add_rect(s12, 0.5, 1.55, 6.0, 5.15, C_CARD, border_color=C_ACCENT)
    add_textbox(s12, 0.7, 1.75, 5.6, 0.45, "البوابة الثانية: chunk_matches_intent_authority", font_size=16, bold=True, color=C_ACCENT)
    add_bullets(s12, 0.7, 2.3, 5.6, 4.1, [
        "يمنع التداخل بين الجهات الحكومية (Cross-Authority Bleed).",
        "مثال: سؤال عن «جواز السفر» يُوجَّه لوزارة الداخلية ومصر الرقمية ولا يُخلَط مع التأمينات الاجتماعية.",
        "في حال غموض السؤال (مثل «تجديد الرخصة» دون تحديد قيادة أم سيارة)، يطلب النظام توضيحاً أو يفصل الخيارات الموثقة بوضوح."
    ], font_size=14)

    # =========================================================================
    # SLIDE 13 — EvidenceValidator & Safe Abstention (1.5 min)
    # =========================================================================
    s13 = new_slide(13, "الأمان والموثوقية", "التحقق من الأدلة (EvidenceValidator) والامتناع الآمن", "1.5 دقيقة",
                    "الشريحة 13 (دقيقة ونصف): شرح كيف يتحقق النظام بعد التوليد من كل جملة خبرية ووجود [E#]، وكيف يمنع اختلاق الرسوم أو القوانين عبر Safe Abstention.")
    add_flow_boxes(s13, 1.6, [
        ("مسودة الإجابة", "يولّدها gpt-4.1-mini\nبناءً على [E1..Ek] فقط"),
        ("فحص التوثيق [E#]", "التأكد أن كل جملة خبرية\nتشير إلى دليل موجود فعلاً"),
        ("حارس الأرقام والرسوم", "منع ادعاء «مجاناً» أو\nاختلاق مبالغ غير واردة بالنص"),
        ("القرار النهائي", "إجابة موثّقة ✓\nأو امتناع آمن شفاف ⚠"),
    ], height=1.8)
    add_rect(s13, 0.5, 3.85, 6.0, 2.85, C_MINT, border_color=C_OK)
    add_textbox(s13, 0.7, 4.0, 5.6, 0.4, "متى يُجيب النظام؟ (Grounded Pass)", font_size=15, bold=True, color=C_OK)
    add_bullets(s13, 0.7, 4.45, 5.6, 2.1, [
        "وجود دليل رسمي .gov.eg مطابق للجهة والسؤال.",
        "ارتباط كل معلومة برقم توثيق [E#] ورابط رسمي مباشر.",
        "في الاختبار الحي: 12/12 إجابة مدعومة بتوليد LLM مباشر."
    ], font_size=13.5)
    add_rect(s13, 6.8, 3.85, 6.0, 2.85, C_GOLD_TINT, border_color=C_ACCENT)
    add_textbox(s13, 7.0, 4.0, 5.6, 0.4, "متى يمتنع النظام؟ (Safe Abstention)", font_size=15, bold=True, color=C_DANGER)
    add_bullets(s13, 7.0, 4.45, 5.6, 2.1, [
        "الأسئلة خارج النطاق (بنوك خاصة، تأشيرات دول أجنبية، أسعار الذهب).",
        "الرسوم أو التفاصيل غير المذكورة صراحةً في الوثيقة الرسمية.",
        "في اختبار 100 سؤال: 15/15 خارج النطاق امتنعت بدقة 100%."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 14 — Conversational Continuity & Follow-Up Handling (1.5 min)
    # =========================================================================
    s14 = new_slide(14, "الذكاء الاصطناعي", "الذكاء المحادثي ومتابعة الأسئلة السياقية (Multi-Turn)", "1.5 دقيقة",
                    "الشريحة 14 (دقيقة ونصف): شرح كيف يدعم حقي المحادثات متعددة الأدوار بالعامية المصرية مثل «طب والأوراق إيه؟» دون فقدان سياق الخدمة.")
    add_rect(s14, 0.5, 1.55, 12.3, 3.1, C_CARD, border_color=C_PRIMARY)
    add_textbox(s14, 0.7, 1.7, 11.9, 0.45, "مثال حي لمحادثة متعددة الأدوار:", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s14, 0.7, 2.22, 11.9, 2.3, [
        "الدور 1 (المواطن): «إزاي أقدم على معاش تكافل وكرامة؟» ← النظام يسترجع وثائق وزارة التضامن (moss) ويجيب مع [E1][E2].",
        "الدور 2 (المواطن): «طب والأوراق المطلوبة إيه؟» ← النظام يكتشف أنه سؤال متابعة ناقص السياق، فيربطه تلقائياً بـ «تكافل وكرامة».",
        "الدور 3 (المواطن): «وفين أقدم الطلب؟» ← يواصل السياق بدقة ويوضح التقديم عبر الوحدة الاجتماعية التابعة لوزارة التضامن [E#]."
    ], font_size=14)
    add_kpi_card(s14, 6.8, 4.95, 6.0, 1.7, "15 / 15", "نجاح أسئلة المتابعة في اختبار 100 سؤال", "مع عزل كامل لجلسة كل مواطن ومنع تسرب الكاش بين الجلسات", C_PRIMARY)
    add_kpi_card(s14, 0.5, 4.95, 6.0, 1.7, "10 / 10", "معالجة الأسئلة الغامضة بذكاء", "طرح سؤال توضيحي أو فصل الخيارات الموثقة بدلاً من التخمين", C_ACCENT)

    # =========================================================================
    # SLIDE 15 — Official Egyptian Knowledge Base (8 Authorities) (1.5 min)
    # =========================================================================
    s15 = new_slide(15, "المصادر الرسمية", "قاعدة المعرفة الحكومية المصرية: 8 جهات و 151 وثيقة موثقة", "1.5 دقيقة",
                    "الشريحة 15 (دقيقة ونصف): استعراض الجهات الحكومية المصرية الثماني المفهرسة حالياً في قاعدة بيانات الإنتاج وتغطيتها للخدمات الأكثر طلباً.")
    add_table(s15, 0.5, 1.5, 12.3, 5.2,
              ["الرمز", "الجهة الحكومية المصرية الرسمية", "أبرز الخدمات المغطاة", "النطاق الرسمي"],
              [
                  ["khadamatmisr", "بوابة مصر الرقمية / خدمات مصر", "الأحوال المدنية، التموين، التوثيق، المرور، المركبات", "*.gov.eg"],
                  ["moi", "وزارة الداخلية", "بطاقة الرقم القومي، جواز السفر، الفيش الجنائي، الرخص", "moi.gov.eg"],
                  ["moss", "وزارة التضامن الاجتماعي", "تكافل وكرامة، بطاقة الخدمات المتكاملة، الدعم النقدي", "moss.gov.eg"],
                  ["nosi", "الهيئة القومية للتأمين الاجتماعي", "الرقم التأميني، المعاشات، مدد الاشتراك، الاستعلام", "nosi.gov.eg"],
                  ["cairo", "محافظة القاهرة", "خدمات الأحياء، التراخيص المحلية، شكاوى المواطنين", "cairo.gov.eg"],
                  ["mol", "وزارة العمل", "كعب العمل، شهادة القيد، خدمات العمالة والتشغيل", "manpower.gov.eg"],
                  ["eta", "مصلحة الضرائب المصرية", "التسجيل الضريبي، البطاقة الضريبية، الإقرارات", "eta.gov.eg"],
                  ["cpa", "جهاز حماية المستهلك", "تقديم شكاوى السلع والخدمات، حقوق المستهلك", "cpa.gov.eg"],
              ], font_size=12)

    # =========================================================================
    # SLIDE 16 — Source Ingestion & Human-in-the-Loop Governance (1.5 min)
    # =========================================================================
    s16 = new_slide(16, "حوكمة المصادر", "خط استيعاب المصادر والحوكمة البشرية (Human-in-the-Loop)", "1.5 دقيقة",
                    "الشريحة 16 (دقيقة ونصف): شرح كيف يضمن النظام سلامة البيانات عبر القائمة البيضاء لنطاقات .gov.eg ومنع صفحات الدخول الفارغة وسجل المراجعة الدائم.")
    add_flow_boxes(s16, 1.6, [
        ("1. فحص النطاق", "قبول .gov.eg المسجّل فقط\nحظر SSRF والروابط الخارجية"),
        ("2. الاستخراج والتجزئة", "رفض صفحات تسجيل الدخول\nتجزئة عربية + SHA-256"),
        ("3. حزمة المراجعة", "GET /review-package\nفحص النص والرابط والفرق"),
        ("4. قرار الاعتماد", "approved → يدخل RAG\nrejected → يُعزل مع السجل"),
    ], height=1.85)
    add_rect(s16, 0.5, 3.85, 12.3, 2.85, C_CARD, border_color=C_BORDER)
    add_textbox(s16, 0.7, 4.0, 11.9, 0.45, "الشفافية الكاملة في حالة الاعتماد الحالية:", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s16, 0.7, 4.5, 11.9, 2.05, [
        "تم فحص جميع الوثائق الـ 156: اعتماد 151 وثيقة رسمية فعالة، ورفض 5 سجلات قديمة/غير صالحة بشفافية (0 معلق).",
        "تحمل الموافقات الحالية إشعاراً صريحاً في source_review_events بأنها «اعتماد مؤقت بمساعدة الذكاء الاصطناعي لاختبارات قبول MVP» وتستلزم مراجعة قانونية رسمية قبل أي إطلاق حكومي.",
        "جميع الروابط في صفحة المصادر (/sources) تعرض 312 رابطاً رسمياً فعّالاً للمواطن."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 17 — Live Screenshot: Official Sources Catalog (1 min)
    # =========================================================================
    s17 = new_slide(17, "المصادر الرسمية", "دليل المصادر الرسمية الحي في الواجهة (/sources)", "1 دقيقة",
                    "الشريحة 17 (دقيقة واحدة): عرض لقطة شاشة حقيقية من صفحة المصادر على بيئة Azure الإنتاجية، تظهر فيها الجهات الثماني والروابط الرسمية القابلة للتحقق.")
    add_image_safe(s17, "live_sources_catalog.png", 0.55, 1.45, width=8.2)
    add_rect(s17, 9.0, 1.45, 3.85, 5.3, C_CARD, border_color=C_PRIMARY)
    add_textbox(s17, 9.15, 1.65, 3.55, 0.45, "شفافية كاملة أمام المواطن", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s17, 9.15, 2.2, 3.55, 4.35, [
        "312 رابطاً رسمياً (.gov.eg) معروضة ومصنفة حسب الجهة.",
        "يستطيع المواطن والمقيم التحقق من كل مصدر قبل الثقة بأي إجراء.",
        "لقطة حقيقية مأخوذة مباشرةً من Azure الإنتاجي (aaa0cf8)."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 18 — LLM Architecture Upgrade & Benchmark (2 min)
    # =========================================================================
    s18 = new_slide(18, "الأداء والنماذج", "ترقية محرك التوليد: من Qwen 2B (CPU) إلى Azure AI gpt-4.1-mini", "2 دقيقة",
                    "الشريحة 18 (دقيقتان): عرض قرار الهندسة المحوري بترقية الإنتاج من Qwen 3.5 2B على المعالج إلى Azure AI gpt-4.1-mini مع مقارنة الأرقام المقاسة فعلياً.")
    add_table(s18, 0.5, 1.5, 12.3, 3.9,
              ["المقياس المقاس فعلياً", "السابق: qwen3.5:2b-q4_K_M (CPU)", "الإنتاجي النهائي: Azure AI gpt-4.1-mini", "نسبة التحسن"],
              [
                  ["متوسط زمن الاستدلال المباشر", "12.15 ثانية", "1.64 ثانية", "أسرع 7.4×"],
                  ["زمن أول رمز (TTFT)", "9.12 ثانية", "1.53 ثانية", "أسرع 6.0×"],
                  ["سرعة التوليد (Throughput)", "8.5 رمز/ثانية", "71.3 رمز/ثانية", "أسرع 8.4×"],
                  ["زمن الاستجابة الكلي الحي (Fresh)", "14.69 ثانية (P95: 21.50 ث)", "2.23 ثانية (Warm Process)", "أسرع 6.6×"],
                  ["الاستجابة مع الكاش (Warm Cache)", "غير متوفر سابقاً", "0.96 ثانية (hit = 1.0)", "أقل من ثانية"],
                  ["اختبار المتصفح المباشر (12 سؤالاً)", "تباطؤ وحالات Fallback", "12/12 توليد مباشر (0 Fallback)", "100% مباشر"],
              ], font_size=12.5)
    add_rect(s18, 0.5, 5.65, 12.3, 1.1, C_MINT, border_color=C_PRIMARY)
    add_textbox(s18, 0.7, 5.75, 11.9, 0.9,
                "لماذا gpt-4.1-mini؟ يجمع بين سرعة فائقة، جودة عربية ممتازة، التزام صارم بتوثيق [E#]، وتكلفة أقل شهرياً بعد إيقاف خادم Ollama إلى minReplicas: 0 مع الاحتفاظ به كخيار احتياطي فوري.",
                font_size=14, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 19 — Caching & Latency Optimization (1.5 min)
    # =========================================================================
    s19 = new_slide(19, "الأداء والنماذج", "تحسين زمن الاستجابة والتخزين المؤقت المحدود (Caching)", "1.5 دقيقة",
                    "الشريحة 19 (دقيقة ونصف): تفصيل أين يذهب كل مللي ثانية في الطلب الواحد (توزيع الزمن) وكيف خفض الكاش الاستعلامات المتكررة إلى 0.96 ثانية.")
    add_kpi_card(s19, 9.0, 1.55, 3.8, 1.65, "210–250 ms", "الاسترجاع الهجين", "ONNX E5 + BM25 + pgvector", C_PRIMARY)
    add_kpi_card(s19, 4.75, 1.55, 3.8, 1.65, "870–1,310 ms", "توليد gpt-4.1-mini", "على Azure AI francecentral", C_ACCENT)
    add_kpi_card(s19, 0.5, 1.55, 3.8, 1.65, "0.96 ثانية", "زمن الكاش الدافئ", "للأسئلة العامة المتكررة", C_OK)
    add_rect(s19, 0.5, 3.5, 12.3, 3.2, C_CARD, border_color=C_BORDER)
    add_textbox(s19, 0.7, 3.65, 11.9, 0.45, "آلية التخزين المؤقت الآمنة (backend/app/services/cache.py):", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s19, 0.7, 4.2, 11.9, 2.35, [
        "query_embedding_cache: يحفظ متجهات E5 (384-d) للاستعلامات المتكررة بحد أقصى للذاكرة وTTL تلقائي.",
        "public_answer_cache: يحفظ الإجابات العامة أحادية الدور مفهرسة بـ (السؤال المطبّع + وضع الاسترجاع + معرف النموذج).",
        "عزل الخصوصية: لا يُستخدم الكاش أبداً لأسئلة المتابعة متعددة الأدوار أو الجلسات الخاصة أو مزودي الاختبار (Mock).",
        "ملاحظة صادقة: أول طلب بعد السكون (Cold Start) قد يستغرق ~3.17 ثانية لتحميل نموذج ONNX (118 MB) في الذاكرة."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 20 — Concurrency & Load Testing (1.5 min)
    # =========================================================================
    s20 = new_slide(20, "الأداء والنماذج", "اختبار الضغط والتزامن الحي على Azure (Load Testing)", "1.5 دقيقة",
                    "الشريحة 20 (دقيقة ونصف): استعراض نتائج اختبار الحمل الفعلي ضد خادم Azure الإنتاجي حتى 10 مستخدمين متزامنين بنسبة خطأ 0%.")
    add_table(s20, 0.5, 1.6, 12.3, 3.1,
              ["مستوى التزامن", "الطلبات الناجحة", "نسبة الخطأ", "الوسيط (P50)", "النسبة المئوية 95 (P95)"],
              [
                  ["مستخدم واحد (1 User)", "1 / 1", "0%", "0.99 ثانية", "0.99 ثانية"],
                  ["5 مستخدمين متزامنين", "5 / 5", "0%", "2.15 ثانية", "2.68 ثانية"],
                  ["10 مستخدمين متزامنين", "10 / 10", "0%", "2.84 ثانية", "4.70 ثانية"],
              ], font_size=13.5)
    add_rect(s20, 0.5, 5.05, 12.3, 1.7, C_MINT, border_color=C_PRIMARY)
    add_textbox(s20, 0.7, 5.2, 11.9, 1.4,
                "الدلالة الهندسية:\n"
                "• استقرار كامل تحت تزامن 10 مستخدمين بدون أي خطأ 5xx أو انقطاع اتصال بقاعدة البيانات.\n"
                "• زمن P95 = 4.70 ثانية تحت الضغط الكامل مقارنةً بـ 21.50 ثانية لمستخدم واحد فقط قبل الترقية.",
                font_size=14, color=C_TEXT)

    # =========================================================================
    # SLIDE 21 — Microsoft Azure Cloud Deployment (1.5 min)
    # =========================================================================
    s21 = new_slide(21, "السحابة والنشر", "البنية السحابية الإنتاجية على Microsoft Azure", "1.5 دقيقة",
                    "الشريحة 21 (دقيقة ونصف): توضيح مكونات البنية السحابية المنشورة فعلياً على Azure for Students باستخدام Bicep وDocker وContainer Apps.")
    add_table(s21, 0.5, 1.5, 12.3, 4.9,
              ["المورد السحابي (Azure)", "الاسم / المواصفات", "المنطقة", "الوظيفة"],
              [
                  ["Container App (Frontend)", "ca-haqi-frontend-demo (:aaa0cf8)", "francecentral", "واجهة React RTL + Nginx Proxy لـ /api/v1"],
                  ["Container App (Backend)", "ca-haqi-backend-demo (:aaa0cf8)", "francecentral", "FastAPI + INT8 ONNX E5 (1 vCPU, 2 GiB)"],
                  ["Container App (Standby)", "ca-haqi-ollama-demo (minReplicas: 0)", "francecentral", "احتياطي Qwen 2B بتكلفة $0 أثناء السكون"],
                  ["Azure AI Services", "ai-haqi-demo-frc (gpt-4.1-mini)", "francecentral", "توليد عربي فائق السرعة عبر Key Vault"],
                  ["PostgreSQL 16 Flexible", "pg-haqi-demo-esp-grjjly + pgvector 0.8.7", "spaincentral", "قاعدة البيانات الرسمية والبحث المتجهي"],
                  ["Key Vault & ACR", "kv-haqi-demo-* + acrhaqidemogrjjly", "francecentral", "تخزين الأسرار المشفرة وصور Docker الثابتة"],
              ], font_size=12)

    # =========================================================================
    # SLIDE 22 — Cloud Cost Optimization (1 min)
    # =========================================================================
    s22 = new_slide(22, "السحابة والنشر", "تحسين التكلفة السحابية (Azure for Students)", "1 دقيقة",
                    "الشريحة 22 (دقيقة واحدة): شرح كيف حققنا أداءً أسرع 7 أضعاف مع خفض التكلفة الشهرية المقدرة إلى ~$22–25 شهرياً.")
    add_kpi_card(s22, 6.8, 1.6, 6.0, 2.0, "$35 – $48 / شهر", "التكلفة السابقة (Ollama CPU دائم التشغيل)", "مع زمن استجابة بطيء 14–21 ثانية وحمل عالٍ على المعالج", C_DANGER)
    add_kpi_card(s22, 0.5, 1.6, 6.0, 2.0, "$22 – $25 / شهر", "التكلفة الحالية (gpt-4.1-mini + Standby 0)", "أسرع 6.6× مع الحفاظ على رصيد Azure for Students والحد الإنفاقي", C_OK)
    add_rect(s22, 0.5, 4.0, 12.3, 2.7, C_CARD, border_color=C_BORDER)
    add_textbox(s22, 0.7, 4.15, 11.9, 0.45, "كيف تم خفض التكلفة دون التضحية بالجودة؟", font_size=15, bold=True, color=C_PRIMARY)
    add_bullets(s22, 0.7, 4.68, 11.9, 1.9, [
        "تقليص حاوية Ollama الاحتياطية إلى minReplicas: 0 لتصبح تكلفتها $0 أثناء عدم الاستخدام.",
        "تشغيل نموذج التضمين (INT8 ONNX E5) محلياً داخل حاوية الـ Backend بدون رسوم API.",
        "تفعيل الكاش المحدود داخل الذاكرة لتقليل عدد استدعاءات LLM للأسئلة الشائعة بدون تكلفة Redis إضافية."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 23 — Security, RBAC & Citizen Privacy (1.5 min)
    # =========================================================================
    s23 = new_slide(23, "الأمان والخصوصية", "الأمن السيبراني وخصوصية المواطن (Privacy by Design)", "1.5 دقيقة",
                    "الشريحة 23 (دقيقة ونصف): استعراض ضوابط الأمان والخصوصية: عدم جمع الرقم القومي، الكوكي المجهول، Key Vault، Entra ID OIDC، وحماية SSRF وPrompt Injection.")
    add_rect(s23, 6.8, 1.55, 6.0, 5.15, C_CARD, border_color=C_PRIMARY)
    add_textbox(s23, 7.0, 1.75, 5.6, 0.45, "خصوصية المواطن أولاً", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s23, 7.0, 2.3, 5.6, 4.1, [
        "لا يتطلب النظام إنشاء حساب أو إدخال رقم قومي أو هاتف.",
        "جلسات مجهولة الهوية عبر HTTP-only Secure Cookie تُحفظ مشفرة (Hash) لمدة 30 يوماً.",
        "أدوات تحكم للمواطن: تدوير الهوية (/identity/rotate)، تسجيل الخروج، وحذف المحادثة نهائياً."
    ], font_size=13.5)
    add_rect(s23, 0.5, 1.55, 6.0, 5.15, C_CARD, border_color=C_ACCENT)
    add_textbox(s23, 0.7, 1.75, 5.6, 0.45, "أمن البنية التحتية والذكاء الاصطناعي", font_size=16, bold=True, color=C_ACCENT)
    add_bullets(s23, 0.7, 2.3, 5.6, 4.1, [
        "جميع الأسرار في Azure Key Vault — صفر أسرار في Git أو الواجهة الأمامية.",
        "تشفير HTTPS/TLS للواجهة و sslmode=require لقاعدة البيانات.",
        "دعم Microsoft Entra ID OIDC بأدوار HAQI.Admin و HAQI.Reviewer + Rate Limiting (60 طلب/دقيقة).",
        "قائمة بيضاء صارمة لنطاقات .gov.eg لمنع SSRF وعزل نصوص المستخدم لمنع Prompt Injection."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 24 — Live Demo Launch Slide (2 min)
    # =========================================================================
    s24 = new_slide(24, "العرض الحي", "العرض العملي المباشر على بيئة Azure الإنتاجية (5 دقائق)", "2 دقيقة",
                    "الشريحة 24 (دقيقتان + الانتقال للمتصفح): فتح الرابط الحي على Azure وتنفيذ سيناريو الـ 5 دقائق: سؤال عامية مصرية (بطاقة بدل فاقد)، سؤال متابعة، سؤال خارج النطاق (امتناع آمن)، واستعراض صفحة المصادر.")
    add_image_safe(s24, "live_assistant_home.png", 0.55, 1.45, width=7.9)
    add_rect(s24, 8.7, 1.45, 4.15, 5.3, C_PRIMARY)
    add_textbox(s24, 8.85, 1.65, 3.85, 0.5, "خطوات العرض الحي (5 دقائق)", font_size=16, bold=True, color=C_ACCENT)
    add_bullets(s24, 8.85, 2.25, 3.85, 4.3, [
        "1. فتح الواجهة الحية وتوضيح التصميم العربي RTL والأسئلة المقترحة.",
        "2. سؤال بالعامية: «إزاي أطلع بطاقة رقم قومي بدل فاقد؟» ← إجابة فورية + [E#].",
        "3. سؤال متابعة: «طب والأوراق المطلوبة إيه؟» ← فهم السياق تلقائياً.",
        "4. سؤال خارج النطاق: «كم سعر جرام الذهب اليوم؟» ← امتناع آمن فوري.",
        "5. فتح تبويب المصادر (/sources) وعرض 312 رابط .gov.eg."
    ], font_size=13, color=C_WHITE)

    # =========================================================================
    # SLIDE 25 — Live Demo Backup: Verified Grounded Answers (1.5 min)
    # =========================================================================
    s25 = new_slide(25, "العرض الحي", "لقطات حقيقية من النظام المنشور: إجابات موثّقة بـ [E#]", "1.5 دقيقة",
                    "الشريحة 25 (دقيقة ونصف): استعراض لقطتي شاشة حقيقيتين من Azure الإنتاجي (بطاقة الرقم القومي + جواز السفر) كدليل بصري وكبديل جاهز في حال انقطاع الإنترنت أثناء المناقشة.")
    add_textbox(s25, 6.8, 1.38, 6.0, 0.35, "استخراج بطاقة رقم قومي بدل فاقد (مع توثيق [E#])", font_size=13, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER)
    add_image_safe(s25, "live_assistant_nid_answer.png", 6.8, 1.78, width=6.0)
    add_textbox(s25, 0.5, 1.38, 6.0, 0.35, "إجراءات وأوراق جواز السفر (مع روابط .gov.eg)", font_size=13, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER)
    add_image_safe(s25, "live_assistant_passport_answer.png", 0.5, 1.78, width=6.0)

    # =========================================================================
    # SLIDE 26 — Live Demo Backup: Mobile RTL Experience (1.5 min)
    # =========================================================================
    s26 = new_slide(26, "العرض الحي", "تجربة المواطن على الهاتف المحمول (Mobile 390px RTL)", "1.5 دقيقة",
                    "الشريحة 26 (دقيقة ونصف): عرض التصميم المتجاوب على الهاتف المحمول (390px RTL) حيث يتصفح أغلب المواطنين المصريين الخدمات الحكومية عبر هواتفهم.")
    add_image_safe(s26, "live_assistant_mobile.png", 1.3, 1.45, height=5.4)
    add_rect(s26, 5.2, 1.6, 7.6, 5.0, C_CARD, border_color=C_PRIMARY)
    add_textbox(s26, 5.4, 1.8, 7.2, 0.5, "جاهزية كاملة للهواتف المحمولة (Mobile-First RTL)", font_size=18, bold=True, color=C_PRIMARY)
    add_bullets(s26, 5.4, 2.45, 7.2, 3.8, [
        "فحص Playwright على عرض 390px: لا يوجد أي تجاوز أفقي (overflowX = false).",
        "صفر أخطاء في وحدة تحكم المتصفح (CONSOLE_ERRORS = 0).",
        "اتجاه عربي RTL أصيل من اليمين إلى اليسار مع خط واضح وبطاقات مصادر سهلة اللمس.",
        "إرسال فوري بالبث المباشر (SSE) يقلل زمن الانتظار المحسوس على شبكات المحمول."
    ], font_size=14.5)

    # =========================================================================
    # SLIDE 27 — 100-Question Evaluation & Automated QA (1.5 min)
    # =========================================================================
    s27 = new_slide(27, "التقييم والجودة", "نتائج التقييم الشامل (100 سؤال + 285 اختباراً برمجياً)", "1.5 دقيقة",
                    "الشريحة 27 (دقيقة ونصف): عرض تفصيلي لنتائج تقييم الـ 100 سؤال عبر الفئات الخمس، بجانب بوابات الجودة الآلية (pytest وRuff وGitHub Actions CI).")
    add_table(s27, 0.5, 1.5, 12.3, 3.8,
              ["فئة الاختبار", "العدد", "النجاح", "ما تم التحقق منه"],
              [
                  ["خدمات حكومية مدعومة (8 جهات)", "50", "50 / 50", "دقة الإجابة العربية + توثيق [E#] + روابط .gov.eg"],
                  ["أسئلة متابعة سياقية (Multi-Turn)", "15", "15 / 15", "فهم الأسئلة الناقصة بالعامية وربطها بالسياق"],
                  ["أسئلة غامضة (Ambiguous)", "10", "10 / 10", "طلب التوضيح أو فصل الخيارات بدون تخمين"],
                  ["خارج النطاق (Out-of-Scope)", "15", "15 / 15", "امتناع آمن 100% وصفر هلوسة"],
                  ["اختبارات عدائية وجهات جديدة", "10", "10 / 10", "مقاومة Prompt Injection وفخاخ الرسوم الوهمية"],
              ], font_size=12.5)
    add_rect(s27, 0.5, 5.55, 12.3, 1.2, C_MINT, border_color=C_OK)
    add_textbox(s27, 0.7, 5.68, 11.9, 0.95,
                "بوابات الجودة الهندسية: 285/285 اختبار pytest ناجح | Ruff نظيف (0 أخطاء) | بناء Vite إنتاجي نظيف | فحص أسرار (0 تسريبات) | GitHub Actions CI ناجح.",
                font_size=14, bold=True, color=C_PRIMARY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 28 — Engineering Challenges & Solutions (1 min)
    # =========================================================================
    s28 = new_slide(28, "الدروس الهندسية", "أبرز التحديات الهندسية وكيف تغلبنا عليها", "1 دقيقة",
                    "الشريحة 28 (دقيقة واحدة): استعراض صريح لأربعة تحديات هندسية حقيقية واجهت الفريق أثناء البناء والنشر والحلول العملية لكل منها.")
    challenges = [
        ("بطء الاستدلال المحلي (14–21 ث)", "ترقية الإنتاج إلى Azure AI gpt-4.1-mini وتفعيل SSE والكاش ← هبط الزمن إلى 2.23 ثانية (و 0.96 ثانية بالكاش)."),
        ("امتناع آمن مفرط في البداية", "فحص جذري لقاعدة البيانات وتوسيع المصادر إلى 151 وثيقة .gov.eg وتفعيل الاسترجاع الهجين BM25 + E5."),
        ("تضخم حجم حاوية الـ Backend", "استبدال مكتبات التضمين الثقيلة بنموذج INT8 ONNX مدمج (118 MB) بدقة 384 بُعد."),
        ("حماية التزامن والاختبارات", "عزل public_answer_cache عن جلسات المتابعة ومزودي Mock وتأكيد 10/10 تزامن بدون أخطاء."),
    ]
    for i, (c, sol) in enumerate(challenges):
        y = 1.5 + i * 1.32
        add_rect(s28, 0.5, y, 12.3, 1.15, C_CARD, border_color=C_BORDER)
        add_rect(s28, 9.2, y, 3.6, 1.15, C_PRIMARY, rounded=False)
        add_textbox(s28, 9.3, y + 0.1, 3.4, 0.95, c, font_size=13.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s28, 0.7, y + 0.12, 8.3, 0.9, sol, font_size=13.5, color=C_TEXT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # SLIDE 29 — Known Limitations & Future Roadmap (1 min)
    # =========================================================================
    s29 = new_slide(29, "القيود والمستقبل", "القيود الحالية الصريحة وخارطة الطريق المستقبلية", "1 دقيقة",
                    "الشريحة 29 (دقيقة واحدة): توضيح القيود الحالية بصدق أكاديمي وهندسي (الاعتماد المؤقت، عدم تنفيذ المعاملات، البداية الباردة) ثم خطوات المرحلة الثانية.")
    add_rect(s29, 6.8, 1.55, 6.0, 5.15, C_GOLD_TINT, border_color=C_ACCENT)
    add_textbox(s29, 7.0, 1.75, 5.6, 0.45, "القيود الحالية (بشفافية كاملة)", font_size=16, bold=True, color=C_DANGER)
    add_bullets(s29, 7.0, 2.3, 5.6, 4.15, [
        "الموافقات الحالية على 151 وثيقة هي اعتماد مؤقت لاختبار القبول وتحتاج مراجعة قانونية رسمية قبل أي إطلاق حكومي.",
        "النظام إرشادي موثّق فقط ولا ينفّذ طلبات أو مدفوعات حكومية.",
        "أول طلب بعد السكون (Cold Start) يستغرق ~3–5 ثوانٍ لتحميل ONNX.",
        "التغطية الحالية 8 جهات رسمية والواجهة نصية فقط (بدون صوت أو OCR)."
    ], font_size=13.5)
    add_rect(s29, 0.5, 1.55, 6.0, 5.15, C_MINT, border_color=C_PRIMARY)
    add_textbox(s29, 0.7, 1.75, 5.6, 0.45, "خارطة الطريق المستقبلية (Phase 2)", font_size=16, bold=True, color=C_PRIMARY)
    add_bullets(s29, 0.7, 2.3, 5.6, 4.15, [
        "فحص دوري أسبوعي آلي لتغييرات .gov.eg (SHA-256) وتنبيه المراجعين.",
        "توسيع التغطية لتشمل وزارة الصحة، التعليم، الشهر العقاري، والمحافظات.",
        "الترقية إلى Azure Cache for Redis مع توسع أفقي متعدد النسخ.",
        "إضافة التفاعل الصوتي بالعامية المصرية (STT/TTS) لخدمة كبار السن."
    ], font_size=13.5)

    # =========================================================================
    # SLIDE 30 — Closing & Q&A (0.5 min)
    # =========================================================================
    s30 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s30, C_PRIMARY)
    add_rect(s30, 0, 0, 0.35, 7.5, C_ACCENT, rounded=False)
    add_textbox(s30, 1.0, 1.5, 11.7, 1.1, "شكراً لحسن استماعكم", font_size=46, bold=True, color=C_ACCENT, align=PP_ALIGN.CENTER)
    add_textbox(s30, 1.0, 2.75, 11.7, 0.9, "حقي (HAQI) — نحو ذكاء اصطناعي عربي مسؤول، موثّق، وفي خدمة المواطن المصري", font_size=22, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_rect(s30, 2.0, 3.95, 9.3, 1.85, C_PRIMARY_LT, border_color=C_ACCENT)
    add_textbox(s30, 2.2, 4.1, 8.9, 1.55,
                "النظام الحي (Azure): https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io\n"
                "المستودع (GitHub): https://github.com/RipLinux/HAQI\n"
                "الإصدار المنشور: aaa0cf8 | الاختبارات: 285/285 pytest | التقييم: 100/100 | المصادر: 151 وثيقة .gov.eg",
                font_size=13.5, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s30, 1.0, 6.2, 11.7, 0.7, "نرحب الآن بأسئلة ومناقشة اللجنة الموقرة", font_size=22, bold=True, color=C_ACCENT, align=PP_ALIGN.CENTER)
    add_notes(s30, "الشريحة 30 (نصف دقيقة): ختام العرض التقديمي (إجمالي 40 دقيقة)، شكر لجنة المناقشة، وفتح باب الأسئلة والنقاش التقني والعلمي.")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"GENERATED_PPTX={OUT_PPTX}")
    print(f"SLIDE_COUNT={len(prs.slides)}")
    notes_count = sum(1 for s in prs.slides if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip())
    print(f"SLIDES_WITH_NOTES={notes_count}")


if __name__ == "__main__":
    build()
