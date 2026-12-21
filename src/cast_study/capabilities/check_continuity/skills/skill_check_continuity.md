Pass PLAN (plan-cast file or attributed equivalent), SOURCE (same text), PRODUCTION (JSON). Read-only. Returns state and plate counts and findings to consider. Check findings even on success. No visual inference.

Required strings are plan_sha256, branch, treatment, purpose, recipient and direction. Add optional states in event order, each with role (cast key), history, event, item, feature, entry, exit. Use stable lowercase identifiers for history, item and feature. Entry and exit are exact strings or null for unknown. Use change to explain an event and bridge for changes between events. Histories are independent. Item IDs persist across holders. Use distinct IDs for separate objects.

Optional plates each require role, file (relative PNG under the production folder), sha256, aspect, origin and limits. A caller's observation is optional. Changed files, broken references or unknown roles fail. See assemble-book for a portable review.
