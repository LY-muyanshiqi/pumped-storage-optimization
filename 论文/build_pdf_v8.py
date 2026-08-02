# -*- coding: utf-8 -*-
"""将 修改意见_v8补充.md 转换为 PDF"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle, PageBreak)
from reportlab.platypus.flowables import HRFlowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont('SimSun', r'c:\Windows\Fonts\simsun.ttc'))
pdfmetrics.registerFont(TTFont('SimHei', r'c:\Windows\Fonts\simhei.ttf'))

W, H = A4
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MD_FILE = os.path.join(SCRIPT_DIR, '修改意见_v8补充.md')
PDF_FILE = os.path.join(SCRIPT_DIR, '修改意见_v8补充.pdf')


def main():
    doc = SimpleDocTemplate(
        PDF_FILE, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title='研究报告修改意见 (v8补充)', author='审阅人',
    )

    s = {
        'title': ParagraphStyle('t', fontName='SimHei', fontSize=20,
                                leading=28, alignment=TA_CENTER,
                                textColor=HexColor('#1e1e1e'), spaceAfter=6),
        'subtitle': ParagraphStyle('st', fontName='SimSun', fontSize=10,
                                   leading=14, alignment=TA_CENTER,
                                   textColor=HexColor('#646464'), spaceAfter=30),
        'h1': ParagraphStyle('h1', fontName='SimHei', fontSize=14, leading=20,
                             textColor=HexColor('#1e1e1e'), spaceBefore=20, spaceAfter=6),
        'h2': ParagraphStyle('h2', fontName='SimHei', fontSize=12, leading=18,
                             textColor=HexColor('#323232'), spaceBefore=14, spaceAfter=4),
        'body': ParagraphStyle('body', fontName='SimSun', fontSize=10,
                               leading=16, textColor=HexColor('#323232'), spaceAfter=4),
        'body_bold': ParagraphStyle('bb', fontName='SimHei', fontSize=10,
                                    leading=16, textColor=HexColor('#323232'), spaceAfter=4),
        'quote': ParagraphStyle('q', fontName='SimSun', fontSize=9, leading=14,
                                textColor=HexColor('#505050'), leftIndent=12, spaceAfter=4),
        'bullet': ParagraphStyle('bul', fontName='SimSun', fontSize=10,
                                 leading=16, textColor=HexColor('#323232'),
                                 leftIndent=12, spaceAfter=2),
        'th': ParagraphStyle('th', fontName='SimHei', fontSize=8, leading=11, textColor=HexColor('#1e1e1e')),
        'td': ParagraphStyle('td', fontName='SimSun', fontSize=8, leading=11, textColor=HexColor('#323232')),
    }

    story = []
    with open(MD_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    in_table = False
    table_rows = []

    def flush_table():
        nonlocal table_rows
        if not table_rows:
            return
        ncols = max(len(r) for r in table_rows)
        for r in table_rows:
            while len(r) < ncols:
                r.append(Paragraph('', s['td']))
        cw = (W - 4*cm) / ncols
        tbl = Table(table_rows, colWidths=[cw] * ncols)
        tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), HexColor('#323232')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#dddddd')),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 6))
        table_rows.clear()

    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith('```'):
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                i += 1
            i += 1
            continue

        if line.startswith('|'):
            if not in_table:
                in_table = True
            if not ('---' in line and all(c in '-|: ' for c in line)):
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if cells:
                    is_header = (i + 1 < len(lines) and lines[i + 1].startswith('|') and '---' in lines[i + 1])
                    row = [Paragraph(c.replace('**', '').replace('*', ''), s['th'] if is_header else s['td']) for c in cells]
                    table_rows.append(row)
            i += 1
            continue
        elif in_table:
            in_table = False
            flush_table()

        if line.startswith('# ') and not line.startswith('## '):
            if len(story) > 0:
                story.append(PageBreak())
            story.append(Spacer(1, 2*cm))
            story.append(Paragraph(line[2:].strip(), s['title']))
            story.append(HRFlowable(width="60%", thickness=0.5, color=HexColor('#cccccc')))
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph('审阅日期：2026年7月30日 · 基于 v8 版', s['subtitle']))
            i += 1
            continue

        if line.startswith('## '):
            story.append(Paragraph(line[3:].strip(), s['h1']))
            story.append(HRFlowable(width="100%", thickness=0.3, color=HexColor('#e0e0e0')))
            i += 1
            continue

        if line.startswith('### '):
            story.append(Paragraph(line[4:].strip(), s['h2']))
            i += 1
            continue

        if line.startswith('**') and line.endswith('**'):
            story.append(Paragraph(line[2:-2].strip(), s['body_bold']))
            i += 1
            continue

        if line.strip() == '---':
            story.append(HRFlowable(width="100%", thickness=0.3, color=HexColor('#d0d0d0')))
            story.append(Spacer(1, 4))
            i += 1
            continue

        if line.startswith('> '):
            clean = line[2:].strip().replace('**', '').replace('*', '')
            story.append(Paragraph(clean, s['quote']))
            i += 1
            continue

        if line.strip():
            text = line.strip().replace('**', '').replace('*', '')
            if text.startswith('- ') or text.startswith('✅ '):
                story.append(Paragraph(text, s['bullet']))
            else:
                story.append(Paragraph(text, s['body']))

        i += 1

    flush_table()

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont('SimSun', 8)
        canvas.setFillColor(HexColor('#808080'))
        canvas.drawCentredString(W/2, 1.5*cm, "--- %d ---" % doc.page)
        if doc.page > 1:
            canvas.drawCentredString(W/2, H - 1.2*cm, '研究报告修改意见 (v8补充)')
        canvas.restoreState()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print("Done: " + PDF_FILE)


if __name__ == '__main__':
    main()
