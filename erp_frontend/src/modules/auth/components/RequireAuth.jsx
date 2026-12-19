import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { Navigate, useLocation } from "react-router-dom";
import { refreshSession } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { shouldRefreshToken } from "@/shared/utils/jwt";

/** Redirect to login when there is no session; refresh token when it is stale. */
export function RequireAuth({ children }) {
  const dispatch = useDispatch();
  const { isAuthenticated, token } = useAuth();
  const location = useLocation();

  useEffect(() => {
    if (token && shouldRefreshToken(token)) {
      dispatch(refreshSession());
    }
  }, [dispatch, token]);

  if (!isAuthenticated) {
    return <Navigate to="/login?session=expired" replace state={{ from: location }} />;
  }

  return children;
}
