import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from "recharts";
import { CHART_COLORS, CHART_MARGIN } from "@/modules/dashboard/constants/chartTheme";
import { formatCurrency, formatNumber } from "@/shared/utils/format";

function truncateLabel(label, max = 18) {
  const text = String(label ?? "");
  return text.length > max ? `${text.slice(0, max)}…` : text;
}

/** Horizontal bar chart for category reports. */
export function AnalyticsBarChart({
  points,
  layout = "vertical",
  valueFormatter = formatCurrency,
}) {
  const data = (points ?? []).map((p) => ({
    ...p,
    shortLabel: truncateLabel(p.label),
  }));

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart
        data={data}
        layout={layout}
        margin={{ ...CHART_MARGIN, left: layout === "vertical" ? 8 : 0, bottom: layout === "horizontal" ? 48 : 0 }}
      >
        <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" horizontal={layout === "vertical"} vertical={layout === "horizontal"} />
        {layout === "vertical" ? (
          <>
            <XAxis type="number" hide />
            <YAxis
              type="category"
              dataKey="shortLabel"
              width={110}
              tick={{ fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
          </>
        ) : (
          <>
            <XAxis
              dataKey="shortLabel"
              tick={{ fontSize: 10 }}
              angle={-35}
              textAnchor="end"
              height={56}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tickFormatter={(v) => formatNumber(v, { notation: "compact" })}
              tick={{ fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              width={48}
            />
          </>
        )}
        <Tooltip
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0]?.payload;
            return (
              <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
                <p className="mb-1 font-medium">{row?.label}</p>
                <p>{valueFormatter(row?.value)}</p>
                {row?.count != null ? (
                  <p className="text-muted-foreground">{formatNumber(row.count)} records</p>
                ) : null}
              </div>
            );
          }}
        />
        <Bar dataKey="value" radius={[4, 4, 4, 4]} maxBarSize={layout === "vertical" ? 28 : 48}>
          {data.map((_, index) => (
            <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
