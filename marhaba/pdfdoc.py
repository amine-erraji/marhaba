"""Booking confirmation as a PDF with a QR code (ReportLab)."""
import io
import math

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

NAVY = HexColor("#0F2142")
GOLD = HexColor("#D4AE5F")
CREAM = HexColor("#F7F1E6")
INK = HexColor("#14213D")
MUTED = HexColor("#5E6678")


def qr_drawing(text, size=120):
    widget = QrCodeWidget(text, barLevel="M")
    x1, y1, x2, y2 = widget.getBounds()
    w, h = x2 - x1, y2 - y1
    d = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
    d.add(widget)
    return d


def qr_svg(text, size=150):
    """Inline SVG QR code for the booking page."""
    svg = renderSVG.drawToString(qr_drawing(text, size))
    return svg[svg.index("<svg"):]


def _star(c, cx, cy, r_out, r_in, fill):
    p = c.beginPath()
    for i in range(16):
        r = r_out if i % 2 == 0 else r_in
        a = math.pi * i / 8
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        p.moveTo(x, y) if i == 0 else p.lineTo(x, y)
    p.close()
    c.setFillColor(fill)
    c.drawPath(p, stroke=0, fill=1)


def booking_pdf(booking, lines, verify_url, status_label, paid_line=None):
    """lines: list of (label, value) shown in the details table."""
    buf = io.BytesIO()
    W, H = A4
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Marhaba booking {booking['booking_no']}")

    # header band with zellige stars
    c.setFillColor(NAVY)
    c.rect(0, H - 150, W, 150, stroke=0, fill=1)
    for i in range(0, int(W) + 40, 40):
        _star(c, i, H - 6, 9, 4, GOLD)
    _star(c, 70, H - 80, 30, 21, HexColor("#1C3766"))
    _star(c, 70, H - 80, 22, 15, GOLD)
    c.setFillColor(CREAM)
    c.setFont("Times-Bold", 30)
    c.drawString(115, H - 78, "Marhaba")
    c.setFont("Helvetica", 10)
    c.setFillColor(GOLD)
    c.drawString(116, H - 96, "RIADS & LOCAL GUIDES OF MOROCCO")
    c.setFillColor(CREAM)
    c.setFont("Helvetica-Bold", 13)
    c.drawRightString(W - 40, H - 70, "BOOKING CONFIRMATION")
    c.setFont("Helvetica", 11)
    c.drawRightString(W - 40, H - 90, f"No. {booking['booking_no']}")

    # status pill
    y = H - 200
    c.setFillColor(HexColor("#E3F0EC") if status_label.lower() in ("confirmed", "completed") else HexColor("#F6EEDB"))
    c.roundRect(40, y, 170, 28, 14, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(56, y + 9, f"Status: {status_label}")

    # details table
    y -= 30
    c.setFont("Helvetica-Bold", 15)
    c.setFillColor(NAVY)
    c.drawString(40, y, "Details")
    y -= 14
    for label, value in lines:
        y -= 26
        c.setStrokeColor(HexColor("#E6DCC9"))
        c.line(40, y - 8, W - 220, y - 8)
        c.setFont("Helvetica", 10.5)
        c.setFillColor(MUTED)
        c.drawString(40, y, str(label))
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(INK)
        c.drawRightString(W - 220, y, str(value)[:60])

    # QR block
    qr = qr_drawing(verify_url, 150)
    renderPDF.draw(qr, c, W - 195, H - 420)
    c.setFont("Helvetica", 8.5)
    c.setFillColor(MUTED)
    c.drawCentredString(W - 120, H - 435, "Scan to verify this booking")

    if paid_line:
        y -= 40
        c.setFillColor(HexColor("#F6EEDB"))
        c.roundRect(40, y - 6, W - 260, 30, 8, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica", 10.5)
        c.drawString(54, y + 5, paid_line)

    # footer
    c.setFillColor(NAVY)
    c.rect(0, 0, W, 60, stroke=0, fill=1)
    c.setFillColor(CREAM)
    c.setFont("Helvetica", 9)
    c.drawString(40, 34, "Marhaba — student project, Comprehensive Practice 2 (Web + Database).")
    c.drawString(40, 20, "Demo document: payments are simulated, no real money was charged.")
    c.setFillColor(GOLD)
    c.drawRightString(W - 40, 27, "Marhaba  -  Welcome  -  Bienvenue")
    c.showPage()
    c.save()
    return buf.getvalue()
