import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { clearError, login } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { AuthLayout } from "@/shared/layouts/AuthLayout";
import { Button } from "@/shared/components/ui/button";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";

/** Sign-in form */
export function LoginPage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const sessionExpired = searchParams.get("session") === "expired";
  const { isAuthenticated, loading, error } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  useEffect(() => {
    if (isAuthenticated) {
      navigate("/dashboard", { replace: true });
    }
  }, [isAuthenticated, navigate]);

  async function handleSubmit(e) {
    e.preventDefault();
    const result = await dispatch(login({ username, password }));
    if (login.fulfilled.match(result)) {
      navigate("/dashboard", { replace: true });
    }
  }

  useEffect(() => () => dispatch(clearError()), [dispatch]);

  return (
    <AuthLayout>
      <Card className="w-full max-w-md">
        <CardHeader className="items-center text-center">
          <CardTitle className="w-full text-center text-3xl font-extrabold tracking-tight text-primary sm:text-4xl">
            {t("auth.signIn")}
          </CardTitle>
          <CardDescription>{t("auth.signInHint")}</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <FormField
              label={t("auth.usernameOrEmail")}
              id="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
            <FormField
              label={t("auth.password")}
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            {sessionExpired && !error && (
              <Alert>
                <AlertDescription>{t("auth.sessionExpired")}</AlertDescription>
              </Alert>
            )}
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{String(error)}</AlertDescription>
              </Alert>
            )}
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? t("common.loading") : t("auth.signIn")}
            </Button>
          </form>
          <p className="mt-4 text-center text-sm text-muted-foreground">
            {t("auth.noAccount")}{" "}
            <Link to="/register" className="text-primary underline">
              {t("auth.createOne")}
            </Link>
          </p>
        </CardContent>
      </Card>
    </AuthLayout>
  );
}
