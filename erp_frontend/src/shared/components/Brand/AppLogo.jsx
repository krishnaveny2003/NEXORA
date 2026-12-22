import { Link } from "react-router-dom";
import { APP_NAME, LOGO_ICON_URL, LOGO_URL } from "@/shared/constants/brand";
import { cn } from "@/shared/utils/cn";

/** Width-based sizes for the NEXORA wordmark. */
const sizeClasses = {
  sidebar: "h-full w-full",
  md: "h-auto w-56 max-w-full",
  lg: "h-auto w-64 max-w-full sm:w-72",
  xl: "h-auto w-80 max-w-full sm:w-[25rem]",
};

/** NEXORA brand logo image. */
export function AppLogo({ size = "md", className, alt = APP_NAME }) {
  return (
    <span className={cn("inline-flex flex-col", sizeClasses[size], className)}>
      <img
        src={LOGO_URL}
        alt={alt}
        className={cn(
          "object-contain",
          size === "sidebar" ? "h-full w-full" : "h-auto w-full"
        )}
        decoding="async"
      />
    </span>
  );
}

/** Compact NEXORA shield mark for headers and small navigation surfaces. */
export function AppLogoMark({ className, alt = APP_NAME }) {
  return (
    <img
      src={LOGO_ICON_URL}
      alt={alt}
      className={cn("h-9 w-9 shrink-0 object-contain", className)}
      decoding="async"
    />
  );
}

/** Logo linking to the dashboard (or home when signed in). */
export function AppLogoLink({ to = "/", size = "md", className }) {
  return (
    <Link
      to={to}
      className={cn("inline-flex w-full max-w-full shrink-0", className)}
      aria-label={APP_NAME}
    >
      <AppLogo size={size} className="w-full" />
    </Link>
  );
}
