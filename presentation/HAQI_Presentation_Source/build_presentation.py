"""
HAQI — Official 40-Minute Final Engineering Defense Presentation Builder (30 Editable English Slides)
Directly adapts the user's supplied template:
  presentation/HAQI_Presentation_Source/Original_Supplied_Template.pptx
Preserving its exact Slide Master, Navy/Blue/Teal/Off-White palette, LTR card & flow language,
footer layout, real team roster, and embedded MCIT + DEPI logos.
All visible slide content is 100% professional English with zero top-of-slide timing badges.

Generates: presentation/HAQI_Final_Presentation.pptx
"""

from __future__ import annotations

import re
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
C_SOFT_BLUE = RGBColor(0xE8, 0xF0, 0xFE)  # Placeholder Fill

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, rounded=True):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(st, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded and len(shp.adjustments) > 0:
        # Crisp subtle corner radius matching Original_Supplied_Template.pptx regardless of card height
        shp.adjustments[0] = 0.04 if height >= 2.2 else 0.08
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
    size=13.5, bold=False, color=C_TEXT, align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP, font=FONT_BODY
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        p.line_spacing = 1.18
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_logo_pill_footer(slide, dark=False):
    # Exact bottom-right white pill matching Original_Supplied_Template.pptx (10.89, 6.67, 1.56x0.50)
    add_rect(slide, 10.89, 6.67, 1.56, 0.50, C_WHITE, border_color=None if dark else C_BORDER, rounded=True)
    if LOGO_MCIT.exists():
        slide.shapes.add_picture(str(LOGO_MCIT), Inches(11.03), Inches(6.72), width=Inches(0.69), height=Inches(0.39))
    if LOGO_DEPI.exists():
        slide.shapes.add_picture(str(LOGO_DEPI), Inches(11.89), Inches(6.72), width=Inches(0.42), height=Inches(0.39))


def add_template_card(slide, left, top, width, height, title: str, body: str, accent=C_BLUE, title_size=14, body_size=12):
    # White rounded card with top colored accent bar — exact visual language of Original_Supplied_Template.pptx
    add_rect(slide, left, top, width, height, C_WHITE, border_color=C_BORDER, rounded=True)
    add_rect(slide, left + 0.04, top, width - 0.08, 0.07, accent, rounded=False)
    add_text(slide, left + 0.16, top + 0.14, width - 0.32, 0.36, title, size=title_size, bold=True, color=accent, font=FONT_HEAD)
    add_text(slide, left + 0.16, top + 0.52, width - 0.32, height - 0.62, body, size=body_size, color=C_TEXT)


def add_flow_row(slide, top, steps: list[str], height=0.92):
    # Deep Navy rounded flow boxes with Teal arrows (LTR order matching Original_Supplied_Template.pptx)
    n = len(steps)
    margin = 0.89
    gap = 0.34
    total_w = 13.333 - 2 * margin
    box_w = (total_w - gap * (n - 1)) / n
    for i, label in enumerate(steps):
        x = margin + i * (box_w + gap)
        add_rect(slide, x, top, box_w, height, C_NAVY, rounded=True)
        add_text(
            slide, x + 0.08, top + 0.06, box_w - 0.16, height - 0.12, label,
            size=12.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
        )
        if i < n - 1:
            add_text(
                slide, x + box_w, top + height / 2 - 0.18, gap, 0.36, "→",
                size=18, bold=True, color=C_TEAL, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE
            )


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], font_size=11):
    tbl_shp = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shp.table
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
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
            p.alignment = PP_ALIGN.LEFT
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
        add_text(slide, left + 0.2, top + 1.2, (width or 5.0) - 0.4, 0.5, f"Screenshot: {img_name}", align=PP_ALIGN.CENTER)
        return
    kw = {}
    if width:
        kw["width"] = Inches(width)
    if height:
        kw["height"] = Inches(height)
    slide.shapes.add_picture(str(p), Inches(left), Inches(top), **kw)


