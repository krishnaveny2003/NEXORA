#!/bin/sh
# Run ETL; exit 0 on failure so dependent services can still start (empty KPIs until ETL succeeds).
set -u
if python3 -m extractor_loader.run_pipeline; then
  echo "ETL completed successfully."
  exit 0
fi
echo "WARN: ETL failed. Ensure the ERP stack is up on erp_erp_network, then run:"
echo "  docker compose --profile etl run --rm etl_runner"
exit 0
