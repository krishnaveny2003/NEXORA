import io
import json as _json
from uuid import UUID

import qrcode
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from core.rbac import require_inventory_staff
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm

router = APIRouter(prefix="/pdf", tags=["pdf"])
logger = get_logger(__name__)

_DARK = colors.HexColor("#1E293B")
_BLUE = colors.HexColor("#3B82F6")
_LIGHT = colors.HexColor("#F1F5F9")
_MUTED = colors.HexColor("#64748B")


def _qr_image(lot: orm.Inventory, size_mm: float = 40) -> Image:
    """Build QR code for lot id and quantity."""
    payload = _json.dumps(
        {
            "lot_id": str(lot.id),
            "raw_material_id": str(lot.raw_material_id),
            "quantity": lot.quantity,
            "exp": lot.expiration_date.isoformat() if lot.expiration_date else None,
        },
        separators=(",", ":"),
    )

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    size = size_mm * mm
    return Image(buf, width=size, height=size)


def _build_lot_label_pdf(lot: orm.Inventory) -> bytes:
    """Render a simple A4 lot label PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Heading1"],
        fontSize=18, textColor=_DARK, spaceAfter=2 * mm,
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"],
        fontSize=9, textColor=_MUTED,
    )
    value_style = ParagraphStyle(
        "Value", parent=styles["Normal"],
        fontSize=11, textColor=_DARK, fontName="Helvetica-Bold",
    )

    lot_label = str(lot.id)[:8].upper()
    story = [
        Paragraph("INVENTORY LOT LABEL", title_style),
        Spacer(1, 4 * mm),
        HRFlowable(width="100%", thickness=1, color=_BLUE, spaceAfter=4 * mm),
    ]

    def _row(label: str, value: str):
        return [Paragraph(label, label_style), Paragraph(str(value) if value else "—", value_style)]

    detail_data = [
        _row("Lot ID", str(lot.id)),
        _row("Raw Material ID", str(lot.raw_material_id)),
        _row("Quantity", str(lot.quantity)),
        _row("Entry Date", lot.entry_date.strftime("%Y-%m-%d") if lot.entry_date else "—"),
        _row("Exit Date", lot.exit_date.strftime("%Y-%m-%d") if lot.exit_date else "—"),
        _row("Expiration Date", lot.expiration_date.strftime("%Y-%m-%d") if lot.expiration_date else "—"),
    ]

    detail_table = Table(
        detail_data,
        colWidths=[40 * mm, 75 * mm],
        style=TableStyle([
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, _LIGHT]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]),
    )

    content_table = Table(
        [[detail_table, _qr_image(lot, size_mm=42)]],
        colWidths=["65%", "35%"],
        style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "CENTER"),
            ("LEFTPADDING", (1, 0), (1, 0), 8),
        ]),
    )
    story.append(content_table)
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(
        f"ERP Inventory System · Lot {lot_label}",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=_MUTED, alignment=1),
    ))

    doc.build(story)
    buf.seek(0)
    return buf.read()


@router.get(
    "/inventory/{inventory_id}",
    operation_id="GetLotLabelPDF",
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_lot_label_pdf(
    inventory_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Generate a lot label PDF with QR code."""
    lot = db.query(orm.Inventory).filter(orm.Inventory.id == inventory_id).first()
    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory lot not found",
        )

    pdf_bytes = _build_lot_label_pdf(lot)
    lot_label = str(lot.id)[:8]
    logger.info("Generated lot label PDF for lot %s", inventory_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="lot-{lot_label}.pdf"'},
    )
