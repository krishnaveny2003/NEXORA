from io import BytesIO

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from core.rbac import require_purchasing_department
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
    """Apply dark header styling to the first row."""
    for col in range(1, col_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = _HEADER_ALIGN


def _auto_width(ws) -> None:
    """Set column widths based on content length."""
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


@router.get("/purchases", operation_id="ExportPurchasesToExcel")
def export_purchases(db: Session = Depends(get_db), _auth: AuthContext = Depends(require_purchasing_department)):
    """Download all purchase operations as an Excel file."""
    purchases = db.query(orm.Purchasing).order_by(orm.Purchasing.created_at.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Purchases"

    headers = [
        "Operation ID", "Raw Material ID", "Provider ID",
        "Quantity", "Unit Price", "Total Price",
        "Status", "Notes", "Expiration Date", "Created At", "Updated At",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))

    for p in purchases:
        ws.append([
            str(p.operation_id),
            str(p.raw_material_id),
            str(p.provider_id),
            p.quantity,
            p.unit_price,
            round(p.quantity * p.unit_price, 2),
            p.status.value,
            p.notes or "",
            p.expiration_date.isoformat() if p.expiration_date else "",
            p.created_at.isoformat() if p.created_at else "",
            p.updated_at.isoformat() if p.updated_at else "",
        ])

    _auto_width(ws)
    logger.info("Exported %s purchases to Excel", len(purchases))
    return _stream_workbook(wb, "purchases.xlsx")


@router.get("/providers", operation_id="ExportProvidersToExcel")
def export_providers(db: Session = Depends(get_db), _auth: AuthContext = Depends(require_purchasing_department)):
    """Download all providers as an Excel file."""
    providers = db.query(orm.Provider).order_by(orm.Provider.last_name).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Providers"

    headers = [
        "Provider ID", "First Name", "Last Name", "Company Name",
        "Email", "Phone", "Address", "VAT Number", "IBAN",
    ]
    ws.append(headers)
    _style_header_row(ws, len(headers))

    for p in providers:
        ws.append([
            str(p.provider_id),
            p.first_name,
            p.last_name,
            p.company_name or "",
            p.email or "",
            p.phone or "",
            p.address or "",
            p.vat_number or "",
            p.iban or "",
        ])

    _auto_width(ws)
    logger.info("Exported %s providers to Excel", len(providers))
    return _stream_workbook(wb, "providers.xlsx")


@router.get("/raw-materials", operation_id="ExportRawMaterialsToExcel")
def export_raw_materials(db: Session = Depends(get_db), _auth: AuthContext = Depends(require_purchasing_department)):
    """Download all raw materials as an Excel file."""
    materials = db.query(orm.RawMaterial).order_by(orm.RawMaterial.raw_material_label).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Raw Materials"

    headers = ["Material ID", "Label", "Name", "Barcode", "Expiration Date"]
    ws.append(headers)
    _style_header_row(ws, len(headers))

    for m in materials:
        ws.append([
            str(m.raw_material_id),
            m.raw_material_label,
            m.raw_material_name,
            m.barcode,
            m.expiration_date.isoformat() if m.expiration_date else "",
        ])

    _auto_width(ws)
    logger.info("Exported %s raw materials to Excel", len(materials))
    return _stream_workbook(wb, "raw_materials.xlsx")
