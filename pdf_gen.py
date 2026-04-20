"""
pdf_gen.py  -  DMF Skill Development Center  -  v3
Enhanced receipt types with modern UI design:
  generate_payment_receipt()   - for fee payments
  generate_admission_receipt() - for enrollment with installment breakdown
Features: Professional layout, gradients, QR codes, better typography, visual elements
"""
import os
from datetime import datetime
import qrcode
from io import BytesIO

try:
    from reportlab.lib.pagesizes import A5, letter
    from reportlab.lib import colors
    from reportlab.lib.units import mm, inch
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
        Table, TableStyle, HRFlowable, Image as RLImage)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.pdfgen import canvas
    from reportlab.graphics.shapes import Rect as GRect, String, Line, Drawing
    from reportlab.graphics import renderPDF
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False

import theme as T

EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")

def _ensure_dir(): os.makedirs(EXPORT_DIR, exist_ok=True)

# ── Enhanced Style factories ─────────────────────────────────────────────────
def _st(name, **kw): return ParagraphStyle(name, **kw)

def _title(): return _st("TI", fontSize=18, fontName="Helvetica-Bold",
    alignment=TA_CENTER, textColor=colors.HexColor(T.PRIMARY), spaceAfter=4, leading=24)
def _subtitle(): return _st("SU", fontSize=9, fontName="Helvetica",
    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_MID), spaceAfter=2, leading=12)
def _contact(): return _st("CT", fontSize=9, fontName="Helvetica",
    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_DARK), spaceAfter=6, leading=12)
def _receipt_title(): return _st("RT", fontSize=20, fontName="Helvetica-Bold",
    alignment=TA_CENTER, textColor=colors.HexColor(T.PRIMARY), spaceAfter=0, leading=24)
def _receipt_subtitle(): return _st("RS", fontSize=16, fontName="Helvetica-Bold",
    alignment=TA_CENTER, textColor=colors.HexColor(T.PRIMARY), spaceAfter=4, leading=20)
def _meta_label(): return _st("ML", fontSize=9, fontName="Helvetica-Bold",
    alignment=TA_LEFT, textColor=colors.HexColor(T.TEXT_MID), spaceAfter=0, leading=12)
def _meta_value(): return _st("MV", fontSize=10, fontName="Helvetica",
    alignment=TA_LEFT, textColor=colors.HexColor(T.TEXT_DARK), spaceAfter=4, leading=13)
def _section_title(): return _st("ST", fontSize=12, fontName="Helvetica-Bold",
    alignment=TA_LEFT, textColor=colors.HexColor(T.PRIMARY), spaceBefore=12, spaceAfter=4, leading=14)
def _label():     return _st("LB", fontSize=10, fontName="Helvetica-Bold",
    textColor=colors.HexColor(T.TEXT_MID), leftPadding=8, rightPadding=6)
def _value():     return _st("VL", fontSize=10, fontName="Helvetica",
    textColor=colors.HexColor(T.TEXT_DARK), leftPadding=8, rightPadding=6)
def _hivalue():   return _st("HV", fontSize=12, fontName="Helvetica-Bold",
    textColor=colors.HexColor(T.SUCCESS), leftPadding=8, rightPadding=6)
def _redvalue():  return _st("RV", fontSize=11, fontName="Helvetica-Bold",
    textColor=colors.HexColor(T.DANGER), leftPadding=8, rightPadding=6)
def _footer():    return _st("FT", fontSize=8, fontName="Helvetica-Oblique",
    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_LIGHT), leading=11)
def _signame():   return _st("SN", fontSize=9, fontName="Helvetica-Bold",
    alignment=TA_CENTER, textColor=colors.HexColor(T.PRIMARY))
def _sigrole():   return _st("SR", fontSize=8, fontName="Helvetica",
    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_MID))
def _instlbl():   return _st("IL", fontSize=9, fontName="Helvetica-Bold",
    textColor=colors.HexColor(T.ACCENT), leftPadding=6)
