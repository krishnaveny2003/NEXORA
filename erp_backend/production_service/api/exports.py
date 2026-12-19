import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from core.rbac import require_production_department
from core.security import AuthContext
from db.session import get_db
from logger import get_logger
from models import orm

router = APIRouter(prefix="/export", tags=["export"])
logger = get_logger(__name__)

_HEADER_BG = "1E293B"
_HEADER_FG = "FFFFFF"
_ALT_ROW_BG = "F8FAFC"


def _style_header(ws, headers: list[str]) -> None:
    fill = PatternFill(fill_type="solid", fgColor=_HEADER_BG)
    font = Font(bold=True, color=_HEADER_FG, size=11)
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22


def _auto_width(ws) -> None:
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)


def _alt_fill(ws, row: int) -> None:
    if row % 2 == 0:
        fill = PatternFill(fill_type="solid", fgColor=_ALT_ROW_BG)
        for cell in ws[row]:
            cell.fill = fill


def _stream_workbook(wb: Workbook, filename: str) -> StreamingResponse:
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/intermediary-products", operation_id="ExportIntermediaryProductsToExcel")
def export_intermediary_products(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Download all intermediary products as .xlsx."""
    rows = (
        db.query(orm.IntermediaryProduct)
        .order_by(orm.IntermediaryProduct.production_date.desc())
        .all()
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "Intermediary Products"
    headers = [
        "Product ID", "Raw Material ID", "Inventory ID",
        "Inventory Qty", "Product Qty", "Unit Cost", "Total Cost",
        "Production Date", "Expiration Date", "Created At",
    ]
    _style_header(ws, headers)
    for row_idx, r in enumerate(rows, start=2):
        ws.append([
            str(r.intermediary_product_id),
            str(r.raw_material_id),
            str(r.inventory_id),
            r.inventory_quantity,
            r.intermediary_product_quantity,
            r.unit_cost,
            r.total_cost,
            r.production_date.isoformat() if r.production_date else "",
            r.expiration_date.isoformat() if r.expiration_date else "",
            r.created_at.isoformat() if r.created_at else "",
        ])
        _alt_fill(ws, row_idx)
    _auto_width(ws)
    ws.freeze_panes = "A2"
    filename = f"intermediary_products_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    logger.info("Exported %s intermediary products", len(rows))
    return _stream_workbook(wb, filename)


@router.get("/final-products", operation_id="ExportFinalProductsToExcel")
def export_final_products(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Download all final products as .xlsx."""
    rows = (
        db.query(orm.FinalProduct)
        .order_by(orm.FinalProduct.production_date.desc())
        .all()
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "Final Products"
    headers = [
        "Product ID", "Raw Material ID", "Inventory ID",
        "Inventory Qty", "Product Qty", "Unit Cost", "Total Cost",
        "Production Date", "Expiration Date", "Created At",
    ]
    _style_header(ws, headers)
    for row_idx, r in enumerate(rows, start=2):
        ws.append([
            str(r.final_product_id),
            str(r.raw_material_id),
            str(r.inventory_id),
            r.inventory_quantity,
            r.final_product_quantity,
            r.unit_cost,
            r.total_cost,
            r.production_date.isoformat() if r.production_date else "",
            r.expiration_date.isoformat() if r.expiration_date else "",
            r.created_at.isoformat() if r.created_at else "",
        ])
        _alt_fill(ws, row_idx)
    _auto_width(ws)
    ws.freeze_panes = "A2"
    filename = f"final_products_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    logger.info("Exported %s final products", len(rows))
    return _stream_workbook(wb, filename)


@router.get("/waste", operation_id="ExportWasteToExcel")
def export_waste(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_production_department),
):
    """Download all waste records as .xlsx."""
    rows = db.query(orm.Waste).order_by(orm.Waste.waste_id).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Waste"
    headers = ["Waste ID", "Intermediary Product ID", "Final Product ID", "Quantity", "Price"]
    _style_header(ws, headers)
    for row_idx, r in enumerate(rows, start=2):
        ws.append([
            str(r.waste_id),
            str(r.intermediary_product_id) if r.intermediary_product_id else "",
            str(r.final_product_id) if r.final_product_id else "",
            r.quantity,
            r.price,
        ])
        _alt_fill(ws, row_idx)
    _auto_width(ws)
    ws.freeze_panes = "A2"
    filename = f"waste_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    logger.info("Exported %s waste records", len(rows))
    return _stream_workbook(wb, filename)
