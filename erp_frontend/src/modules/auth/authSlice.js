import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { TOKEN_KEY, USER_KEY } from "@/shared/constants/api";
import * as authService from "@/modules/auth/services/authService";
import * as profileService from "@/modules/auth/services/profileService";

const storedUser = localStorage.getItem(USER_KEY);
const initialUser = storedUser ? JSON.parse(storedUser) : null;

/** Persist session after sign-in or sign-up. */
export const login = createAsyncThunk("auth/login", async (credentials, { rejectWithValue }) => {
  try {
    return await authService.signIn(credentials);
  } catch (err) {
    return rejectWithValue(err.response?.data?.detail || "Sign in failed");
  }
});

export const register = createAsyncThunk("auth/register", async (payload, { rejectWithValue }) => {
  try {
    return await authService.signUp(payload);
  } catch (err) {
    return rejectWithValue(err.response?.data?.detail || "Sign up failed");
  }
});

/** Renew access token using stored JWT (works when token is expired but still signed). */
export const refreshSession = createAsyncThunk("auth/refresh", async (_, { rejectWithValue }) => {
  try {
    return await authService.refreshToken();
  } catch (err) {
    const detail = err.response?.data?.detail;
    return rejectWithValue(detail || "Session expired — please sign in again");
  }
});

/** Load latest profile from auth service. */
export const fetchProfile = createAsyncThunk(
  "auth/fetchProfile",
  async (username, { rejectWithValue }) => {
    try {
      return await profileService.fetchProfileByUsername(username);
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || "Failed to load profile");
    }
  }
);

/** Update display name. */
export const updateProfileName = createAsyncThunk(
  "auth/updateProfileName",
  async (payload, { rejectWithValue }) => {
    try {
      return await profileService.changeName(payload);
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || "Failed to update name");
    }
  }
);

/** Update username. */
export const updateProfileUsername = createAsyncThunk(
  "auth/updateProfileUsername",
  async (payload, { rejectWithValue }) => {
    try {
      return await profileService.changeUsername(payload);
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || "Failed to update username");
    }
  }
);

/** Change password for the signed-in user. */
export const updateProfilePassword = createAsyncThunk(
  "auth/updateProfilePassword",
  async (payload, { rejectWithValue }) => {
    try {
      await profileService.changePassword(payload);
      return null;
    } catch (err) {
      return rejectWithValue(err.response?.data?.detail || "Failed to change password");
    }
  }
);

const authSlice = createSlice({
  name: "auth",
  initialState: {
    user: initialUser,
    token: localStorage.getItem(TOKEN_KEY),
    loading: false,
    error: null,
  },
  reducers: {
    logout(state) {
      state.user = null;
      state.token = null;
      state.error = null;
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    },
    clearError(state) {
      state.error = null;
    },
    /** Sync user in state and localStorage after profile edits. */
    setUser(state, action) {
      state.user = action.payload;
      localStorage.setItem(USER_KEY, JSON.stringify(action.payload));
    },
  },
  extraReducers: (builder) => {
    const handleUserUpdated = (state, action) => {
      state.loading = false;
      state.user = action.payload;
      localStorage.setItem(USER_KEY, JSON.stringify(action.payload));
    };

    const handleAuthFulfilled = (state, action) => {
      state.loading = false;
      state.token = action.payload.access_token;
      state.user = action.payload.user;
      localStorage.setItem(TOKEN_KEY, action.payload.access_token);
      localStorage.setItem(USER_KEY, JSON.stringify(action.payload.user));
    };

    builder
      .addCase(login.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(login.fulfilled, handleAuthFulfilled)
      .addCase(login.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(register.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(register.fulfilled, handleAuthFulfilled)
      .addCase(register.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(refreshSession.fulfilled, handleAuthFulfilled)
      .addCase(refreshSession.rejected, (state) => {
        state.user = null;
        state.token = null;
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
      })
      .addCase(fetchProfile.fulfilled, (state, action) => {
        state.user = action.payload;
        localStorage.setItem(USER_KEY, JSON.stringify(action.payload));
      })
      .addCase(fetchProfile.rejected, (state, action) => {
        state.error = action.payload;
      })
      .addCase(updateProfileName.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(updateProfileName.fulfilled, handleUserUpdated)
      .addCase(updateProfileName.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(updateProfileUsername.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(updateProfileUsername.fulfilled, handleUserUpdated)
      .addCase(updateProfileUsername.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(updateProfilePassword.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(updateProfilePassword.fulfilled, (state) => {
        state.loading = false;
      })
      .addCase(updateProfilePassword.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      });
  },
});

export const { logout, clearError, setUser } = authSlice.actions;
export default authSlice.reducer;
