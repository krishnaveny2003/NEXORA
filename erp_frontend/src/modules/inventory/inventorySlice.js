import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import {
  fetchInventory,
  fetchInventoryHistory,
} from "@/modules/inventory/services/inventoryService";

/** Load stock lots and movement history. */
export const loadInventoryData = createAsyncThunk(
  "inventory/loadAll",
  async (_, { rejectWithValue }) => {
    try {
      const [items, history] = await Promise.all([fetchInventory(), fetchInventoryHistory()]);
      return { items, history };
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = Array.isArray(detail)
        ? detail.map((d) => d.msg || JSON.stringify(d)).join("; ")
        : typeof detail === "string"
        ? detail
        : err.message || "Failed to load inventory";
      return rejectWithValue(msg);
    }
  }
);

const inventorySlice = createSlice({
  name: "inventory",
  initialState: { items: [], history: [], loading: false, error: null },
  reducers: {},
  extraReducers: (builder) => {
    const pending = (state) => {
      state.loading = true;
      state.error = null;
    };
    const rejected = (state, action) => {
      state.loading = false;
      state.error = action.payload;
    };
    const fulfilled = (state, action) => {
      state.loading = false;
      state.items = action.payload.items;
      state.history = action.payload.history;
    };

    builder
      .addCase(loadInventoryData.pending, pending)
      .addCase(loadInventoryData.fulfilled, fulfilled)
      .addCase(loadInventoryData.rejected, rejected);
  },
});

export default inventorySlice.reducer;
