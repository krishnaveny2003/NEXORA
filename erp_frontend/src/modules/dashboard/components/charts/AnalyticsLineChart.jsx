import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { CHART_COLORS, CHART_MARGIN } from "@/modules/dashboard/constants/chartTheme";
import { formatCurrency, formatNumber, formatPeriod } from "@/shared/utils/format";

function ChartTooltip({ active, payload, label, valueFormatter = formatCurrency }) {
  if (!active || !payload?.length) return null;

  return (
    <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
      <p className="mb-1 font-medium text-foreground">{formatPeriod(label)}</p>
      {payload.map((entry) => (
        <p key={entry.dataKey} style={{ color: entry.color }} className="capitalize">
          {entry.name}: {valueFormatter(entry.value)}
          {entry.payload?.count != null ? ` (${formatNumber(entry.payload.count)} ops)` : ""}
        </p>
      ))}
    </div>
  );
}

/** Single-series line chart for time series reports. */
export function AnalyticsLineChart({ points, valueKey = "value", valueFormatter = formatCurrency }) {
  const data = points ?? [];

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={data} margin={CHART_MARGIN}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" vertical={false} />
        <XAxis
          dataKey="period"
          tickFormatter={formatPeriod}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          tickFormatter={(v) => formatNumber(v, { notation: "compact", maximumFractionDigits: 1 })}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={56}
        />
        <Tooltip content={<ChartTooltip valueFormatter={valueFormatter} />} />
        <Line
          type="monotone"
          dataKey={valueKey}
          name="Value"
          stroke={CHART_COLORS[0]}
          strokeWidth={2.5}
          dot={{ r: 3, strokeWidth: 0 }}
          activeDot={{ r: 5 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Dual-axis business trend (sales vs purchase). */
export function BusinessTrendChart({ points }) {
  const data = points ?? [];

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={data} margin={CHART_MARGIN}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" vertical={false} />
        <XAxis
          dataKey="period"
          tickFormatter={formatPeriod}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          yAxisId="left"
          tickFormatter={(v) => formatNumber(v, { notation: "compact" })}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={56}
        />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0]?.payload;
            return (
              <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
                <p className="mb-1 font-medium">{formatPeriod(label)}</p>
                <p style={{ color: CHART_COLORS[0] }}>
                  Sales: {formatCurrency(row?.sales_revenue)} ({formatNumber(row?.sale_count)} sales)
                </p>
                <p style={{ color: CHART_COLORS[1] }}>
                  Purchases: {formatCurrency(row?.purchase_spend)} (
                  {formatNumber(row?.purchase_count)} orders)
                </p>
              </div>
            );
          }}
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Line
          yAxisId="left"
          type="monotone"
          dataKey="sales_revenue"
          name="Sales"
          stroke={CHART_COLORS[0]}
          strokeWidth={2.5}
          dot={false}
        />
        <Line
          yAxisId="left"
          type="monotone"
          dataKey="purchase_spend"
          name="Purchases"
          stroke={CHART_COLORS[1]}
          strokeWidth={2.5}
          dot={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Margin / P&L lite: revenue, spend, production cost, net margin. */
export function MarginTrendChart({ points }) {
  const data = points ?? [];

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={data} margin={CHART_MARGIN}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" vertical={false} />
        <XAxis
          dataKey="period"
          tickFormatter={formatPeriod}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          tickFormatter={(v) => formatNumber(v, { notation: "compact" })}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={56}
        />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0]?.payload;
            return (
              <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
                <p className="mb-1 font-medium">{formatPeriod(label)}</p>
                <p style={{ color: CHART_COLORS[0] }}>Sales: {formatCurrency(row?.sales_revenue)}</p>
                <p style={{ color: CHART_COLORS[1] }}>Purchases: {formatCurrency(row?.purchase_spend)}</p>
                <p style={{ color: CHART_COLORS[2] }}>
                  Production: {formatCurrency(row?.production_cost)}
                </p>
                <p style={{ color: CHART_COLORS[3] }} className="font-medium">
                  Left over: {formatCurrency(row?.margin)}
                  {row?.margin_pct != null ? ` (${row.margin_pct}% of sales)` : ""}
                </p>
              </div>
            );
          }}
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        <Line type="monotone" dataKey="sales_revenue" name="Sales" stroke={CHART_COLORS[0]} strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="purchase_spend" name="Purchases" stroke={CHART_COLORS[1]} strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="production_cost" name="Production" stroke={CHART_COLORS[2]} strokeWidth={2} dot={false} />
        <Line type="monotone" dataKey="margin" name="Left over" stroke={CHART_COLORS[3]} strokeWidth={2.5} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

/** Multi-series output trend (intermediary vs final). */
export function AnalyticsMultiLineChart({ series }) {
  const periodSet = new Set();
  (series ?? []).forEach((s) => s.points?.forEach((p) => periodSet.add(p.period)));
  const periods = [...periodSet].sort();

  const data = periods.map((period) => {
    const row = { period };
    (series ?? []).forEach((s) => {
      const point = s.points?.find((p) => p.period === period);
      row[s.name] = point?.value ?? 0;
    });
    return row;
  });

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={data} margin={CHART_MARGIN}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" vertical={false} />
        <XAxis
          dataKey="period"
          tickFormatter={formatPeriod}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          tickFormatter={(v) => formatNumber(v, { notation: "compact" })}
          tick={{ fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={40}
        />
        <Tooltip
          content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null;
            return (
              <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
                <p className="mb-1 font-medium">{formatPeriod(label)}</p>
                {payload.map((entry) => (
                  <p key={entry.dataKey} style={{ color: entry.color }} className="capitalize">
                    {entry.name}: {formatNumber(entry.value)}
                  </p>
                ))}
              </div>
            );
          }}
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        {(series ?? []).map((s, index) => (
          <Line
            key={s.name}
            type="monotone"
            dataKey={s.name}
            name={s.name}
            stroke={CHART_COLORS[index % CHART_COLORS.length]}
            strokeWidth={2.5}
            dot={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
