import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import { GRANULARITY_OPTIONS } from "@/modules/dashboard/constants/chartTheme";

/** Time bucket selector for trend charts. */
export function GranularitySelect({ value, onChange, className }) {
  return (
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger className={className ?? "h-8 w-[130px] text-xs"}>
        <SelectValue placeholder="Period" />
      </SelectTrigger>
      <SelectContent>
        {GRANULARITY_OPTIONS.map((option) => (
          <SelectItem key={option.value} value={option.value}>
            {option.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
