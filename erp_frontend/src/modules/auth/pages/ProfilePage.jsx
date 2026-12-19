import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { useTranslation } from "react-i18next";
import { ChangePasswordForm } from "@/modules/auth/components/ChangePasswordForm";
import { ProfileAvatar } from "@/modules/auth/components/ProfileAvatar";
import { ProfileDetailsForm } from "@/modules/auth/components/ProfileDetailsForm";
import { clearError, fetchProfile } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { Loader } from "@/shared/components/Loader/Loader";
import { ModulePageHeader } from "@/shared/components/Page/ModulePageHeader";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";

/** User profile: view info, photo, name/username, and password. */
export function ProfilePage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, loading, error } = useAuth();

  useEffect(() => {
    if (user?.username) {
      dispatch(fetchProfile(user.username));
    }
    return () => dispatch(clearError());
  }, [dispatch, user?.username]);

  if (!user) {
    return <Loader label={t("common.loading")} />;
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <ModulePageHeader title={t("profile.title")} subtitle={t("profile.subtitle")} />

      <div className="grid gap-6 lg:grid-cols-[240px_1fr]">
        <Card className="border-border/80 shadow-none">
          <CardHeader className="text-center">
            <CardTitle className="text-lg">{t("profile.photo")}</CardTitle>
            <CardDescription>{t("profile.photoHint")}</CardDescription>
          </CardHeader>
          <CardContent>
            <ProfileAvatar user={user} />
          </CardContent>
        </Card>

        <div className="space-y-6">
          <ProfileDetailsForm user={user} loading={loading} error={error} />
          <ChangePasswordForm loading={loading} error={error} />
        </div>
      </div>
    </div>
  );
}
