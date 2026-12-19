import { useTranslation } from "react-i18next";
import { LOCALES } from "@/i18n";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import { cn } from "@/shared/utils/cn";

/** Compact language switcher (EN / FR / AR). */
export function LanguageSwitcher({ className, compact = false }) {
  const { i18n, t } = useTranslation();
  const current = i18n.resolvedLanguage || i18n.language || "en";

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      {!compact ? (
        <span className="text-xs font-medium text-muted-foreground">{t("language.label")}</span>
      ) : null}
      <Select value={current} onValueChange={(code) => i18n.changeLanguage(code)}>
        <SelectTrigger
          className={cn("h-9 w-full", compact && "h-8 text-xs")}
          aria-label={t("language.label")}
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {LOCALES.map((locale) => (
            <SelectItem key={locale.code} value={locale.code}>
              {locale.native}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