def _instval():   return _st("IV", fontSize=9, fontName="Helvetica",
    textColor=colors.HexColor(T.TEXT_DARK), alignment=TA_RIGHT, rightPadding=6)
def _instpaid():  return _st("IP", fontSize=9, fontName="Helvetica-Bold",
    textColor=colors.HexColor(T.SUCCESS), alignment=TA_RIGHT, rightPadding=6)
def _instpend():  return _st("IPd",fontSize=9, fontName="Helvetica",
    textColor=colors.HexColor(T.TEXT_LIGHT), alignment=TA_RIGHT, rightPadding=6)

# ── QR Code Generator ────────────────────────────────────────────────────────
def _generate_qr(data, size=60):
    """Generate QR code image for receipt verification"""
    qr = qrcode.QRCode(version=1, box_size=4, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="darkblue", back_color="white")

    # Convert PIL to ReportLab image
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return RLImage(buffer, width=size, height=size)

# ── Enhanced Header with Cleaner Layout ───────────────────────────────────
def _header(story, title, receipt_no=""):
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(T.INSTITUTE_NAME, _title()))
    story.append(Paragraph(T.INSTITUTE_ADDRESS, _subtitle()))
    story.append(Paragraph(f"■ {T.INSTITUTE_PHONE}  |  ✉ {T.INSTITUTE_EMAIL}", _contact()))
    story.append(Spacer(1, 4*mm))

    title_parts = title.upper().split(None, 1)
    if len(title_parts) == 2:
        story.append(Paragraph(title_parts[0], _receipt_title()))
        story.append(Paragraph(title_parts[1], _receipt_subtitle()))
    else:
        story.append(Paragraph(title.upper(), _receipt_title()))

    if receipt_no:
        story.append(Paragraph(f"Receipt № {receipt_no}", _meta_label()))
    story.append(Paragraph(datetime.now().strftime('%d %b %Y'), _st("MD", fontSize=9, fontName="Helvetica", alignment=TA_RIGHT, textColor=colors.HexColor(T.TEXT_MID), spaceAfter=8, leading=12)))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(T.CARD_BORDER), spaceAfter=10))

# ── Modern Details Table ─────────────────────────────────────────────────────
def _detail_table(fields):
    """fields = [(label, value, highlight_style)]  style: 'normal'|'good'|'bad'"""
    data = []
    for lbl, val, style in fields:
        vs = {"good":_hivalue(),"bad":_redvalue()}.get(style, _value())
        data.append([Paragraph(str(lbl), _label()), Paragraph(str(val) if val else "—", vs)])
    t = Table(data, colWidths=[55*mm, 75*mm], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BOX",           (0,0),(-1,-1), 0.8, colors.HexColor("#c5d3e0")),
        ("INNERGRID",     (0,0),(-1,-1), 0.4, colors.HexColor("#dbe4ed")),
        ("BACKGROUND",    (0,0),(0,-1), colors.HexColor("#f1f6fb")),
        ("ROWBACKGROUNDS",(0,0),(-1,-1), [colors.white, colors.HexColor("#fbfdff")]),
        ("VALIGN",        (0,0),(-1,-1), "TOP"),
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
        ("TOPPADDING",    (0,0),(-1,-1), 6),
        ("BOTTOMPADDING", (0,0),(-1,-1), 6),
    ]))
    return t

