import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { clearError, register } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { AuthLayout } from "@/shared/layouts/AuthLayout";
import { Button } from "@/shared/components/ui/button";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import {
  REGISTRATION_DEPARTMENTS,
  REGISTRATION_ROLES,
} from "@/shared/constants/departments";

/** Sign-up form */
export function RegisterPage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { loading, error } = useAuth();
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    username: "",
    password: "",
    department: "purchasing",
    role: "employee",
  });

  function updateField(field) {
    return (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const { role, ...details } = form;
    const payload = form.department === "admin" ? details : { ...details, role };
    const result = await dispatch(register(payload));
    if (register.fulfilled.match(result)) {
      navigate("/dashboard", { replace: true });
    }
  }

  useEffect(() => () => dispatch(clearError()), [dispatch]);

  return (
    <AuthLayout>
      <Card className="w-full max-w-lg">
        <CardHeader className="items-center text-center">
          <CardTitle className="text-2xl font-bold tracking-tight text-primary sm:text-3xl">
            {t("auth.createAccount")}
          </CardTitle>
          <CardDescription>{t("auth.createHint")}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
            <FormField label={t("auth.firstName")} id="first_name" value={form.first_name} onChange={updateField("first_name")} required />
            <FormField label={t("auth.lastName")} id="last_name" value={form.last_name} onChange={updateField("last_name")} required />
            <div className="sm:col-span-2">
              <FormField label={t("auth.email")} id="email" type="email" value={form.email} onChange={updateField("email")} required />
            </div>
            <div className="sm:col-span-2">
              <FormField label={t("auth.username")} id="username" value={form.username} onChange={updateField("username")} required />
            </div>
            <div className="sm:col-span-2">
              <FormField label={t("auth.password")} id="password" type="password" value={form.password} onChange={updateField("password")} required />
            </div>
            <SelectField
              label={t("auth.department")}
              value={form.department}
              onValueChange={(v) => setForm((prev) => ({ ...prev, department: v }))}
              options={REGISTRATION_DEPARTMENTS}
            />
            {form.department !== "admin" && (
              <SelectField
                label={t("auth.role")}
                value={form.role}
                onValueChange={(v) => setForm((prev) => ({ ...prev, role: v }))}
                options={REGISTRATION_ROLES}
              />
            )}
            {error && (
              <Alert variant="destructive" className="sm:col-span-2">
                <AlertDescription>{String(error)}</AlertDescription>
              </Alert>
            )}
            <div className="sm:col-span-2">
              <Button type="submit" className="w-full" disabled={loading}>
                {loading ? t("common.loading") : t("auth.createAccount")}
              </Button>
            </div>
          </form>
          <p className="mt-4 text-center text-sm text-muted-foreground">
            {t("auth.haveAccount")}{" "}
            <Link to="/login" className="text-primary underline">
              {t("auth.signInLink")}
            </Link>
          </p>
        </CardContent>
      </Card>
    </AuthLayout>
  );
}
