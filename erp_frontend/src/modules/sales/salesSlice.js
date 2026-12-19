import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import * as api from "@/modules/sales/services/salesService";

export const loadSales = createAsyncThunk("sales/load", async (_, { rejectWithValue }) => {
  try {
    const [products, sales, info] = await Promise.all([
      api.fetchProducts(),
      api.fetchSales(),
      api.fetchSalesInfo(),
    ]);
    return { products, sales, info };
  } catch (err) {
    return rejectWithValue(err.response?.data?.detail || "Failed to load sales");
  }
});

const salesSlice = createSlice({
  name: "sales",
  initialState: { products: [], sales: [], info: null, loading: false, error: null },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(loadSales.pending, (state) => {
        state.loading = true;
      })
      .addCase(loadSales.fulfilled, (state, action) => {
        state.loading = false;
        state.products = action.payload.products;
        state.sales = action.payload.sales;
        state.info = action.payload.info;
      })
      .addCase(loadSales.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      });
  },
});

export default salesSlice.reducer;
