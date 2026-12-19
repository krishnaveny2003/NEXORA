import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import * as api from "@/modules/purchase/services/purchaseService";

export const loadRawMaterialsOnly = createAsyncThunk(
  "purchase/loadMaterials",
  async (_, { rejectWithValue }) => {
    try {
      const rawMaterials = await api.fetchRawMaterials();
      return { rawMaterials, providers: [], purchasers: [], purchases: [] };
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d) => d.msg).join("; ")
        : detail || err.message;
      return rejectWithValue(msg || "Failed to load raw materials");
    }
  }
);

export const loadPurchaseData = createAsyncThunk(
  "purchase/loadAll",
  async (_, { rejectWithValue }) => {
    try {
      const [rawMaterials, providers, purchasers, purchases] = await Promise.all([
        api.fetchRawMaterials(),
        api.fetchProviders(),
        api.fetchPurchasers(),
        api.fetchPurchases(),
      ]);
      return { rawMaterials, providers, purchasers, purchases };
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d) => d.msg).join("; ")
        : detail || err.message;
      return rejectWithValue(msg || "Failed to load purchase data");
    }
  }
);

const purchaseSlice = createSlice({
  name: "purchase",
  initialState: {
    rawMaterials: [],
    providers: [],
    purchasers: [],
    purchases: [],
    loading: false,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(loadPurchaseData.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(loadPurchaseData.fulfilled, (state, action) => {
        state.loading = false;
        state.rawMaterials = action.payload.rawMaterials;
        state.providers = action.payload.providers;
        state.purchasers = action.payload.purchasers;
        state.purchases = action.payload.purchases;
      })
      .addCase(loadPurchaseData.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(loadRawMaterialsOnly.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(loadRawMaterialsOnly.fulfilled, (state, action) => {
        state.loading = false;
        state.rawMaterials = action.payload.rawMaterials;
        state.providers = [];
        state.purchasers = [];
        state.purchases = [];
      })
      .addCase(loadRawMaterialsOnly.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      });
  },
});

export default purchaseSlice.reducer;
