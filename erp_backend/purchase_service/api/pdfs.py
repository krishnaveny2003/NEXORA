from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from reportlab.graphics.barcode import code128
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    Flowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from core.rbac import require_get_all_raw_material_access, require_purchasing_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm

router = APIRouter(prefix="/pdf", tags=["pdf"])
logger = get_logger(__name__)

_PAGE_W, _PAGE_H = A4
_MARGIN = 2 * cm

_DARK = colors.HexColor("#1E293B")
_ACCENT = colors.HexColor("#3B82F6")
_LIGHT_GRAY = colors.HexColor("#F1F5F9")
_TEXT = colors.HexColor("#334155")


class _Code128Flowable(Flowable):
    """Render a Code128 barcode in a platypus story."""

    def __init__(self, value: str, bar_width: float = 0.55 * mm, bar_height: float = 18 * mm):
        self.value = value
        self.bar_width = bar_width
        self.bar_height = bar_height
        self._width = 0
        self._height = bar_height + 4 * mm

    def wrap(self, availWidth, availHeight):
        """Reserve space for the barcode drawing."""
        barcode = code128.Code128(self.value, barWidth=self.bar_width, barHeight=self.bar_height)
        self._width = barcode.width
        return self._width, self._height

    def draw(self):
        """Paint the barcode on the canvas."""
        barcode = code128.Code128(self.value, barWidth=self.bar_width, barHeight=self.bar_height)
        barcode.drawOn(self.canv, 0, 2 * mm)


def _format_expiration_date(value) -> str:
    """Format expiration for display on the PDF."""
    if value is None:
        return "—"
    return value.strftime("%d/%m/%Y")