# ── Installment breakdown table ─────────────────────────────────────────────
def _installment_table(story, installments, total_final):
    """installments = [{"label","amount","paid_amount","status"}, ...]"""
    if not installments:
        return
    story.append(Spacer(1, 3*mm))
    story.append(HRFlowable(width="100%", thickness=0.8,
                             color=colors.HexColor("#c5d3e0"), spaceAfter=2))
    story.append(Paragraph("INSTALLMENT PLAN", _section_title()))

    rows = [[
        Paragraph("#",      _st("IH", fontSize=8, fontName="Helvetica-Bold", textColor=colors.HexColor("#0f4c81"), alignment=TA_CENTER)),
        Paragraph("Label",  _st("IH2",fontSize=8, fontName="Helvetica-Bold", textColor=colors.HexColor("#0f4c81"))),
        Paragraph("Amount", _st("IH3",fontSize=8, fontName="Helvetica-Bold", textColor=colors.HexColor("#0f4c81"), alignment=TA_RIGHT, rightPadding=5)),
        Paragraph("Status", _st("IH4",fontSize=8, fontName="Helvetica-Bold", textColor=colors.HexColor("#0f4c81"), alignment=TA_CENTER)),
    ]]
    style_cmds = [
        ("BACKGROUND", (0,0),(-1,0), colors.HexColor("#dce8f5")),
        ("BOX",       (0,0),(-1,-1), 0.6, colors.HexColor("#c5d3e0")),
        ("GRID",      (0,0),(-1,-1), 0.4, colors.HexColor("#d0dbe8")),
        ("VALIGN",    (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
    ]

    for i, inst in enumerate(installments, 1):
        status  = inst.get("status","pending")
        paid_a  = float(inst.get("paid_amount", 0))
        inst_a  = float(inst.get("amount", 0))
        if status == "paid":
            st_par = Paragraph("✔ Paid",   _st("S1",fontSize=7,fontName="Helvetica-Bold",textColor=colors.HexColor("#2e7d32"),alignment=TA_CENTER))
            amt_st = _instpaid()
            style_cmds.append(("BACKGROUND",(0,i),(-1,i), colors.HexColor("#f1f8e9")))
        elif status == "partial":
            st_par = Paragraph("⬤ Partial", _st("S2",fontSize=7,fontName="Helvetica",textColor=colors.HexColor("#f57c00"),alignment=TA_CENTER))
            amt_st = _instval()
            style_cmds.append(("BACKGROUND",(0,i),(-1,i), colors.HexColor("#fff8e1")))
        else:
            st_par = Paragraph("○ Pending", _st("S3",fontSize=7,fontName="Helvetica",textColor=colors.HexColor("#9e9e9e"),alignment=TA_CENTER))
            amt_st = _instpend()

        amt_str = f"৳ {inst_a:,.0f}"
        if status == "partial":
            amt_str = f"৳ {paid_a:,.0f} / {inst_a:,.0f}"
        rows.append([
            Paragraph(str(i), _st("IN2",fontSize=8,fontName="Helvetica",alignment=TA_CENTER)),
            Paragraph(inst.get("label",""), _st("IL2",fontSize=8,fontName="Helvetica")),
            Paragraph(amt_str, amt_st),
            st_par,
        ])

    # Total row
    rows.append([
        Paragraph("", _value()),
        Paragraph("Total", _st("TL",fontSize=8,fontName="Helvetica-Bold",textColor=colors.HexColor("#0f4c81"))),
        Paragraph(f"৳ {total_final:,.2f}", _st("TV",fontSize=9,fontName="Helvetica-Bold",textColor=colors.HexColor("#0f4c81"),alignment=TA_RIGHT,rightPadding=5)),
        Paragraph("", _value()),
    ])
    style_cmds.append(("BACKGROUND",(0,len(rows)-1),(-1,len(rows)-1), colors.HexColor("#dce8f5")))

    t = Table(rows, colWidths=[12*mm,55*mm,38*mm,25*mm])
    t.setStyle(TableStyle(style_cmds))
    story.append(t)

# ── Signature block ───────────────────────────────────────────────────────────
def _is_class_based_student(student: dict) -> bool:
    student_type = str(student.get("student_type","course")).lower()
    if student_type == "class":
        return True
    course_name = student.get("course_name")
    monthly_fee = student.get("monthly_fee") or 0
    return (not course_name or course_name == "—") and float(monthly_fee or 0) > 0


def _signature(story, employee, left_label="Student Signature"):
    sig_path = employee.get("sig_path") or employee.get("signature_path","")
    emp_name = employee.get("emp_name") or employee.get("name","")
    emp_role = employee.get("emp_role") or employee.get("role","")

    left_cell = [
        Paragraph("_"*22, _st("SL",fontName="Helvetica",fontSize=10,alignment=TA_CENTER,textColor=colors.HexColor("#9e9e9e"))),
        Paragraph(left_label, _st("SLL",fontName="Helvetica",fontSize=8,alignment=TA_CENTER,textColor=colors.grey)),
    ]
    right_cell = []
    if sig_path and os.path.exists(sig_path):
        try:
            right_cell.append(RLImage(sig_path, width=40*mm, height=14*mm, kind="proportional"))
        except Exception:
            right_cell.append(Paragraph("_"*22, _st("SL2",fontName="Helvetica",fontSize=10,alignment=TA_CENTER,textColor=colors.HexColor("#9e9e9e"))))
    else:
        right_cell.append(Paragraph("_"*22, _st("SL3",fontName="Helvetica",fontSize=10,alignment=TA_CENTER,textColor=colors.HexColor("#9e9e9e"))))
    if emp_name: right_cell.append(Paragraph(emp_name, _signame()))
    if emp_role: right_cell.append(Paragraph(emp_role, _sigrole()))
    if not emp_name and not emp_role: right_cell.append(Paragraph("Authorized Signatory", _sigrole()))

    sig_t = Table([[left_cell, right_cell]], colWidths=[65*mm, 65*mm])
    sig_t.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"BOTTOM"), ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("TOPPADDING",(0,0),(-1,-1),8), ("BOTTOMPADDING",(0,0),(-1,-1),2),
    ]))
    story.append(sig_t)

