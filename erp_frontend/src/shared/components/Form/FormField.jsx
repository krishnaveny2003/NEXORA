import { Label } from "@/shared/components/ui/label";
import { Input } from "@/shared/components/ui/input";

/** shadcn Label + Input field */
export function FormField({ label, id, type = "text", value, onChange, required, placeholder, disabled, readOnly }) {
  return (
    <div className="grid gap-2">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        type={type}
        value={value}
        onChange={onChange}
        required={required}
        placeholder={placeholder}
        disabled={disabled}
        readOnly={readOnly}
      />
    </div>
  );
}
