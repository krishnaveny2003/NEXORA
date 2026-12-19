/** Inventory lot lifecycle (matches inventory service InventoryStatus enum). */
export const INVENTORY_STATUSES = [
  { value: "quarantine", label: "Quarantine" },
  { value: "released", label: "Released" },
  { value: "in_use", label: "In use" },
  { value: "consumed", label: "Consumed" },
  { value: "expired", label: "Expired" },
  { value: "rejected", label: "Rejected" },
];