# ── PAYMENT RECEIPT ───────────────────────────────────────────────────────────
def generate_payment_receipt(payment: dict, student: dict,
                              employee: dict = None,
                              output_path: str = None) -> str:
    if not REPORTLAB_OK:
        raise RuntimeError("reportlab not installed: pip install reportlab")
    _ensure_dir()
    rno = payment.get("receipt_no","receipt").replace("/","-")
    output_path = output_path or os.path.join(EXPORT_DIR, f"payment_{rno}.pdf")

    doc   = SimpleDocTemplate(output_path, pagesize=A5,
                              rightMargin=14*mm, leftMargin=14*mm,
                              topMargin=10*mm, bottomMargin=10*mm)
    story = []
    _header(story, "PAYMENT RECEIPT")

    amount   = float(payment.get("amount", 0))
    discount = float(payment.get("discount", 0))
    final    = amount - discount
    final_a  = float(student.get("student_final_amount") or student.get("final_amount") or 0)
    total_pd = float(student.get("student_total_paid") or student.get("total_paid") or 0)
    due      = max(0.0, final_a - total_pd)

    is_class = _is_class_based_student(student)
    inst_no  = payment.get("installment_no")
    inst_lbl = "Monthly Payment" if is_class else (f"Installment #{inst_no}" if inst_no else "—")
    course_name = student.get("course_name","—")
    if is_class and course_name in (None, "—"):
        course_name = "Monthly Class"

    fields = [
        ("Receipt No.",     payment.get("receipt_no",""),        "normal"),
        ("Student Name",    student.get("name") or student.get("student_name",""), "normal"),
        ("Student ID",      student.get("student_id") or student.get("sid",""),    "normal"),
    ]
    if not is_class:
        fields.append(("Course", course_name, "normal"))
    fields.extend([
        ("Payment For",     inst_lbl,                              "normal"),
        ("Payment Month",   payment.get("month",""),               "normal"),
        ("Payment Date",    payment.get("date",""),                "normal"),
        ("Amount Received", f"৳ {final:,.2f}",                   "good"),
    ])
    if not is_class:
        fields.extend([
            ("Total Paid",      f"৳ {total_pd:,.2f}",                 "normal"),
            ("Remaining Due",   f"৳ {due:,.2f}",                     "bad" if due>0 else "good"),
        ])
    fields.append(("Note", payment.get("note","") or "—", "normal"))
    story.append(_detail_table(fields))
    story.append(Spacer(1, 8*mm))
    _signature(story, employee or {})
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  ·  Computer-generated receipt",
        _footer()))
    doc.build(story)
    return output_path

