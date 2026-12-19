import { AppLogoLink } from "@/shared/components/Brand/AppLogo";
import { LanguageSwitcher } from "@/shared/components/Language/LanguageSwitcher";

/** Centered layout for login / register with brand header. */
export function AuthLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-b from-muted/40 via-background to-muted/20 p-4">
      <div className="mb-6 flex w-full max-w-md flex-col items-center gap-4 px-4">
        <AppLogoLink to="/login" size="xl" className="justify-center [&_img]:mx-auto [&_img]:object-center" />
        <LanguageSwitcher className="w-40" compact />
      </div>
      {children}
    </div>
  );
}
