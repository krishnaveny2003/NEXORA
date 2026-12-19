import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { refreshSession } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { shouldRefreshToken } from "@/shared/utils/jwt";

/** Refresh JWT on load when expired or expiring soon. */
export function SessionBootstrap() {
  const dispatch = useDispatch();
  const { token } = useAuth();

  useEffect(() => {
    if (!token || !shouldRefreshToken(token)) {
      return;
    }
    dispatch(refreshSession());
  }, [dispatch, token]);

  return null;
}
