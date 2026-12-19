from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from core.rbac import require_sales_department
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


def _build_invoice_pdf(sale: orm.SaleOperation, product: orm.Product) -> bytes:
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
    section_style = ParagraphStyle(
        "Section", parent=styles["Normal"],
        textColor=_ACCENT, fontSize=10, spaceBefore=8, spaceAfter=4,
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"],
        textColor=_TEXT, fontSize=9, leading=14,
    )

    table_style = TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), _DARK),
        ("TEXTCOLOR", (1, 0), (1, -1), _TEXT),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_LIGHT_GRAY, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ])

    story = [
        Paragraph("SALES INVOICE", title_style),
        Paragraph(f"Reference: INV-{str(sale.operation_id)[:8].upper()}", subtitle_style),
        HRFlowable(width="100%", thickness=2, color=_ACCENT, spaceAfter=12),
        Spacer(1, 0.3 * cm),
    ]

    # Metadata
    meta_data = [
        ["Operation ID", str(sale.operation_id)],
        ["Date", sale.operation_date.strftime("%d/%m/%Y %H:%M") if sale.operation_date else "—"],
    ]
    meta_table = Table(meta_data, colWidths=[4 * cm, 12 * cm])
    meta_table.setStyle(table_style)
    story += [meta_table, Spacer(1, 0.5 * cm)]

    # Product section
    story.append(Paragraph("<b>PRODUCT</b>", section_style))
    product_data = [
        ["Name", product.product_name],
        ["SKU", product.sku],
        ["Product ID", str(product.product_id)],
    ]
    product_table = Table(product_data, colWidths=[4 * cm, 12 * cm])
    product_table.setStyle(table_style)
    story += [product_table, Spacer(1, 0.5 * cm)]

    # Order lines
    story.append(Paragraph("<b>ORDER DETAILS</b>", section_style))
    order_headers = ["Product", "Quantity", "Unit Price", "Total"]
    order_rows = [
        order_headers,
        [
            product.product_name,
            f"{sale.quantity:,.2f}",
            f"{sale.price:,.2f}",
            f"{sale.total_price:,.2f}",
        ],
    ]
    order_table = Table(order_rows, colWidths=[7 * cm, 3 * cm, 3 * cm, 3 * cm])
    order_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), _DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _LIGHT_GRAY]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story += [order_table, Spacer(1, 0.3 * cm)]

    # Total row
    total_row = Table(
        [["", "", "TOTAL", f"{sale.total_price:,.2f}"]],
        colWidths=[7 * cm, 3 * cm, 3 * cm, 3 * cm],
    )
    total_row.setStyle(TableStyle([
        ("BACKGROUND", (2, 0), (-1, 0), _ACCENT),
        ("TEXTCOLOR", (2, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(total_row)

    story += [
        Spacer(1, 1 * cm),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1")),
        Paragraph(
            "Generated by ERP Sales Service",
            ParagraphStyle("Footer", parent=styles["Normal"], textColor=colors.HexColor("#94A3B8"), fontSize=8, alignment=1),
        ),
    ]

    doc.build(story)
    return buf.getvalue()


@router.get(
    "/sales/{operation_id}",
    operation_id="GetSalesInvoicePDF",
    response_class=Response,
)
def get_sales_invoice_pdf(
    operation_id: UUID,
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Generate and return a sales invoice PDF for the given operation."""
    sale = (
        db.query(orm.SaleOperation)
        .filter(orm.SaleOperation.operation_id == operation_id)
        .first()
    )
    if sale is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale operation not found")

    product = (
        db.query(orm.Product)
        .filter(orm.Product.product_id == sale.product_id)
        .first()
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    pdf_bytes = _build_invoice_pdf(sale, product)
    filename = f"INV-{str(operation_id)[:8].upper()}.pdf"
    logger.info("Generated invoice PDF for sale: %s", operation_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
