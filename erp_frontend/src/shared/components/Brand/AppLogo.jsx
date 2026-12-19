import { Link } from "react-router-dom";
import { APP_NAME, LOGO_URL } from "@/shared/constants/brand";
import { cn } from "@/shared/utils/cn";

/** Width-based sizes for the wide Ethos wordmark (transparent PNG). */
const sizeClasses = {
  sidebar: "h-auto w-full max-w-[12.5rem]",
  md: "h-auto w-48 max-w-full",
  lg: "h-auto w-56 max-w-full sm:w-64",
  xl: "h-auto w-64 max-w-full sm:w-72",
};

/** Ethos brand logo image. */
export function AppLogo({ size = "md", className, alt = APP_NAME }) {
  return (
    <img
      src={LOGO_URL}
      alt={alt}
      className={cn("object-contain object-left", sizeClasses[size], className)}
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
