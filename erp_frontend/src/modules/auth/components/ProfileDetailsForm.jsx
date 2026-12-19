import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { useTranslation } from "react-i18next";
import { clearError, updateProfileName, updateProfileUsername } from "@/modules/auth/authSlice";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Separator } from "@/shared/components/ui/separator";

/** Edit name and username; email, department, and role are read-only. */
export function ProfileDetailsForm({ user, loading, error }) {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const [nameForm, setNameForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
  });
  const [username, setUsername] = useState(user?.username || "");
  const [success, setSuccess] = useState(null);

  useEffect(() => {
    setNameForm({
      first_name: user?.first_name || "",
      last_name: user?.last_name || "",
    });
    setUsername(user?.username || "");
  }, [user]);

  /** Save first and last name. */
  async function handleSaveName(e) {
    e.preventDefault();
    setSuccess(null);
    dispatch(clearError());
    const result = await dispatch(
      updateProfileName({
        first_name: nameForm.first_name.trim(),
        last_name: nameForm.last_name.trim(),
      })
    );
    if (updateProfileName.fulfilled.match(result)) {
      setSuccess("Name updated.");
    }
  }

  /** Save username. */
  async function handleSaveUsername(e) {
    e.preventDefault();
    setSuccess(null);
    dispatch(clearError());
    const result = await dispatch(updateProfileUsername({ username: username.trim() }));
    if (updateProfileUsername.fulfilled.match(result)) {
      setSuccess("Username updated.");
    }
  }

  if (!user) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("profile.accountDetails")}</CardTitle>
        <CardDescription>{t("profile.accountHint")}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="grid gap-2 text-sm">
          <p>
            <span className="text-muted-foreground">Email: </span>
            <span className="font-medium">{user.email}</span>
          </p>
          <div className="flex flex-wrap gap-2">
            <Badge variant="secondary" className="capitalize">
              {user.department}
            </Badge>
            <Badge variant="outline" className="capitalize">
              {user.role}
            </Badge>
          </div>
        </div>

        <Separator />

        <form onSubmit={handleSaveName} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField
              label="First name"
              id="profile_first_name"
              value={nameForm.first_name}
              onChange={(e) => setNameForm((p) => ({ ...p, first_name: e.target.value }))}
              required
            />
            <FormField
              label="Last name"
              id="profile_last_name"
              value={nameForm.last_name}
              onChange={(e) => setNameForm((p) => ({ ...p, last_name: e.target.value }))}
              required
            />
          </div>
          <Button type="submit" disabled={loading}>
            {loading ? "Saving..." : "Save name"}
          </Button>
        </form>

        <Separator />

        <form onSubmit={handleSaveUsername} className="space-y-4">
          <FormField
            label="Username"
            id="profile_username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
          <Button type="submit" variant="secondary" disabled={loading}>
            {loading ? "Saving..." : "Save username"}
          </Button>
        </form>

        {error && (
          <Alert variant="destructive">
            <AlertDescription>{String(error)}</AlertDescription>
          </Alert>
        )}
        {success && (
          <Alert>
            <AlertDescription>{success}</AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  );
}
