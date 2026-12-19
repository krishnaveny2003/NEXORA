import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from core.rbac import require_inventory_staff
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


@router.get("/inventory", operation_id="ExportInventoryToExcel")
def export_inventory(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Download all inventory lots as .xlsx."""
    lots = db.query(orm.Inventory).order_by(orm.Inventory.entry_date.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Inventory Lots"

    headers = [
        "Lot ID", "Raw Material ID", "Quantity",
        "Entry Date", "Exit Date", "Expiration Date",
    ]
    _style_header(ws, headers)

    for row_idx, lot in enumerate(lots, start=2):
        ws.append([
            str(lot.id),
            str(lot.raw_material_id),
            lot.quantity,
            lot.entry_date.isoformat() if lot.entry_date else "",
            lot.exit_date.isoformat() if lot.exit_date else "",
            lot.expiration_date.isoformat() if lot.expiration_date else "",
        ])
        _alt_fill(ws, row_idx)

    _auto_width(ws)
    ws.freeze_panes = "A2"

    filename = f"inventory_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    logger.info("Exported %s inventory lots to Excel", len(lots))
    return _stream_workbook(wb, filename)


@router.get("/inventory/history", operation_id="ExportInventoryHistoryToExcel")
def export_inventory_history(
    db: Session = Depends(get_db),
    _auth: AuthContext = Depends(require_inventory_staff),
):
    """Download the full movement ledger as .xlsx."""
    rows = (
        db.query(orm.InventoryHistory)
        .order_by(orm.InventoryHistory.occurred_at.desc())
        .all()
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Movement Ledger"

    headers = [
        "Log ID", "Lot ID", "Exit Qty", "Previous Qty", "Current Qty",
        "Occurred At", "Reference Type", "Reference ID",
    ]
    _style_header(ws, headers)

    for row_idx, h in enumerate(rows, start=2):
        ws.append([
            str(h.log_inventory_id),
            str(h.inventory_id),
            h.exit_quantity,
            h.previous_quantity,
            h.current_quantity,
            h.occurred_at.isoformat(),
            h.reference_type or "",
            str(h.reference_id) if h.reference_id else "",
        ])
        _alt_fill(ws, row_idx)

    _auto_width(ws)
    ws.freeze_panes = "A2"

    filename = f"inventory_history_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.xlsx"
    logger.info("Exported %s movement history rows to Excel", len(rows))
    return _stream_workbook(wb, filename)
