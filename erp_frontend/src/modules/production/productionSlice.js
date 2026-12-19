import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import * as api from "@/modules/production/services/productionService";

export const loadProduction = createAsyncThunk("production/load", async (_, { rejectWithValue }) => {
  try {
    const [intermediary, finalProducts, waste] = await Promise.all([
      api.fetchIntermediary(),
      api.fetchFinalProducts(),
      api.fetchWaste(),
    ]);
    return { intermediary, finalProducts, waste };
  } catch (err) {
    return rejectWithValue(err.response?.data?.detail || "Failed to load production");
  }
});

const productionSlice = createSlice({
  name: "production",
  initialState: {
    intermediary: [],
    finalProducts: [],
    waste: [],
    loading: false,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(loadProduction.pending, (state) => {
        state.loading = true;
      })
      .addCase(loadProduction.fulfilled, (state, action) => {
        state.loading = false;
        Object.assign(state, action.payload);
      })
      .addCase(loadProduction.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      });
  },
});

export default productionSlice.reducer;