# ── ADMISSION RECEIPT ─────────────────────────────────────────────────────────
def generate_admission_receipt(student: dict, payment: dict = None,
                                installments: list = None,
                                employee: dict = None,
                                output_path: str = None) -> str:
    """
    student  : name, student_id, course_name, course_duration, phone, address,
               admission_date, course_fee, discount, final_amount
    payment  : receipt_no, amount  (optional - amount paid at admission)
    installments : list of installment dicts from DB (optional)
    employee : emp_name/name, emp_role/role, sig_path/signature_path
    """
    if not REPORTLAB_OK:
        raise RuntimeError("reportlab not installed: pip install reportlab")
    _ensure_dir()
    safe = student.get("student_id","adm").replace("/","-")
    ts   = datetime.now().strftime("%Y%m%d%H%M%S")
    output_path = output_path or os.path.join(EXPORT_DIR, f"admission_{safe}_{ts}.pdf")

    doc   = SimpleDocTemplate(output_path, pagesize=A5,
                              rightMargin=14*mm, leftMargin=14*mm,
                              topMargin=10*mm, bottomMargin=10*mm)
    story = []
    _header(story, "ADMISSION RECEIPT")

    course_fee = float(student.get("course_fee") or student.get("monthly_fee") or 0)
    discount   = float(student.get("discount", 0))
    final_amt  = float(student.get("final_amount") or (course_fee - discount))
    paid_now   = float((payment or {}).get("amount", 0))
    balance    = max(0.0, final_amt - paid_now)
    rno        = (payment or {}).get("receipt_no","")
    is_class   = _is_class_based_student(student)

    course_label = "Monthly Fee" if is_class else "Course Fee"
    course_name = student.get("course_name","—")
    if is_class and course_name in (None, "—"):
        course_name = "Monthly Class"

    fields = [
        ("Student Name",     student.get("name",""),               "normal"),
        ("Student ID",       student.get("student_id",""),         "normal"),
        ("Course Name",      course_name,                            "normal"),
        ("Course Duration",  student.get("course_duration","—"),   "normal"),
        ("Phone",            student.get("phone","—"),             "normal"),
        ("Address",          student.get("address","—"),           "normal"),
        ("Admission Date",   student.get("admission_date",""),     "normal"),
        (course_label,        f"৳ {course_fee:,.2f}",              "normal"),
        ("Discount",         f"৳ {discount:,.2f}",                "normal"),
        ("Final Amount",     f"৳ {final_amt:,.2f}",               "good"),
    ]
    if paid_now > 0:
        fields.append(("Paid at Admission", f"৳ {paid_now:,.2f}", "good"))
        fields.append(("Balance Due",       f"৳ {balance:,.2f}", "bad" if balance>0 else "good"))
    if rno:
        fields.insert(0, ("Receipt No.", rno, "normal"))

    story.append(_detail_table(fields))

    if installments:
        _installment_table(story, installments, final_amt)

    story.append(Spacer(1, 8*mm))
    _signature(story, employee or {}, left_label="Student Signature")
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  ·  Computer-generated receipt",
        _footer()))
    doc.build(story)
    return output_path

