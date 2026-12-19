import { useState } from "react";
import { useDispatch } from "react-redux";
import { useTranslation } from "react-i18next";
import { clearError, updateProfilePassword } from "@/modules/auth/authSlice";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";

/** Change password for the signed-in user. */
export function ChangePasswordForm({ loading, error }) {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const [form, setForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [localError, setLocalError] = useState(null);
  const [success, setSuccess] = useState(false);

  function updateField(field) {
    return (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  /** Validate and submit password change. */
  async function handleSubmit(e) {
    e.preventDefault();
    setLocalError(null);
    setSuccess(false);
    dispatch(clearError());

    if (form.new_password.length < 8) {
      setLocalError("New password must be at least 8 characters.");
      return;
    }
    if (form.new_password !== form.confirm_password) {
      setLocalError("New passwords do not match.");
      return;
    }

    const result = await dispatch(
      updateProfilePassword({
        current_password: form.current_password,
        new_password: form.new_password,
      })
    );

    if (updateProfilePassword.fulfilled.match(result)) {
      setForm({ current_password: "", new_password: "", confirm_password: "" });
      setSuccess(true);
    }
  }

  const displayError = localError || error;

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("profile.passwordTitle")}</CardTitle>
        <CardDescription>{t("profile.passwordHint")}</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <FormField
            label={t("profile.currentPassword")}
            id="current_password"
            type="password"
            value={form.current_password}
            onChange={updateField("current_password")}
            required
          />
          <FormField
            label={t("profile.newPassword")}
            id="new_password"
            type="password"
            value={form.new_password}
            onChange={updateField("new_password")}
            required
          />
          <FormField
            label={t("profile.confirmPassword")}
            id="confirm_password"
            type="password"
            value={form.confirm_password}
            onChange={updateField("confirm_password")}
            required
          />
          {displayError && (
            <Alert variant="destructive">
              <AlertDescription>{String(displayError)}</AlertDescription>
            </Alert>
          )}
          {success && (
            <Alert>
              <AlertDescription>{t("common.save")}</AlertDescription>
            </Alert>
          )}
          <Button type="submit" disabled={loading}>
            {loading ? t("common.saving") : t("profile.passwordTitle")}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
