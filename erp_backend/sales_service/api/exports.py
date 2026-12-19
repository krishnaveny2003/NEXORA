from io import BytesIO

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session, joinedload

from core.rbac import require_sales_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm

router = APIRouter(prefix="/export", tags=["export"])
logger = get_logger(__name__)

_HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
_HEADER_FONT = Font(color="F8FAFC", bold=True)
_HEADER_ALIGN = Alignment(horizontal="center", vertical="center")


def _style_header_row(ws, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = _HEADER_ALIGN


def _auto_width(ws) -> None:
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)


def _stream_workbook(wb: Workbook, filename: str) -> StreamingResponse:
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/sales", operation_id="ExportSalesToExcel")
def export_sales(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Download all sale operations enriched with product name as Excel."""
    sales = (
        db.query(orm.SaleOperation)
        .options(joinedload(orm.SaleOperation.product))
        .order_by(orm.SaleOperation.operation_date.desc())
        .all()
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Sales"

    headers = [
        "Operation ID", "Product Name", "SKU",
        "Quantity", "Unit Price", "Total Price", "Status", "Operation Date",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))

    for s in sales:
        ws.append([
            str(s.operation_id),
            s.product.product_name if s.product else "",
            s.product.sku if s.product else "",
            s.quantity,
            s.price,
            s.total_price,
            s.status.value if s.status else "",
            s.operation_date.isoformat() if s.operation_date else "",
        ])

    _auto_width(ws)
    logger.info("Exported %s sales to Excel", len(sales))
    return _stream_workbook(wb, "sales.xlsx")


@router.get("/products", operation_id="ExportProductsToExcel")
def export_products(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_sales_department),
):
    """Download all products with latest price as Excel."""
    products = db.query(orm.Product).order_by(orm.Product.product_name).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Products"

    headers = ["Product ID", "Name", "SKU", "Final Product ID", "Latest Price", "Currency"]
    ws.append(headers)
    _style_header_row(ws, len(headers))

    for p in products:
        latest = (
            db.query(orm.ProductPrice)
            .filter(orm.ProductPrice.product_id == p.product_id)
            .order_by(
                orm.ProductPrice.created_at.desc(),
                orm.ProductPrice.product_price_id.desc(),
            )
            .first()
        )
        ws.append([
            str(p.product_id),
            p.product_name,
            p.sku,
            str(p.final_product_id) if p.final_product_id else "",
            float(latest.price) if latest else "",
            latest.currency if latest else "",
        ])

    _auto_width(ws)
    logger.info("Exported %s products to Excel", len(products))
    return _stream_workbook(wb, "products.xlsx")
