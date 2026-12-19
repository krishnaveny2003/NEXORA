import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from "recharts";
import { CHART_COLORS } from "@/modules/dashboard/constants/chartTheme";
import { formatCurrency, formatNumber } from "@/shared/utils/format";

/** Donut chart for categorical breakdowns. */
export function AnalyticsPieChart({ points, valueFormatter = formatCurrency }) {
  const data = (points ?? []).map((p) => ({
    name: p.label,
    value: p.value,
    count: p.count,
  }));

  return (
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie
          data={data}
          dataKey="value"
          nameKey="name"
          cx="50%"
          cy="50%"
          innerRadius="58%"
          outerRadius="82%"
          paddingAngle={2}
          strokeWidth={2}
          stroke="hsl(var(--background))"
        >
          {data.map((_, index) => (
            <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
          ))}
        </Pie>
        <Tooltip
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const row = payload[0]?.payload;
            return (
              <div className="rounded-lg border bg-background/95 px-3 py-2 text-xs shadow-md backdrop-blur">
                <p className="mb-1 font-medium capitalize">{row?.name}</p>
                <p>{valueFormatter(row?.value)}</p>
                {row?.count != null ? (
                  <p className="text-muted-foreground">{formatNumber(row.count)} records</p>
                ) : null}
              </div>
            );
          }}
        />
        <Legend
          layout="vertical"
          align="right"
          verticalAlign="middle"
          wrapperStyle={{ fontSize: 11, paddingLeft: 8 }}
          formatter={(value) => (
            <span className="capitalize text-foreground">{String(value).slice(0, 20)}</span>
          )}
        />
      </PieChart>
    </ResponsiveContainer>
  );
}
