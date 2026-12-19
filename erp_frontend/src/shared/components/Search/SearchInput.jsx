import { Input } from "@/shared/components/ui/input";
import { Button } from "@/shared/components/ui/button";
import { Loader2, Search, X } from "lucide-react";

/** Search field with icon, loading spinner, and clear action. */
export function SearchInput({
  value,
  onChange,
  onClear,
  placeholder = "Search…",
  loading = false,
  className = "",
}) {
  return (
    <div className={`relative flex min-w-[200px] flex-1 items-center gap-2 ${className}`}>
      <div className="relative min-w-0 flex-1">
        <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          className="pl-8 pr-8"
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          aria-label={placeholder}
        />
        {loading && (
          <Loader2 className="absolute right-2.5 top-2.5 h-4 w-4 animate-spin text-muted-foreground" />
        )}
        {!loading && value && onClear && (
          <button
            type="button"
            onClick={onClear}
            className="absolute right-2 top-2 rounded-sm p-0.5 text-muted-foreground hover:text-foreground"
            aria-label="Clear search"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
      {value && onClear && (
        <Button type="button" variant="outline" size="sm" onClick={onClear}>
          Clear
        </Button>
      )}
    </div>
  );
}
