# Continuation stop evidence — experimental

The scheduler retains the original 72-hour limit. A stop receipt records STOPPING before control deletion, and STOPPED only after trigger cleanup succeeds. Manual stop and row-limit stop cannot qualify for continuation. A new explicit trial invalidates earlier stop evidence. Failure to write advisory evidence does not prevent the original stop.

The review function requires a matching prior cycle, normal expiry, bounded handoff window, inactive reconciled scheduler, fresh independently verified health, archive readback and new empty log capacity. It always returns activationAuthorized=false and automaticRestartEnabled=false; it does not create triggers, rotate the log or verify an owner grant. A future approved execution layer must obtain independent evidence and a bounded fresh decision. The durable receipt is not a substitute for that decision, and production-root installation remains subject to the existing owner gate.
