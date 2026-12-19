import { useAuth } from "@/modules/auth/hooks/useAuth";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { useTranslation } from "react-i18next";

/**
 * Block rendering when the signed-in user lacks module access (RBAC).
 * @param {{ flag: 'purchase' | 'inventory' | 'production' | 'sales', children: import('react').ReactNode }} props
 */
export function RequireModuleAccess({ flag, children }) {
  const { t } = useTranslation();
  const { access } = useAuth();

  if (!access[flag]) {
    return (
      <Alert variant="destructive">
        <AlertTitle>{t("common.accessDeniedTitle")}</AlertTitle>
        <AlertDescription>{t("common.accessDeniedBody")}</AlertDescription>
      </Alert>
    );
  }

  return children;
}
