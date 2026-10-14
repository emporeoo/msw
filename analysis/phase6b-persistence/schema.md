# Persisted data

See [design checkpoint](checkpoints/02-database-design.md) for field classification.

| Table | Columns |
| --- | --- |
| accounts | id integer identity PK, guest_hash unique 32-byte bytea, created_at timestamptz |
| players | id integer identity PK, account_id unique FK, region integer=4, profile jsonb, created_at/updated_at timestamptz |
| schema_migrations | version text PK, sha256 text, applied_at timestamptz |

Wire aid is accounts.id, accessed through players.account_id. Wire role_guid is
players.id. Both are persisted identities allocated by SQL sequences, start=2,
positive signed 32-bit range. Failed transactions may leave harmless sequence
gaps; allocation never guesses/reuses IDs. Account label is msw-guest-<account PK>.

Exact initial profile JSONB:

```json
{
  "base_comp": {"login_entry": 950104, "hall_stub": 0, "name": "", "level": 1},
  "hero_comp": {}, "combat_comp": {}, "rank_comp": {}, "display_comp": {}
}
```

The player builder loads this JSONB and inserts account/aid/role_guid/region from
its database row, plus current server milliseconds and existing LOAD_PLAYER=2.
The latter two are session metadata. Name remains empty and level 1; zero
currencies/default display/tutorial behavior remain original client defaults.
No currencies, heroes, inventory, ranked data or progression grants are stored.

save_profile is the narrow repository save boundary, with audited component and
field validation. The current hall does not mutate profile data, so no speculative
logout/change-RPC handler is added. Automated real-DB tests exercise save/reload.
