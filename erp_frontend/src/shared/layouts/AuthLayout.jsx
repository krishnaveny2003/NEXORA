import { AppLogoLink } from "@/shared/components/Brand/AppLogo";

/** Centered layout for login / register with brand header. */
export function AuthLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-soft-white p-4">
      <div className="mb-6 flex w-full max-w-lg justify-center px-4">
        <AppLogoLink to="/login" size="xl" className="justify-center [&_img]:mx-auto [&_img]:object-center" />
      </div>
      {children}
    </div>
  );
}
