import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { EmptyDataNotice } from "@/shared/components/EmptyState/EmptyDataNotice";
import { TablePagination } from "@/shared/components/DataTable/TablePagination";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/shared/components/ui/table";

const DEFAULT_PAGE_SIZE = 10;

/** Resolve stable row key for React list rendering. */
function resolveRowKey(row, index, getRowKey) {
  if (getRowKey) {
    return getRowKey(row, index);
  }
  return (
    row.id ??
    row.operation_id ??
    row.product_id ??
    row.intermediary_product_id ??
    row.final_product_id ??
    row.waste_id ??
    row.log_inventory_id ??
    row.raw_material_id ??
    row.notification_id ??
    row.provider_id ??
    row.purchaser_id ??
    row.inventory_id ??
    index
  );
}

/** Data table with client-side page numbers; optional row navigation. */
export function DataTable({
  columns,
  rows,
  emptyMessage,
  emptyTitle,
  getRowKey,
  getRowHref,
  onRowClick,
  pageSize: pageSizeProp = DEFAULT_PAGE_SIZE,
  paginate = true,
}) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(pageSizeProp);

  const total = rows?.length ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / pageSize) || 1);
  const clickable = Boolean(getRowHref || onRowClick);

  useEffect(() => {
    setPage(1);
  }, [rows, pageSize]);

  useEffect(() => {
    if (page > pageCount) setPage(pageCount);
  }, [page, pageCount]);

  const pageRows = useMemo(() => {
    if (!paginate || !rows?.length) return rows || [];
    const start = (page - 1) * pageSize;
    return rows.slice(start, start + pageSize);
  }, [rows, page, pageSize, paginate]);

  if (!rows?.length) {
    return (
      <EmptyDataNotice
        title={emptyTitle || t("common.nothingHere")}
        message={emptyMessage || t("common.emptyDefault")}
      />
    );
  }

  const showPager = paginate && total > DEFAULT_PAGE_SIZE;

  function handleRowActivate(row) {
    if (getRowHref) {
      navigate(getRowHref(row));
      return;
    }
    onRowClick?.(row);
  }

  return (
    <div className="space-y-3">
      <div className="rounded-md border border-border/80">
        <Table>
          <TableHeader>
            <TableRow>
              {columns.map((col) => (
                <TableHead key={col.key}>{col.label}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {pageRows.map((row, idx) => (
              <TableRow
                key={resolveRowKey(row, idx, getRowKey)}
                className={clickable ? "cursor-pointer hover:bg-muted/40" : undefined}
                onClick={clickable ? () => handleRowActivate(row) : undefined}
                onKeyDown={
                  clickable
                    ? (e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          handleRowActivate(row);
                        }
                      }
                    : undefined
                }
                tabIndex={clickable ? 0 : undefined}
                role={clickable ? "link" : undefined}
              >
                {columns.map((col) => (
                  <TableCell
                    key={col.key}
                    onClick={col.key === "actions" ? (e) => e.stopPropagation() : undefined}
                  >
                    {col.render ? col.render(row) : row[col.key]}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {showPager ? (
        <TablePagination
          page={page}
          pageCount={pageCount}
          pageSize={pageSize}
          total={total}
          onPageChange={setPage}
          onPageSizeChange={setPageSize}
        />
      ) : null}
    </div>
  );
}