def _build_raw_material_barcode_pdf(material: orm.RawMaterial) -> bytes:
    """Build a PDF with raw material name, expiration date, and scannable barcode."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=_MARGIN,
        rightMargin=_MARGIN,
        topMargin=_MARGIN,
        bottomMargin=_MARGIN,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"], textColor=_DARK, fontSize=20, spaceAfter=8,
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"], textColor=_TEXT, fontSize=11, leading=16,
    )

    rows = [
        ["Name", material.raw_material_name],
        ["Expiration date", _format_expiration_date(material.expiration_date)],
        ["Barcode", material.barcode],
    ]
    table = Table(rows, colWidths=[5 * cm, 11 * cm])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("TEXTCOLOR", (0, 0), (0, -1), _DARK),
        ("TEXTCOLOR", (1, 0), (1, -1), _TEXT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_LIGHT_GRAY, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))

    story = [
        Paragraph("RAW MATERIAL", title_style),
        HRFlowable(width="100%", thickness=2, color=_ACCENT, spaceAfter=14),
        table,
        Spacer(1, 0.8 * cm),
        _Code128Flowable(material.barcode),
    ]
    doc.build(story)
    return buf.getvalue()


def _build_purchase_order_pdf(purchase: orm.Purchasing, provider: orm.Provider, material: orm.RawMaterial) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=_MARGIN,
        rightMargin=_MARGIN,
        topMargin=_MARGIN,
        bottomMargin=_MARGIN,
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        textColor=_DARK, fontSize=22, spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        textColor=_ACCENT, fontSize=11, spaceAfter=2,
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"],
        textColor=_TEXT, fontSize=9, leading=14,
    )

    total_price = round(purchase.quantity * purchase.unit_price, 2)
    status_color = {
        "pending": colors.orange,
        "confirmed": colors.blue,
        "received": colors.green,
        "paid": colors.darkgreen,
        "cancelled": colors.red,
    }.get(purchase.status.value, colors.gray)

    story = [
        Paragraph("PURCHASE ORDER", title_style),
        Paragraph(f"Reference: PO-{str(purchase.operation_id)[:8].upper()}", subtitle_style),
        HRFlowable(width="100%", thickness=2, color=_ACCENT, spaceAfter=12),
        Spacer(1, 0.3 * cm),
    ]

    # Metadata table
    meta_data = [
        ["Operation ID", str(purchase.operation_id)],
        ["Created", purchase.created_at.strftime("%d/%m/%Y %H:%M") if purchase.created_at else "—"],
        ["Status", purchase.status.value.upper()],
        ["Expiration date", _format_expiration_date(purchase.expiration_date)],
    ]
    meta_table = Table(meta_data, colWidths=[4 * cm, 12 * cm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), _DARK),
        ("TEXTCOLOR", (1, 0), (1, -1), _TEXT),
        ("TEXTCOLOR", (1, 2), (1, 2), status_color),
        ("FONTNAME", (1, 2), (1, 2), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_LIGHT_GRAY, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [meta_table, Spacer(1, 0.5 * cm)]

    # Provider section
    story.append(Paragraph("<b>SUPPLIER</b>", ParagraphStyle("SectionHead", parent=styles["Normal"], textColor=_ACCENT, fontSize=10, spaceBefore=8, spaceAfter=4)))
    provider_name = f"{provider.first_name} {provider.last_name}"
    if provider.company_name:
        provider_name = f"{provider.company_name} ({provider_name})"
    provider_lines = [
        ["Name", provider_name],
        ["Email", provider.email or "—"],
        ["Phone", provider.phone or "—"],
        ["Address", provider.address or "—"],
        ["VAT Number", provider.vat_number or "—"],
        ["IBAN", provider.iban or "—"],
    ]
    prov_table = Table(provider_lines, colWidths=[4 * cm, 12 * cm])
    prov_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), _DARK),
        ("TEXTCOLOR", (1, 0), (1, -1), _TEXT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_LIGHT_GRAY, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [prov_table, Spacer(1, 0.5 * cm)]

    # Order lines table
    story.append(Paragraph("<b>ORDER DETAILS</b>", ParagraphStyle("SectionHead", parent=styles["Normal"], textColor=_ACCENT, fontSize=10, spaceBefore=8, spaceAfter=4)))
    order_headers = ["Raw Material", "Label", "Quantity", "Unit Price", "Total"]
    order_rows = [
        order_headers,
        [
            material.raw_material_name,
            material.raw_material_label,
            f"{purchase.quantity:,.2f}",
            f"{purchase.unit_price:,.2f}",
            f"{total_price:,.2f}",
        ],
    ]
    order_table = Table(order_rows, colWidths=[4 * cm, 4 * cm, 2.5 * cm, 2.5 * cm, 3 * cm])
    order_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), _DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _LIGHT_GRAY]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [order_table, Spacer(1, 0.3 * cm)]

    # Total row
    total_row = Table(
        [["", "", "", "TOTAL", f"{total_price:,.2f}"]],
        colWidths=[4 * cm, 4 * cm, 2.5 * cm, 2.5 * cm, 3 * cm],
    )
    total_row.setStyle(TableStyle([
        ("BACKGROUND", (3, 0), (-1, 0), _ACCENT),
        ("TEXTCOLOR", (3, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(total_row)

    if purchase.notes:
        story += [
            Spacer(1, 0.5 * cm),
            Paragraph("<b>NOTES</b>", ParagraphStyle("SectionHead", parent=styles["Normal"], textColor=_ACCENT, fontSize=10, spaceBefore=8, spaceAfter=4)),
            Paragraph(purchase.notes, label_style),
        ]

    story += [
        Spacer(1, 1 * cm),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1")),
        Paragraph("Generated by ERP Purchase Service", ParagraphStyle("Footer", parent=styles["Normal"], textColor=colors.HexColor("#94A3B8"), fontSize=8, alignment=1)),
    ]

    doc.build(story)
    return buf.getvalue()


@router.get(
    "/purchases/{operation_id}",
    operation_id="GetPurchaseOrderPDF",
    response_class=Response,
)
def get_purchase_order_pdf(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_purchasing_department),
):
    """Generate and return a purchase order PDF for the given operation."""
    purchase = db.query(orm.Purchasing).filter(orm.Purchasing.operation_id == operation_id).first()
    if purchase is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase operation not found")

    provider = db.query(orm.Provider).filter(orm.Provider.provider_id == purchase.provider_id).first()
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")

    material = db.query(orm.RawMaterial).filter(orm.RawMaterial.raw_material_id == purchase.raw_material_id).first()
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Raw material not found")

    pdf_bytes = _build_purchase_order_pdf(purchase, provider, material)
    filename = f"PO-{str(operation_id)[:8].upper()}.pdf"
    logger.info("Generated PDF for purchase: %s", operation_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get(
    "/raw-materials/{raw_material_id}",
    operation_id="GetRawMaterialBarcodePDF",
    response_class=Response,
)
def get_raw_material_barcode_pdf(
    raw_material_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_get_all_raw_material_access),
):
    """Return a PDF with raw material name, expiration date, and barcode."""
    material = (
        db.query(orm.RawMaterial)
        .filter(orm.RawMaterial.raw_material_id == raw_material_id)
        .first()
    )
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Raw material not found")

    pdf_bytes = _build_raw_material_barcode_pdf(material)
    safe_name = material.raw_material_name.replace(" ", "-")[:40]
    filename = f"raw-material-{safe_name}.pdf"
    logger.info("Generated barcode PDF for raw material: %s", raw_material_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