# ── INVESTMENT RECEIPT ────────────────────────────────────────────────────────
def generate_investment_receipt(investment: dict, previous_total: float = 0.0,
                                  total_invested: float = None,
                                  output_path: str = None) -> str:
    """
    investment: investor_name, amount, invest_date, notes,
                student_name (optional), id, created
    """
    if not REPORTLAB_OK:
        raise RuntimeError("reportlab not installed: pip install reportlab")
    _ensure_dir()
    inv_id = investment.get("id", "inv")
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    output_path = output_path or os.path.join(EXPORT_DIR, f"investment_{inv_id}_{ts}.pdf")

    doc = SimpleDocTemplate(output_path, pagesize=A5,
                            rightMargin=14*mm, leftMargin=14*mm,
                            topMargin=10*mm, bottomMargin=10*mm)
    story = []
    receipt_no = f"INV-{ts}-{inv_id}"
    _header(story, "INVESTMENT RECEIPT", receipt_no)

    amount = float(investment.get("amount", 0))
    if total_invested is None:
        total_invested = previous_total + amount

    fields = [
        ("Receipt No.",       receipt_no,                              "normal"),
        ("Investor Name",     investment.get("investor_name", ""), "normal"),
        ("Investment Date",   investment.get("invest_date", ""),  "normal"),
        ("Current Investment", f"৳ {amount:,.2f}",               "good"),
        ("Previous Investment", f"৳ {previous_total:,.2f}",         "normal"),
        ("Total Investment",  f"৳ {total_invested:,.2f}",        "good"),
    ]
    student_name = investment.get("student_name")
    if student_name:
        fields.append(("Linked Student", student_name, "normal"))
    fields.append(("Notes", investment.get("notes", "") or "—", "normal"))

    story.append(_detail_table(fields))
    story.append(Spacer(1, 10*mm))

    ack_style = _st("ACK", fontSize=9, fontName="Helvetica-Oblique",
                    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_MID),
                    spaceAfter=8, leading=13)
    story.append(Paragraph(
        f"This confirms receipt of an investment of ৳ {amount:,.2f} "
        f"by {investment.get('investor_name', '')} on {investment.get('invest_date', '')}.",
        ack_style))
    story.append(Spacer(1, 8*mm))
    _signature(story, {}, left_label="Investor Signature")
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  ·  Computer-generated receipt",
        _footer()))
    doc.build(story)
    return output_path


def generate_cost_receipt(cost: dict, output_path: str = None) -> str:
    """Generate a receipt for a cost entry."""
    if not REPORTLAB_OK:
        raise RuntimeError("reportlab not installed: pip install reportlab")
    _ensure_dir()
    cost_id = cost.get("id", "cost")
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    output_path = output_path or os.path.join(EXPORT_DIR, f"cost_{cost_id}_{ts}.pdf")

    doc = SimpleDocTemplate(output_path, pagesize=A5,
                            rightMargin=14*mm, leftMargin=14*mm,
                            topMargin=10*mm, bottomMargin=10*mm)
    story = []
    receipt_no = f"COST-{ts}-{cost_id}"
    _header(story, "COST RECEIPT", receipt_no)

    amount = float(cost.get("amount", 0))
    paid = float(cost.get("paid_amount", 0))
    remaining = max(0.0, amount - paid)
    cost_type = "Course-wise" if cost.get("cost_type") == "course-wise" else "General"
    course_name = cost.get("course_name", "—") or "—"

    fields = [
        ("Receipt No.",   receipt_no,                             "normal"),
        ("Cost Type",     cost_type,                              "normal"),
        ("Description",   cost.get("description", "—"),        "normal"),
        ("Course",        course_name,                            "normal"),
        ("Investor",      cost.get("investor", "—") or "—",   "normal"),
        ("Amount",        f"৳ {amount:,.2f}",                   "good"),
        ("Paid",          f"৳ {paid:,.2f}",                     "normal"),
        ("Remaining",     f"৳ {remaining:,.2f}",                "bad" if remaining > 0 else "good"),
        ("Paid By",       cost.get("paid_by", "—") or "—",   "normal"),
        ("Paid Date",     cost.get("paid_date", "—") or "—", "normal"),
        ("Notes",         cost.get("note", "") or "—",        "normal"),
    ]

    story.append(_detail_table(fields))
    story.append(Spacer(1, 10*mm))
    ack_style = _st("ACK", fontSize=9, fontName="Helvetica-Oblique",
                    alignment=TA_CENTER, textColor=colors.HexColor(T.TEXT_MID),
                    spaceAfter=8, leading=13)
    story.append(Paragraph(
        f"This confirms payment details for the cost '{cost.get('description','')}'.", ack_style))
    story.append(Spacer(1, 8*mm))
    _signature(story, {}, left_label="Authorized Signature")
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %b %Y %H:%M')}  ·  Computer-generated receipt",
        _footer()))
    doc.build(story)
    return output_path
