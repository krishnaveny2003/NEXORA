import { useSelector } from "react-redux";
import { getModuleAccess } from "@/modules/auth/permissions";

/** Current user and module access flags from Redux. */
export function useAuth() {
  const { user, token, loading, error } = useSelector((state) => state.auth);
  const access = getModuleAccess(user);

  return {
    user,
    token,
    loading,
    error,
    isAuthenticated: Boolean(token && user),
    access,
  };
}