def clear_all_slides(prs: Presentation):
    # Preserve the exact Slide Master, Theme, and Layouts from Original_Supplied_Template.pptx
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

    def add_content_slide(num: int, title: str, notes: str):
        s = prs.slides.add_slide(blank_layout)
        set_bg(s, C_BG)
        # Full-width balanced Navy heading matching Original_Supplied_Template.pptx (0.89", 0.58", 11.55")
        # NO timing label or badge anywhere at the top!
        add_text(
            s, 0.89, 0.55, 11.55, 0.65, title,
            size=26, bold=True, color=C_NAVY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, font=FONT_HEAD
        )
        # Clean English footer matching Original_Supplied_Template.pptx (0.89", 6.78")
        add_text(
            s, 0.89, 6.78, 8.0, 0.30,
            f"HAQI · Graduation Project Defense   |   Slide {num} of {TOTAL}",
            size=11, color=C_MUTED, align=PP_ALIGN.LEFT
        )
        add_logo_pill_footer(s, dark=False)
        s.notes_slide.notes_text_frame.text = notes
        return s

    # =========================================================================
    # SLIDE 1 — Cover Slide (Exact Supplied Template Navy Identity)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_bg(s1, C_NAVY)
    add_rect(s1, 0.89, 0.67, 2.83, 1.00, C_WHITE, rounded=True)
    if LOGO_MCIT.exists():
        s1.shapes.add_picture(str(LOGO_MCIT), Inches(1.11), Inches(0.78), width=Inches(1.39), height=Inches(0.78))
    if LOGO_DEPI.exists():
        s1.shapes.add_picture(str(LOGO_DEPI), Inches(2.67), Inches(0.78), width=Inches(0.83), height=Inches(0.78))
    add_text(s1, 0.89, 2.22, 11.55, 0.34, "GRADUATION PROJECT DEFENSE", size=13, bold=True, color=C_TEAL)
    add_text(s1, 0.89, 2.68, 11.55, 1.35, "HAQI: AI-Powered Egyptian\nGovernment Services Assistant", size=40, bold=True, color=C_WHITE, font=FONT_HEAD)
    add_text(s1, 0.89, 4.18, 11.55, 0.45, "A Verified-Evidence-Only Retrieval-Augmented Generation System Deployed on Microsoft Azure", size=16.5, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_text(s1, 0.89, 4.78, 11.55, 0.45, "Know your rights, understand the procedures, and take your next step with confidence.", size=18, bold=True, color=C_TEAL)
    add_text(s1, 0.89, 5.48, 11.55, 0.34, "Hassan Ali  ·  Mohamed Hussein  ·  Ahmed Rabie  ·  Anas  ·  Heba  ·  Maha", size=13.5, color=RGBColor(0x94, 0xA3, 0xB8))
    add_text(s1, 0.89, 6.40, 11.55, 0.40, "Independent Academic & Engineering Project — Grounded exclusively in official Egyptian .gov.eg portals; not an official government website.", size=11, color=RGBColor(0x94, 0xA3, 0xB8))
    s1.notes_slide.notes_text_frame.text = "Slide 1 [Target: 1 min | 00:00-01:00]: Welcome the defense committee and introduce HAQI, an Arabic-first, Verified-Evidence-Only RAG assistant for Egyptian public services deployed live on Microsoft Azure. Emphasize clearly that HAQI is an independent academic and engineering project referencing official .gov.eg portals, not an official government entity."

    # =========================================================================
    # SLIDE 2 — Team & Contributions
    # =========================================================================
    s2 = add_content_slide(
        2, "Team & Responsibilities",
        "Slide 2 [Target: 1 min | 01:00-02:00]: Introduce the six-member engineering team and highlight how HAQI integrates AI architecture, official data curation, Arabic NLP, hybrid retrieval, RTL frontend UX, and FastAPI/PostgreSQL backend engineering."
    )
    team = [
        ("Hassan Ali", "AI Architecture & RAG Lead\nRAG orchestration, prompt design, GPT-4.1-mini integration, evidence validation, and safe abstention.", C_BLUE),
        ("Mohamed Hussein", "Data Collection & Knowledge Base\nOfficial .gov.eg source curation, ingestion verification, and rejected-source replacement.", C_BLUE),
        ("Ahmed Rabie", "Arabic NLP\nArabic orthographic normalization, Egyptian colloquial query expansion, and intent understanding.", C_BLUE),
        ("Anas", "Retrieval & Infrastructure\nHybrid BM25 + INT8 ONNX E5 + pgvector retrieval, RRF ranking, and Azure cloud deployment.", C_TEAL),
        ("Heba", "Frontend & User Experience\nReact + TypeScript Arabic RTL interface, /sources catalog, /review console, and mobile UX.", C_TEAL),
        ("Maha", "Backend & Database\nFastAPI services (29 endpoints), PostgreSQL + Alembic schema, caching, and system integration.", C_TEAL),
    ]
    for i, (name, role, col) in enumerate(team):
        row, col_i = divmod(i, 3)
        x = 0.89 + col_i * 3.91
        y = 1.50 + row * 1.82
        add_template_card(s2, x, y, 3.74, 1.58, name, role, accent=col, title_size=14.5, body_size=11.5)
    add_text(s2, 0.89, 5.30, 11.55, 0.45, "HAQI is a full-stack collaborative system: Data Governance, Arabic NLP, Hybrid Retrieval, Backend, Frontend, and Cloud Security operate as one integrated platform.", size=13, bold=True, color=C_MUTED)

    # =========================================================================
    # SLIDE 3 — Agenda
    # =========================================================================
    s3 = add_content_slide(
        3, "Presentation Agenda",
        "Slide 3 [Target: 1 min | 02:00-03:00]: Walk through the eight sections of this 40-minute defense, culminating in a 5-minute live demonstration on Microsoft Azure."
    )
    agenda = [
        ("01  Overview & Problem", "Real-world Egyptian public-service challenges, objectives, and target users.", C_BLUE),
        ("02  Official Knowledge Base", "151 verified .gov.eg documents across 8 authorities and rejected-source cleanup.", C_BLUE),
        ("03  Arabic NLP & Retrieval", "Egyptian colloquial normalization, INT8 ONNX E5 embeddings, BM25, and RRF.", C_BLUE),
        ("04  RAG & Hallucination Guard", "GPT-4.1-mini integration, EvidenceValidator, [E#] citations, and Safe Abstention.", C_BLUE),
        ("05  System Architecture & DB", "React RTL frontend, FastAPI backend, and PostgreSQL 16 + pgvector schema.", C_TEAL),
        ("06  Security, Entra ID & Cloud", "Microsoft Entra ID (/review), Key Vault, Azure Container Apps, and GitHub CI/CD.", C_TEAL),
        ("07  Performance & Live Demo", "Measured benchmarks, 100-question evaluation, and 5-minute live Azure demo.", C_TEAL),
        ("08  Limitations & Future Work", "Transparent project boundaries, Phase 2 roadmap, and committee Q&A.", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(agenda):
        row, col_i = divmod(i, 4)
        x = 0.89 + col_i * 2.93
        y = 1.55 + row * 1.90
        add_template_card(s3, x, y, 2.76, 1.65, t, d, accent=col, title_size=13, body_size=11.5)

    # =========================================================================
    # SLIDE 4 — Project Overview: What Is HAQI?
    # =========================================================================
    s4 = add_content_slide(
        4, "Project Overview: What Is HAQI?",
        "Slide 4 [Target: 1 min | 03:00-04:00]: Define HAQI concisely: a conversational assistant that translates citizen questions into grounded, cited answers strictly from official Egyptian .gov.eg portals."
    )
    add_flow_row(s4, 1.55, ["Egyptian Citizen\n(Colloquial or MSA)", "HAQI Assistant\n(Verified-Only RAG)", "Official .gov.eg\nEvidence Chunks", "Cited Response [E#]\nor Safe Abstention"], height=1.08)
    add_template_card(
        s4, 0.89, 3.05, 11.55, 2.95,
        "Core Purpose & Operational Boundary",
        "• Conversational Arabic assistant explaining required documents, eligibility conditions, steps, and official portals for Egyptian government services.\n"
        "• Grounded exclusively in 151 verified official .gov.eg documents across 8 Egyptian authorities, with inline [E#] citations linking directly to source pages.\n"
        "• Supports citizen preparation and understanding; does not issue legal rulings, process payments, or replace official government authorities.",
        accent=C_BLUE, title_size=15, body_size=13.5
    )

    # =========================================================================
    # SLIDE 5 — Problem Definition
    # =========================================================================
    s5 = add_content_slide(
        5, "Problem Definition: The Real-World Challenge",
        "Slide 5 [Target: 1.5 min | 04:00-05:30]: Explain the six concrete obstacles Egyptian citizens face when navigating public services and why ungrounded AI amplifies misinformation."
    )
    probs = [
        ("Portal Fragmentation", "A single citizen procedure spans multiple ministry websites, PDFs, and administrative circulars.", C_BLUE),
        ("Formal Bureaucratic Language", "Official statutory wording is difficult for everyday citizens to interpret accurately.", C_BLUE),
        ("Time-Consuming Search", "Citizens spend hours navigating portals or making repeated visits due to missing documents.", C_BLUE),
        ("Authority Ambiguity", "Users often do not know which ministry or agency handles a specific civil or labor request.", C_TEAL),
        ("Outdated Unofficial Blogs", "Social media posts and third-party articles frequently list wrong fees or obsolete rules.", C_TEAL),
        ("AI Hallucination Risk", "General-purpose LLMs produce fluent answers that invent government fees, fines, or eligibility.", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(probs):
        row, col_i = divmod(i, 3)
        x = 0.89 + col_i * 3.91
        y = 1.50 + row * 1.85
        add_template_card(s5, x, y, 3.74, 1.62, t, d, accent=col, title_size=14, body_size=12)
    add_text(s5, 0.89, 5.45, 11.55, 0.55, "Research & Engineering Question: How can citizens access understandable, reliable Egyptian government-service guidance via natural language while strictly preventing unsupported AI claims?", size=13.5, bold=True, color=C_NAVY)

    # =========================================================================
    # SLIDE 6 — Why Existing Approaches Are Not Enough
    # =========================================================================
    s6 = add_content_slide(
        6, "Why Existing Approaches Are Not Enough",
        "Slide 6 [Target: 1 min | 05:30-06:30]: Contrast traditional web search, static FAQs, and general AI chatbots against HAQI's Verified-Evidence-Only RAG architecture."
    )
    add_table(
        s6, 0.89, 1.55, 11.55, 3.85,
        ["Approach", "Finds Information", "Conversational UX", "Official .gov.eg Grounding", "Unsupported Queries"],
        [
            ["Traditional Web Search", "Yes (many unranked links)", "Limited", "Depends on user vetting", "Returns mixed/unofficial hits"],
            ["Static Government FAQ", "Predefined entries only", "No", "Static, often outdated", "No guidance"],
            ["General AI Chatbot", "Not guaranteed", "Yes", "Unverified training memory", "Confidently hallucinates facts"],
            ["HAQI (Verified-Only RAG)", "Hybrid BM25 + E5 retrieval", "Yes (Colloquial + MSA)", "151 verified .gov.eg docs + [E#]", "Transparent Safe Abstention"],
        ],
        font_size=11.5
    )
    add_text(s6, 0.89, 5.65, 11.55, 0.48, "HAQI Engineering Principle: Honest Safe Abstention is always preferable to a confident, hallucinated government procedure.", size=14, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 7 — Objectives, Target Users & Expected Value
    # =========================================================================
    s7 = add_content_slide(
        7, "Objectives, Target Users & Delivered Value",
        "Slide 7 [Target: 1.5 min | 06:30-08:00]: Summarize the core project objectives, the three target user personas, and the verified operational value achieved in production."
    )
    add_template_card(
        s7, 0.89, 1.55, 3.74, 4.55, "Project Objectives",
        "• Deliver natural-language Arabic guidance understanding both Egyptian colloquial phrasing and formal Arabic.\n\n"
        "• Retrieve relevant official passages using hybrid lexical + semantic search.\n\n"
        "• Enforce per-sentence [E#] citations and Safe Abstention to minimize hallucination.\n\n"
        "• Deploy a secure, cost-efficient cloud production system on Azure.", C_BLUE, 14.5, 12
    )
    add_template_card(
        s7, 4.80, 1.55, 3.74, 4.55, "Target Users",
        "• Egyptian Citizens: Fast, anonymous guidance on National IDs, passports, Takaful & Karama, social insurance, taxes, and consumer complaints.\n\n"
        "• Source Reviewers & Admins: Govern official documents via /review protected by Microsoft Entra ID.\n\n"
        "• Evaluators & Engineers: Reproducible benchmarks and transparent audit trails.", C_TEAL, 14.5, 12
    )
    add_template_card(
        s7, 8.70, 1.55, 3.74, 4.55, "Delivered Value (Measured)",
        "• 151 verified official .gov.eg documents live across 8 Egyptian authorities.\n\n"
        "• 2.23 s fresh warm response mean (0.96 s warm cache) with SSE streaming.\n\n"
        "• 100/100 evaluation score, 10/10 concurrent users (0% error), and 286 passing automated tests.", C_BLUE, 14.5, 12
    )

    # =========================================================================
    # SLIDE 8 — Official Knowledge Base (8 Authorities, 151 Verified Docs)
    # =========================================================================
    s8 = add_content_slide(
        8, "Official Knowledge Base: 8 Authorities & 151 Sources",
        "Slide 8 [Target: 1.5 min | 08:00-09:30]: Present the verified production knowledge base covering 8 official Egyptian government authorities and 151 active .gov.eg documents."
    )
    add_table(
        s8, 0.89, 1.45, 11.55, 4.80,
        ["Code", "Official Egyptian Government Authority", "Covered Public Services", "Official Domain"],
        [
            ["khadamatmisr", "Digital Egypt / Khadamat Misr Portal", "Civil status, National ID, birth certs, supply, notary, traffic", "khadamatmisr.gov.eg"],
            ["moi", "Ministry of Interior", "Passports, criminal records, driving licenses, civil status", "moi.gov.eg"],
            ["moss", "Ministry of Social Solidarity", "Takaful & Karama cash support, integrated services card", "moss.gov.eg"],
            ["nosi", "National Organization for Social Insurance", "Insurance number, pensions, payment channels (8 verified guides)", "nosi.gov.eg"],
            ["cairo", "Cairo Governorate", "District services, local permits, citizen complaints", "cairo.gov.eg"],
            ["mol", "Ministry of Labour", "Employment & work certificate Q&A guide (49 official chunks)", "labour.gov.eg"],
            ["eta", "Egyptian Tax Authority", "Tax registration, tax cards, electronic filing guidance", "eta.gov.eg"],
            ["cpa", "Consumer Protection Agency", "Filing commercial complaints and consumer rights procedures", "cpa.gov.eg"],
        ],
        font_size=11
    )

    # =========================================================================
    # SLIDE 9 — Source Discovery, Verification & Rejected Source Cleanup
    # =========================================================================
    s9 = add_content_slide(
        9, "Rejected Source Cleanup & Verified Replacements",
        "Slide 9 [Target: 1.5 min | 09:30-11:00]: Detail how the 5 rejected/superseded legacy records were completely removed from public /sources, public APIs, and retrieval while preserving audit history and verifying official replacements."
    )
    add_table(
        s9, 0.89, 1.45, 11.55, 3.65,
        ["Rejected Record (Hidden Publicly)", "Rejection Reason", "Verified Official Replacement(s) in Active Catalog"],
        [
            ["CSO-NID-2025-V3", "Legacy cso.moi.gov.eg login wall", "6 khadamatmisr.gov.eg docs (KM-NID-RENEW, FIRST, DAMAGED, UPDATE, APPROVE, FINES)"],
            ["CSO-CERT-2025-V2", "Legacy portal extraction failure", "5 khadamatmisr.gov.eg docs (KM-BIRTH-FIRST, REISSUE, FAMILY, MARRIAGE, DEATH)"],
            ["MOSS-PENSION-2025-V2", "Duplicate of canonical MOSS doc", "PILOT-MOSS-1 (moss.gov.eg — 5 verified chunks)"],
            ["MOL-EMPLOYMENT-CERTIFICATE-2026", "Legacy manpower.gov.eg unreachable", "MOL-QA-GUIDE-PDF (labour.gov.eg — 49 official chunks)"],
            ["NOSI-INSURANCE-PERIODS", "Personal records behind citizen login", "8 verified public NOSI procedural guides (NOSI-* & KM-NOSI-*); login never bypassed"],
        ],
        font_size=10.5
    )
    add_template_card(
        s9, 0.89, 5.25, 11.55, 1.25,
        "Public Catalog Hygiene & Non-Destructive Audit Trail",
        "• All 5 rejected records are excluded from /sources, GET /api/v1/documents, GET /api/v1/services, public counts (151 active), and RAG retrieval.\n"
        "• Historical provenance and rejection reasons remain intact in PostgreSQL and are accessible only to authorized reviewers via GET /api/v1/admin/documents.",
        accent=C_TEAL, title_size=13.5, body_size=11.5
    )

    # =========================================================================
    # SLIDE 10 — Ingestion, Preprocessing & Chunking Pipeline
    # =========================================================================
    s10 = add_content_slide(
        10, "Official Source Ingestion & Preprocessing Pipeline",
        "Slide 10 [Target: 1 min | 11:00-12:00]: Walk through the 8-stage ingestion pipeline from .gov.eg allowlist validation and SHA-256 versioning through chunking, 384-dim E5 embedding, and human review."
    )
    add_flow_row(s10, 1.55, ["1. .gov.eg Allowlist\n& SSRF Guard", "2. HTML / PDF Fetch\n& Login-Wall Check", "3. Arabic Cleaning\n& SHA-256 Hash", "4. Semantic Chunking\n(service_chunks)"], height=0.95)
    add_flow_row(s10, 2.85, ["5. INT8 ONNX E5\n(384-dim Vectors)", "6. Review Package\n(/review-package)", "7. Human Review\n(/review + Entra ID)", "8. Live Activation\n(RAG & /sources)"], height=0.95)
    add_template_card(
        s10, 0.89, 4.20, 11.55, 2.15,
        "Implemented Ingestion Guarantees",
        "• Every document stores immutable content versions (SHA-256) in document_content_versions for automated change detection and HTTP 409 conflict safety.\n"
        "• Active production index holds 151 verified official documents, 240 active chunks, and 234 active 384-dim E5 embeddings across 8 authorities.\n"
        "• Transparency note: Current approvals carry a provisional MVP acceptance marker requiring formal domain-expert legal sign-off before official public launch.",
        accent=C_BLUE, title_size=14, body_size=12
    )

    # =========================================================================
    # SLIDE 11 — Arabic NLP & Egyptian Dialect Understanding
    # =========================================================================
    s11 = add_content_slide(
        11, "Arabic NLP & Egyptian Colloquial Query Understanding",
        "Slide 11 [Target: 1.5 min | 12:00-13:30]: Explain how HAQI bridges the lexical gap between everyday Egyptian Arabic phrasing and formal government terminology."
    )
    add_template_card(
        s11, 0.89, 1.45, 11.55, 1.48,
        "Arabic Preprocessing Pipeline (backend/app/modules/rag/)",
        "1) Orthographic Normalization: Unifies Alef variants, Teh Marbuta, and Yeh/Alef Maksura while stripping diacritics and tatweel.\n"
        "2) Egyptian Colloquial Query Expansion & Authority Intent Routing: Maps everyday citizen expressions to canonical official service terminology before retrieval.",
        accent=C_BLUE, title_size=14, body_size=12
    )
    add_table(
        s11, 0.89, 3.15, 11.55, 3.30,
        ["Citizen Query Pattern (Egyptian Colloquial Arabic)", "Normalized Official Service Concept", "Routed Authority"],
        [
            ["Lost National ID replacement request", "National ID Card Replacement — Civil Status Sector", "khadamatmisr / moi"],
            ["Fast passport renewal inquiry", "Egyptian Passport Renewal — Passports Administration", "moi / khadamatmisr"],
            ["Computerized birth certificate online", "Automated Birth Certificate Issuance — Digital Egypt", "khadamatmisr / moi"],
            ["Takaful & Karama cash support eligibility", "Conditional Cash Transfer Program (Takaful & Karama)", "moss"],
            ["Insurance number & pension inquiry", "Social Insurance Number Lookup & Pension Services", "nosi"],
            ["Reporting a fraudulent merchant", "Consumer Protection Complaint Filing Procedure", "cpa"],
        ],
        font_size=11
    )

    # =========================================================================
    # SLIDE 12 — Embeddings & Vector Search (INT8 ONNX E5 + pgvector)
    # =========================================================================
    s12 = add_content_slide(
        12, "Embeddings & Vector Search (INT8 ONNX E5 + pgvector)",
        "Slide 12 [Target: 1.5 min | 13:30-15:00]: Explain why HAQI bakes a 118 MB INT8 ONNX quantized multilingual-e5-small model directly inside the backend container and pairs it with PostgreSQL pgvector 0.8.7."
    )
    add_template_card(
        s12, 0.89, 1.50, 5.64, 4.75, "Baked INT8 ONNX Semantic Encoder",
        "• Model: intfloat/multilingual-e5-small quantized to INT8 ONNX.\n\n"
        "• Output: 384-dimensional dense vectors (ONNX_E5_VERIFIED_DIM=384) using standard E5 query: and passage: prefixes.\n\n"
        "• Footprint: 118 MB baked into the backend container (no PyTorch runtime overhead).\n\n"
        "• Benefits: Zero external embedding API cost, deterministic latency, and stronger privacy (citizen queries never leave the container for embedding).", C_BLUE, 14.5, 12.5
    )
    add_template_card(
        s12, 6.80, 1.50, 5.64, 4.75, "PostgreSQL 16 + pgvector 0.8.7 Search",
        "• Storage: document_embeddings table storing 234 active 384-dim verified vectors.\n\n"
        "• Atomic Governance Filtering: Cosine similarity search executes inside PostgreSQL alongside verified-only and active-authority SQL constraints.\n\n"
        "• Query Embedding Cache: Bounded in-process TTL cache (query_embedding_cache) accelerates repeated semantic lookups.", C_TEAL, 14.5, 12.5
    )

    # =========================================================================
    # SLIDE 13 — BM25 & Hybrid Retrieval (RRF)
    # =========================================================================
    s13 = add_content_slide(
        13, "BM25 & Hybrid Retrieval with Reciprocal Rank Fusion (RRF)",
        "Slide 13 [Target: 1.5 min | 15:00-16:30]: Detail how RETRIEVAL_MODE=hybrid combines BM25 lexical precision with E5 semantic recall via RRF and strict authority routing in 210-250 ms."
    )
    add_flow_row(s13, 1.55, ["Normalized\nCitizen Query", "BM25 Lexical\nScoring", "INT8 ONNX E5\n+ pgvector Cosine", "Reciprocal Rank\nFusion (RRF)", "Authority Router &\nVerified Filter"], height=1.05)
    add_template_card(
        s13, 0.89, 3.05, 3.74, 3.25, "BM25 Lexical Precision",
        "• Excels at exact form codes, statutory titles, and specific official terminology.\n\n"
        "• Down-weights frequent stop words and normalizes passage length.", C_BLUE, 14, 12
    )
    add_template_card(
        s13, 4.80, 3.05, 3.74, 3.25, "E5 Semantic Recall",
        "• Captures intent when citizens use Egyptian colloquial synonyms absent from formal text.\n\n"
        "• Bridges dialect-to-MSA phrasing gaps reliably.", C_TEAL, 14, 12
    )
    add_template_card(
        s13, 8.70, 3.05, 3.74, 3.25, "RRF & Authority Routing",
        "• Merges lexical and semantic ranks without fragile score calibration.\n\n"
        "• chunk_matches_intent_authority prevents cross-ministry bleed (210–250 ms total).", C_BLUE, 14, 12
    )

    # =========================================================================
    # SLIDE 14 — Conversational Continuity & Ambiguity Handling
    # =========================================================================
    s14 = add_content_slide(
        14, "Conversational Continuity & Ambiguity Handling",
        "Slide 14 [Target: 1.5 min | 16:30-18:00]: Show how HAQI resolves elliptical multi-turn follow-up questions using anonymous session history and clarifies ambiguous queries instead of guessing."
    )
    add_template_card(
        s14, 0.89, 1.50, 11.55, 2.55,
        "Multi-Turn Citizen Conversation Flow (Anonymous Session Isolated)",
        "• Turn 1 (Citizen): \"How do I apply for Takaful & Karama?\" → Retrieves verified Ministry of Social Solidarity (moss) evidence and answers with [E1][E2].\n"
        "• Turn 2 (Citizen): \"And what documents are required?\" → Resolves elliptical follow-up against session context, bypassing public single-turn cache.\n"
        "• Ambiguous Query: \"I want to renew my license\" → Prompts clarification or separates verified driving-license vs vehicle-license procedures.",
        accent=C_BLUE, title_size=14, body_size=12.5
    )
    add_template_card(
        s14, 0.89, 4.35, 5.64, 1.90, "15 / 15 Multi-Turn Follow-Up Pass",
        "Verified across colloquial elliptical follow-ups with strict per-session isolation in chat_sessions and chat_messages.", C_TEAL, 14.5, 12.5
    )
    add_template_card(
        s14, 6.80, 4.35, 5.64, 1.90, "10 / 10 Ambiguous Query Pass",
        "Avoids guessing unstated citizen intent by issuing concise clarification prompts or structured verified options.", C_BLUE, 14.5, 12.5
    )

    # =========================================================================
    # SLIDE 15 — Complete RAG & Evidence Validation Pipeline
    # =========================================================================
    s15 = add_content_slide(
        15, "RAG Architecture & End-to-End Evidence Validation Pipeline",
        "Slide 15 [Target: 1.5 min | 18:00-19:30]: Present the 8-stage production RAG pipeline from citizen query to SSE streaming and post-generation EvidenceValidator verification."
    )
    add_flow_row(s15, 1.55, ["1. Citizen Query\n(Sync or SSE)", "2. Arabic NLP &\nContext Resolve", "3. Hybrid Search\nBM25 + E5 + RRF", "4. Verified-Only &\nAuthority Filter"], height=0.95)
    add_flow_row(s15, 2.85, ["5. Evidence-Only\nPrompt [E1..Ek]", "6. Azure AI\ngpt-4.1-mini", "7. EvidenceValidator\nPer-Sentence [E#]", "8. Cited Answer\nor Safe Abstention"], height=0.95)
    add_template_card(
        s15, 0.89, 4.20, 11.55, 2.15,
        "Production Architectural Differentiators",
        "• Strict Pre-Generation Gate: _is_verified_active_source ensures unapproved or rejected documents never enter the LLM context window.\n"
        "• Strict Post-Generation Gate: EvidenceValidator inspects every factual sentence against retrieved evidence blocks before delivering the final answer.\n"
        "• Real-Time Streaming: POST /api/v1/chat/stream emits SSE token events followed by structured .gov.eg citation cards in the final done frame.",
        accent=C_TEAL, title_size=14, body_size=12.5
    )

    # =========================================================================
    # SLIDE 16 — LLM Selection & GPT-4.1-mini Integration
    # =========================================================================
    s16 = add_content_slide(
        16, "LLM Selection & Azure AI GPT-4.1-mini Integration",
        "Slide 16 [Target: 1.5 min | 19:30-21:00]: Present the head-to-head benchmark that drove the production upgrade from CPU-bound qwen3.5:2b-q4_K_M to Azure AI gpt-4.1-mini while retaining a zero-idle local fallback."
    )
    add_table(
        s16, 0.89, 1.45, 11.55, 3.65,
        ["Measured Benchmark Metric", "Previous: qwen3.5:2b-q4_K_M (CPU)", "Production: Azure AI gpt-4.1-mini", "Improvement"],
        [
            ["Direct Inference Mean Latency", "12.15 s", "1.64 s", "7.4x faster"],
            ["Time to First Token (TTFT)", "9.12 s", "1.53 s", "6.0x faster"],
            ["Generation Throughput", "8.5 tok/s", "71.3 tok/s", "8.4x faster"],
            ["Live Azure E2E Latency (Fresh)", "14.69 s (P95: 21.50 s)", "2.23 s (Warm Process)", "6.6x faster"],
            ["Live Browser Direct LLM (12 Qs)", "Slow / occasional fallback", "12 / 12 Direct LLM (0 fallbacks)", "100% direct"],
        ],
        font_size=11.5
    )
    add_template_card(
        s16, 0.89, 5.30, 11.55, 1.15,
        "Zero Vendor Lock-In Architecture",
        "Production runs LLM_MODE=api on Azure AI (ai-haqi-demo-frc, francecentral) with keys in Key Vault; standby Ollama (qwen3.5:2b-q4_K_M) stays deployed at minReplicas: 0 ($0 idle).",
        accent=C_BLUE, title_size=13.5, body_size=11.5
    )

    # =========================================================================
    # SLIDE 17 — Citation Generation & Hallucination Prevention
    # =========================================================================
    s17 = add_content_slide(
        17, "Citation Generation & Hallucination Prevention",
        "Slide 17 [Target: 1.5 min | 21:00-22:30]: Detail the four-layer anti-hallucination defense: strict prompt constraints, numeric/fee grounding, inline [E#] validation, and Safe Abstention."
    )
    add_template_card(
        s17, 0.89, 1.50, 5.64, 2.25, "Evidence-Only Prompt Contract",
        "Instructs gpt-4.1-mini to rely solely on retrieved [E1..Ek] official passages, prohibiting external memory for fees, durations, or eligibility.", C_BLUE, 14, 12
    )
    add_template_card(
        s17, 6.80, 1.50, 5.64, 2.25, "Numeric & Fee Grounding Guard",
        "Blocks fabricated EGP amounts, invented deadlines, or claiming a service is 'free / 0' unless explicitly stated in the cited .gov.eg chunk.", C_BLUE, 14, 12
    )
    add_template_card(
        s17, 0.89, 4.00, 5.64, 2.25, "Inline [E#] Citation Mapping",
        "Every factual sentence maps to verified evidence IDs rendered as clickable official .gov.eg source cards beneath the citizen answer.", C_TEAL, 14, 12
    )
    add_template_card(
        s17, 6.80, 4.00, 5.64, 2.25, "Safe Abstention Policy",
        "When official evidence is absent or out of scope (private bank loans, gold prices, foreign visas), HAQI abstains transparently (15/15 pass).", C_TEAL, 14, 12
    )

    # =========================================================================
    # SLIDE 18 — Full System Architecture
    # =========================================================================
    s18 = add_content_slide(
        18, "Full System Architecture (Frontend, Backend & AI Engine)",
        "Slide 18 [Target: 1.5 min | 22:30-24:00]: Present the complete deployed architecture showing how the React RTL SPA, FastAPI modular monolith, hybrid retriever, and Azure services interact."
    )
    add_flow_row(s18, 1.50, ["React + Vite RTL\n(Desktop & 390px)", "FastAPI Backend\n(29 Routes + SSE)", "Hybrid Retriever\nBM25 + ONNX E5", "Azure AI\ngpt-4.1-mini"], height=0.95)
    add_template_card(
        s18, 0.89, 2.85, 5.64, 3.45, "Frontend & Backend Application Tier",
        "• Frontend: React 18 + TypeScript + Vite served via Nginx (ca-haqi-frontend-demo). Routes: /, /assistant, /services, /sources (151 verified only), /review.\n\n"
        "• Backend: Python + FastAPI (ca-haqi-backend-demo) with 29 REST & SSE endpoints, 60 req/min rate limiting, and anonymous HTTP-only cookies.\n\n"
        "• Admin UI: /review automatically sends Entra ID Bearer JWT in production and X-Admin-Key in local dev.", C_BLUE, 14, 11.5
    )
    add_template_card(
        s18, 6.80, 2.85, 5.64, 3.45, "Data, Caching & Governance Tier",
        "• Database: Azure PostgreSQL 16 + pgvector 0.8.7 (13 tables, 41 indexes, Alembic head 9e2f4a7c8b10).\n\n"
        "• In-Process Caching: Bounded TTL caches for query_embedding_cache and single-turn public_answer_cache.\n\n"
        "• Secrets & Identity: Azure Key Vault (kv-haqi-demo-grjjly) + Microsoft Entra ID (HAQI-Demo-Backend).", C_TEAL, 14, 11.5
    )

    # =========================================================================
    # SLIDE 19 — Technology Stack (Delivered Production Release)
    # =========================================================================
    s19 = add_content_slide(
        19, "Implementation & Delivered Technology Stack",
        "Slide 19 [Target: 1.5 min | 24:00-25:30]: Confirm that every layer previously marked as target design is now fully implemented, integrated, and deployed live on Azure (release 3ec68e0)."
    )
    add_table(
        s19, 0.89, 1.45, 11.55, 4.70,
        ["Layer", "Delivered Production Implementation (Release 3ec68e0)", "Status"],
        [
            ["Frontend", "React 18 + TypeScript + Vite RTL + Nginx (/assistant, /sources, /services, /review)", "Live on Azure"],
            ["Backend API", "Python 3.11 + FastAPI (29 routes incl. /chat/stream & /admin/documents) + Pydantic", "Live on Azure"],
            ["Hybrid Retrieval", "Arabic BM25 + baked 118 MB INT8 ONNX E5 (384-d) + pgvector 0.8.7 + RRF", "Live on Azure"],
            ["LLM & Validation", "Azure AI gpt-4.1-mini + EvidenceValidator + Safe Abstention + Ollama Standby", "Live on Azure"],
            ["Database", "Azure Database for PostgreSQL 16 Flexible Server + SQLAlchemy + Alembic", "Live on Azure"],
            ["Security & DevOps", "Microsoft Entra ID (OIDC), Azure Key Vault, Docker/ACR, GitHub Actions CI/CD", "Live on Azure"],
        ],
        font_size=11.5
    )

    # =========================================================================
    # SLIDE 20 — Database Design (PostgreSQL 16 + pgvector)
    # =========================================================================
    s20 = add_content_slide(
        20, "Database Design (PostgreSQL 16 + pgvector 0.8.7)",
        "Slide 20 [Target: 1.5 min | 25:30-27:00]: Explain the 13-table relational + vector schema and why unifying pgvector with relational source governance guarantees zero rejected-source leakage."
    )
    add_table(
        s20, 0.89, 1.45, 11.55, 3.85,
        ["Domain Group", "PostgreSQL Tables (13 Tables · 41 Indexes · Alembic 9e2f4a7c8b10)", "Engineering Role"],
        [
            ["Source Governance", "government_authorities, official_documents, document_content_versions, source_review_events", ".gov.eg allowlist, SHA-256 versioning, non-destructive review audit log"],
            ["Retrieval & Vectors", "service_chunks (240 active), document_embeddings (234 active 384-d)", "BM25 Arabic text chunks and pgvector Cosine similarity search"],
            ["Sessions & Privacy", "anonymous_identities, users, chat_sessions, chat_messages", "Hashed anonymous cookie sessions (30-day TTL); zero national ID PII"],
            ["Quality & Feedback", "contradiction_flags, user_feedback, evaluation_runs", "Conflict tracking, citizen ratings, and persisted evaluation runs"],
        ],
        font_size=11
    )
    add_text(s20, 0.89, 5.55, 11.55, 0.65, "Design Advantage: Combining pgvector with relational governance enforces verified-only filtering atomically at query time while keeping rejected audit records strictly behind GET /api/v1/admin/documents.", size=13, bold=True, color=C_NAVY)

    # =========================================================================
    # SLIDE 21 — Security, Privacy & Microsoft Entra ID Administration
    # =========================================================================
    s21 = add_content_slide(
        21, "Security, Citizen Privacy & Microsoft Entra ID Administration",
        "Slide 21 [Target: 1.5 min | 27:00-28:30]: Explain production OIDC administration on /review via Microsoft Entra ID (no shared admin key in production), Key Vault secrets, and citizen privacy by design."
    )
    add_template_card(
        s21, 0.89, 1.50, 5.64, 4.75, "Production Admin Auth (Microsoft Entra ID)",
        "• Verified Admin/Review URL: /review (and /review/{doc_code}).\n\n"
        "• Production Auth Mode: ADMIN_AUTH_MODE=oidc via Entra App Registration HAQI-Demo-Backend.\n\n"
        "• No shared administrator key is required in production. Server-side RBAC enforces:\n"
        "  - HAQI.Admin (full admin, ingestion, LLM checks)\n"
        "  - HAQI.Reviewer (source review & audit catalog)\n\n"
        "• Runtime secrets (database-url, azure-ai-api-key) are secured in Azure Key Vault (kv-haqi-demo-grjjly).", C_BLUE, 14, 11.5
    )
    add_template_card(
        s21, 6.80, 1.50, 5.64, 4.75, "Citizen Privacy & Application Hardening",
        "• Privacy by Design: No mandatory accounts, national IDs, or phone numbers collected.\n\n"
        "• Anonymous Sessions: HTTP-only, Secure, SameSite=Lax cookies with rotate, logout, and session-delete endpoints.\n\n"
        "• Transport & Abuse Controls: TLS 1.2+ ingress, PostgreSQL sslmode=require, and 60 req/min rate limiting.\n\n"
        "• Ingestion & AI Defense: Strict .gov.eg SSRF allowlist, prompt-injection isolation, and zero secrets in Git.", C_TEAL, 14, 11.5
    )

    # =========================================================================
    # SLIDE 22 — Azure Cloud Infrastructure & Cost Optimization
    # =========================================================================
    s22 = add_content_slide(
        22, "Azure Cloud Infrastructure & Cost Optimization",
        "Slide 22 [Target: 1.5 min | 28:30-30:00]: Present the deployed Azure topology in rg-haqi-demo-frc and show how the gpt-4.1-mini migration reduced monthly cost while accelerating responses 6.6x."
    )
    add_table(
        s22, 0.89, 1.45, 11.55, 3.65,
        ["Azure Resource (rg-haqi-demo-frc)", "Production Specification", "Region", "Purpose"],
        [
            ["ca-haqi-frontend-demo", "React RTL + Nginx (0.5 vCPU, 1 GiB, :3ec68e0)", "francecentral", "Citizen UI, /sources, and /review"],
            ["ca-haqi-backend-demo", "FastAPI + INT8 ONNX E5 (1 vCPU, 2 GiB, :3ec68e0)", "francecentral", "Hybrid RAG, SSE, and Entra ID RBAC"],
            ["ca-haqi-ollama-demo", "qwen3.5:2b-q4_K_M (minReplicas: 0)", "francecentral", "Standby local LLM ($0 idle cost)"],
            ["ai-haqi-demo-frc", "Azure AI gpt-4.1-mini (2025-04-14)", "francecentral", "Low-latency Arabic generation (~1.64 s)"],
            ["pg-haqi-demo-esp-grjjly", "PostgreSQL 16 Flexible Server + pgvector 0.8.7", "spaincentral", "Verified knowledge base & embeddings"],
            ["kv-haqi-demo-grjjly & ACR", "Azure Key Vault + acrhaqidemogrjjly", "francecentral", "Encrypted secrets & immutable images"],
        ],
        font_size=10.5
    )
    add_template_card(
        s22, 0.89, 5.25, 11.55, 1.15,
        "Azure for Students Cost Optimization",
        "Estimated monthly cloud cost dropped from ~$35–$48/month (always-on CPU Ollama) to ~$22–$25/month by scaling Ollama standby to 0 replicas and baking ONNX E5 locally.",
        accent=C_TEAL, title_size=13.5, body_size=11.5
    )

    # =========================================================================
    # SLIDE 23 — CI/CD & GitHub Integration
    # =========================================================================
    s23 = add_content_slide(
        23, "CI/CD Pipeline & GitHub OIDC Integration",
        "Slide 23 [Target: 1.5 min | 30:00-31:30]: Walk through the automated GitHub Actions CI workflow, immutable SHA-tagged container builds, and passwordless GitHub OIDC Azure deployment."
    )
    add_flow_row(s23, 1.60, ["Feature Branch\n(main Protected)", "Automated CI\npytest · ruff · build", "Secret Hygiene\nScan (0 Hits)", "Immutable ACR\nImages (:SHA)", "Azure Rollout &\nPlaywright QA"], height=1.05)
    add_template_card(
        s23, 0.89, 3.05, 5.64, 3.20, "Automated Quality Gates (ci.yml)",
        "• Runs full backend pytest suite (286 tests including Docker pgvector integration), ruff lint, and TypeScript/Vite production build on every push.\n\n"
        "• Latest runtime release 3ec68e0 passed GitHub Actions CI run 47658407163 with zero errors.", C_BLUE, 14, 12
    )
    add_template_card(
        s23, 6.80, 3.05, 5.64, 3.20, "Passwordless Azure Deployment (azure-deploy.yml)",
        "• Uses GitHub OIDC federated identity with Azure (zero long-lived client secrets).\n\n"
        "• Immutable SHA-tagged images enable deterministic rollouts and instant Container Apps revision rollback.", C_TEAL, 14, 12
    )

    # =========================================================================
    # SLIDE 24 — Performance Optimization & Concurrency Benchmarks
    # =========================================================================
    s24 = add_content_slide(
        24, "Performance Optimization & Live Concurrency Benchmarks",
        "Slide 24 [Target: 1.5 min | 31:30-33:00]: Present the measured latency breakdown, caching impact, and live Azure concurrency load test results up to 10 concurrent users."
    )
    add_template_card(s24, 0.89, 1.45, 3.74, 1.55, "210–250 ms", "Hybrid Retrieval Latency\nBM25 + ONNX E5 + pgvector", C_BLUE, 20, 12)
    add_template_card(s24, 4.80, 1.45, 3.74, 1.55, "2.23 s", "Fresh Warm E2E Mean\n(llm_time: 870–1,310 ms)", C_BLUE, 20, 12)
    add_template_card(s24, 8.70, 1.45, 3.74, 1.55, "0.96 s", "Warm Public Cache Mean\n(public_answer_cache hit=1.0)", C_TEAL, 20, 12)
    add_table(
        s24, 0.89, 3.25, 11.55, 2.35,
        ["Live Azure Load Test Level", "Successful Requests", "Error Rate", "Median (P50)", "95th Percentile (P95)"],
        [
            ["1 User (Baseline)", "1 / 1", "0%", "0.99 s", "0.99 s"],
            ["5 Concurrent Users", "5 / 5", "0%", "2.15 s", "2.68 s"],
            ["10 Concurrent Users", "10 / 10", "0%", "2.84 s", "4.70 s"],
        ],
        font_size=12
    )
    add_text(s24, 0.89, 5.80, 11.55, 0.50, "Honest Measurement Note: The first cold request after scale-to-idle averages ~3.17 s while loading the 118 MB ONNX E5 model; warm requests stabilize at 2.23 s fresh and 0.96 s cached.", size=11.5, color=C_MUTED)

    # =========================================================================
    # SLIDE 25 — Testing & 100-Question Evaluation Results
    # =========================================================================
    s25 = add_content_slide(
        25, "Testing & 100-Question AI Quality Evaluation",
        "Slide 25 [Target: 1.5 min | 33:00-34:30]: Present the verified 100-question evaluation across five categories alongside automated pytest, Playwright, and security verification."
    )
    add_table(
        s25, 0.89, 1.45, 11.55, 3.70,
        ["Evaluation Category", "Questions", "Verified Pass Rate", "Behavior Validated"],
        [
            ["Supported Official Services (8 Authorities)", "50", "50 / 50 (100%)", "Grounded Arabic answers + inline [E#] + .gov.eg links"],
            ["Multi-Turn Contextual Follow-Ups", "15", "15 / 15 (100%)", "Elliptical colloquial follow-ups resolved via session history"],
            ["Ambiguous Citizen Queries", "10", "10 / 10 (100%)", "Targeted clarification or structured option separation"],
            ["Unrelated / Out-of-Scope Queries", "15", "15 / 15 (100%)", "Strict Safe Abstention with zero hallucinated facts"],
            ["Adversarial & New-Authority Checks", "10", "10 / 10 (100%)", "Prompt-injection resistance, fee-trap guard, mol/eta/cpa"],
        ],
        font_size=11
    )
    add_template_card(
        s25, 0.89, 5.35, 11.55, 1.05,
        "Automated & Live Browser Verification Summary",
        "286 pytest tests passing (incl. rejected-source exclusion & Entra ID RBAC) · Ruff clean · Vite build clean · Live Playwright: 6/6 suggestions, 12/12 direct LLM (0 fallbacks), 151/151 clean /sources, 0 console errors.",
        accent=C_TEAL, title_size=13, body_size=11.5
    )

    # =========================================================================
    # SLIDE 26 — Live Application Demonstration
    # =========================================================================
    s26 = add_content_slide(
        26, "Live Application Demonstration on Microsoft Azure",
        "Slide 26 [Target: 3 min | 34:30-37:30]: Switch to the live browser on Azure and run the 5-step demonstration (colloquial National ID query, multi-turn follow-up, out-of-scope Safe Abstention, clean /sources catalog with 151 verified docs, and /review Entra ID protection)."
    )
    add_img(s26, "live_assistant_home.png", 0.89, 1.45, width=7.25)
    add_template_card(
        s26, 8.38, 1.45, 4.06, 4.90, "Live Demo Sequence",
        "1) Citizen RTL Interface: Show suggested questions and zero-login privacy.\n"
        "2) Colloquial Arabic Query: Ask for lost National ID replacement → ~2 s SSE stream + [E#] citations.\n"
        "3) Multi-Turn Follow-Up: Ask 'What documents are required?' → context preserved automatically.\n"
        "4) Out-of-Scope Query: Ask for today's gold price → immediate Safe Abstention.\n"
        "5) Governance & Security: Open /sources (151 verified, 0 rejected) and protected /review (Entra ID).",
        accent=C_BLUE, title_size=14, body_size=11
    )

    # =========================================================================
    # SLIDE 27 — Live Production Screenshots (Desktop, Clean Sources & Mobile)
    # =========================================================================
    s27 = add_content_slide(
        27, "Verified Production Screenshots (Desktop, /sources & Mobile RTL)",
        "Slide 27 [Target: 1.5 min | 37:30-39:00]: Showcase real screenshots captured via Playwright directly from the live Azure deployment (3ec68e0), serving both as visual evidence and an offline backup."
    )
    add_text(s27, 0.89, 1.32, 4.10, 0.32, "Grounded Answer with [E#] Citations", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_assistant_nid_answer.png", 0.89, 1.68, width=4.10)
    add_text(s27, 5.20, 1.32, 4.25, 0.32, "Clean /sources Catalog (151 Verified, 0 Rejected)", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_sources_catalog.png", 5.20, 1.68, width=4.25)
    add_text(s27, 9.68, 1.32, 2.75, 0.32, "Mobile 390px RTL View", size=12, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_img(s27, "live_assistant_mobile.png", 9.90, 1.68, height=4.65)
    add_text(s27, 0.89, 5.25, 8.60, 0.90, "All screenshots were captured directly from the live Azure production frontend using Playwright (0 console errors, 0 horizontal overflow on 390px mobile RTL, and 0 rejected sources visible publicly).", size=12, bold=True, color=C_MUTED)

    # =========================================================================
    # SLIDE 28 — Current Limitations
    # =========================================================================
    s28 = add_content_slide(
        28, "Current Limitations & Transparent Boundaries",
        "Slide 28 [Target: 0.5 min | 39:00-39:30]: Present the four honest engineering boundaries of the current v1.0.0-rc1 release."
    )
    lims = [
        ("Provisional Legal Sign-Off", "The 151 verified .gov.eg documents carry a provisional MVP acceptance approval marker and require formal domain-expert legal review before official public launch.", C_BLUE),
        ("Informational Guidance Only", "HAQI cannot submit government forms, process payments, or access private citizen accounts (such as personal NOSI contribution histories); it links to official portals.", C_BLUE),
        ("8-Authority & Text-Only Scope", "Services outside the 8 indexed authorities trigger Safe Abstention. Voice input (STT/TTS) and document photo OCR are not yet included.", C_TEAL),
        ("Cold Start & In-Process Cache", "The first request after idle scale-down takes ~3–5 s to load ONNX E5. Caching currently runs in-process rather than in a distributed Redis cluster.", C_TEAL),
    ]
    for i, (t, d, col) in enumerate(lims):
        row, col_i = divmod(i, 2)
        x = 0.89 + col_i * 5.90
        y = 1.55 + row * 2.35
        add_template_card(s28, x, y, 5.65, 2.05, t, d, accent=col, title_size=14.5, body_size=12.5)

    # =========================================================================
    # SLIDE 29 — Future Improvements & Phase 2 Roadmap
    # =========================================================================
    s29 = add_content_slide(
        29, "Future Improvements & Phase 2 Roadmap",
        "Slide 29 [Target: 0.25 min | 39:30-39:45]: Outline the prioritized Phase 2 engineering roadmap covering automated freshness monitoring, expanded ministries, Redis scaling, and voice accessibility."
    )
    add_flow_row(s29, 1.55, ["Current Release\n(v1.0.0-rc1 on Azure)", "Automated Freshness\n& Legal Governance", "Expanded Ministries,\nVoice & Redis Scale"], height=0.95)
    add_template_card(
        s29, 0.89, 2.90, 5.64, 3.35, "Knowledge Base & Governance Expansion",
        "• Scheduled weekly .gov.eg change detection using SHA-256 diffing with automated reviewer alerts.\n\n"
        "• Expand official authority coverage to Ministry of Health, Ministry of Education, Real Estate Publicity, and additional governorates.\n\n"
        "• Multi-tier formal legal review workflow via /review and Microsoft Entra ID.", C_BLUE, 14, 12
    )
    add_template_card(
        s29, 6.80, 2.90, 5.64, 3.35, "Platform Scalability & Accessibility",
        "• Add Egyptian Arabic speech-to-text (STT) and text-to-speech (TTS) for elderly and low-literacy citizens.\n\n"
        "• Migrate bounded in-process caching to Azure Cache for Redis for multi-replica horizontal scaling.\n\n"
        "• Add optional English guidance mode for residents and visitors grounded in the same verified .gov.eg sources.", C_TEAL, 14, 12
    )

    # =========================================================================
    # SLIDE 30 — Conclusion & Questions (Exact Supplied Template Navy Identity)
    # =========================================================================
    s30 = prs.slides.add_slide(blank_layout)
    set_bg(s30, C_NAVY)
    add_text(s30, 0.89, 1.60, 11.55, 1.15, "HAQI: Making Egyptian Government Information\nEasier to Access and Trust", size=34, bold=True, color=C_WHITE, font=FONT_HEAD)
    add_text(s30, 0.89, 2.95, 11.55, 0.78, "HAQI combines hybrid retrieval over 151 verified .gov.eg sources with fast Azure AI GPT-4.1-mini generation, strict per-sentence [E#] evidence validation, and transparent Safe Abstention.", size=15, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_text(s30, 0.89, 4.02, 11.55, 0.55, "Thank You  ·  Questions & Discussion", size=24, bold=True, color=C_WHITE, font=FONT_HEAD)
    add_text(s30, 0.89, 4.72, 11.55, 0.48, "Know your rights, understand the procedures, and take your next step with confidence.", size=18, bold=True, color=C_TEAL)
    add_text(
        s30, 0.89, 5.48, 11.55, 0.68,
        "Live Application: https://ca-haqi-frontend-demo.yellowbay-659b3784.francecentral.azurecontainerapps.io\n"
        "Protected Review Console (Entra ID): /review   |   Repository: https://github.com/RipLinux/HAQI",
        size=11.5, color=RGBColor(0x94, 0xA3, 0xB8)
    )
    add_text(s30, 0.89, 6.78, 7.2, 0.30, "HAQI · Graduation Project Defense", size=11, color=RGBColor(0x94, 0xA3, 0xB8))
    add_logo_pill_footer(s30, dark=True)
    s30.notes_slide.notes_text_frame.text = "Slide 30 [Target: 0.25 min | 39:45-40:00]: Conclude the 40-minute defense, thank the committee, and invite technical and academic questions."

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))

    # Automated verification: 0 Arabic characters on visible slides, 0 top timing badges
    arabic_re = re.compile(r"[\u0600-\u06FF]")
    arabic_hits = []
    for s_idx, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh.has_text_frame and arabic_re.search(sh.text_frame.text):
                arabic_hits.append((s_idx, sh.text_frame.text[:60]))
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        if arabic_re.search(cell.text):
                            arabic_hits.append((s_idx, cell.text[:60]))

    print(f"ENGLISH_PPTX={OUT_PPTX}")
    print(f"SLIDE_COUNT={len(prs.slides)}")
    print(f"SLIDES_WITH_NOTES={sum(1 for s in prs.slides if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip())}")
    print(f"ARABIC_HITS_ON_VISIBLE_SLIDES={len(arabic_hits)}")
    if arabic_hits:
        raise RuntimeError(f"Found unexpected Arabic text on slides: {arabic_hits}")


if __name__ == "__main__":
    build()
