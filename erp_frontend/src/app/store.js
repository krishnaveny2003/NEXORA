import { configureStore } from "@reduxjs/toolkit";
import authReducer from "@/modules/auth/authSlice";
import purchaseReducer from "@/modules/purchase/purchaseSlice";
import inventoryReducer from "@/modules/inventory/inventorySlice";
import productionReducer from "@/modules/production/productionSlice";
import salesReducer from "@/modules/sales/salesSlice";
import { setupApiInterceptors } from "@/shared/services/apiInterceptors";

/** Redux store for ERP modules */
export const store = configureStore({
  reducer: {
    auth: authReducer,
    purchase: purchaseReducer,
    inventory: inventoryReducer,
    production: productionReducer,
    sales: salesReducer,
  },
});

setupApiInterceptors(() => store);
