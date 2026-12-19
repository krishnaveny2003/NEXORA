import { Badge } from "@/shared/components/ui/badge";

/**
 * Consistent page title row for operational modules.
 * @param {object} props
 * @param {string} props.title
 * @param {string} [props.subtitle]
 * @param {React.ReactNode} [props.badges]
 * @param {React.ReactNode} [props.actions]
 */
export function ModulePageHeader({ title, subtitle, badges, actions }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border/60 pb-5">
      <div className="max-w-2xl space-y-1.5">
        <h1 className="text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">{title}</h1>
        {subtitle ? (
          <p className="text-sm leading-relaxed text-muted-foreground sm:text-base">{subtitle}</p>
        ) : null}
        {badges ? <div className="flex flex-wrap gap-2 pt-1">{badges}</div> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  );
}

/** Department / role / access chips used on module pages. */
export function ModuleAccessBadges({ department, role, readOnly, readOnlyLabel = "View only" }) {
  return (
    <>
      {department ? (
        <Badge variant="secondary" className="capitalize">
          {department}
        </Badge>
      ) : null}
      {role ? (
        <Badge variant="outline" className="capitalize">
          {role}
        </Badge>
      ) : null}
      {readOnly ? <Badge variant="outline">{readOnlyLabel}</Badge> : null}
    </>
  );
}
