import { Inbox } from "lucide-react";
import { useTranslation } from "react-i18next";

const DEFAULT_FALLBACK_KEY = "common.emptyDefault";

/**
 * Friendly empty state for tables, charts, and panel lists.
 * @param {object} props
 * @param {string} [props.title]
 * @param {string} [props.message]
 * @param {string} [props.fallback]
 */
export function EmptyDataNotice({ title, message, fallback }) {
  const { t } = useTranslation();
  const resolvedTitle = title || t("common.nothingHere");
  const fallbackText = fallback || t(DEFAULT_FALLBACK_KEY);
  const safeMessage =
    message && !/etl|warehouse|pipeline|sql/i.test(message) ? message : fallbackText;

  return (
    <div className="flex flex-col items-center justify-center gap-2 rounded-lg border border-dashed bg-muted/30 px-4 py-10 text-center">
      <Inbox className="h-8 w-8 text-muted-foreground/60" aria-hidden />
      <p className="text-sm font-medium text-foreground">{resolvedTitle}</p>
      <p className="max-w-sm text-sm leading-relaxed text-muted-foreground">{safeMessage}</p>
    </div>
  );
}
