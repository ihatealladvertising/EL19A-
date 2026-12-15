# Retired Work-Order Readiness Dashboard

> **Not an operational control.** This generated dashboard is retained only as a historical artifact. Its READY/WAITING_DEPS calculations, lease display and scope-lock display are not used to assign work or block execution.

The sole live assignment source is `CONTROL/active_work_orders.md`. Workers follow their owned FIFO, check only genuine prerequisites, and continue independent work when a task is blocked. The integration gate in `CONTROL/INTEGRATION_STATUS.md` controls publication only.

See:
- `CONTROL/WORKER_PROTOCOL.md`
- `CONTROL/INTEGRATION_PROCEDURE.md`
- `CONTROL/EXCEPTION_PATH.md`
