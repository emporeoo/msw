# Owned shield lifecycle, bounded implementation

2026-10-22. Sol2-authored, pending independent review. Assignment 1 remains incomplete.

2026-10-23 extension: COMBINED_SHIELD_CONTRACT_SOL2.md permits represented single-amount
attribute/shield buffs; stacked combined and conditional consumers remain open. The
shield-only boundary below describes the earlier increment, not the current extension.

CONFIRMED source references are hash-gated in shield_source_sol2.json. The implementation
is a hand port, not execution of recovered client Python. Dedicated-server parity UNKNOWN.

Supported: explicitly owned, neutral-clock, shield-only buffs (with optional sfx), including
actual 1001512 and 1001112-1001115. Each stack has a distinct effect GUID; newest effects
absorb first. PHY/MGC shields precede ALL then SHUIJING. REAL skips typed shields;
NO_AGAINST is retained but not consumed by this pipeline. Ordinary refresh retains spent
value; amount growth adds effects and manual decrement removes the source list tail.

Residual shield values and attributes are removed on expiry, deletion or ordinary death.
Reserved buffs remain. Partial break adjusts amount; final break publishes ON_SHIELD_BREAK
before deletion. A break callback deleting another exhausted buff is handled using the
source's released-effect skip. Shield records accumulate absorption at index 3.

Raw scalar shields and modifier totals without owned effects remain refused. Registry
and attribute totals must agree within 1e-9 floating arithmetic bookkeeping tolerance.
This is not a native geometry contract or an adjustment to any accepted tolerance.
Opaque conditional check functions refuse before damage, rather than being ignored.
Combined shield/attribute buffs and general add hooks remain unported/refused. Shield/
notify-only amount callbacks are extended in SHIELD_AMOUNT_CALLBACK_CONTRACT_SOL2.md.
Cross-caster ownership is extended in CROSS_CASTER_CONTRACT_SOL2.md; scaled clocks remain open.

Creation evaluates the base, publishes ON_BEFORE_MAKE_SHEILD then ON_BEFORE_TAKE_SHIELD
with the same ratio list, reads the current enhancement product and adds callback ratios.
Callbacks run once per new effect, not on refresh. Exceptions retain the preceding buff
and timer, as source ordering requires. Deleting/replacing/changing the owning buff inside
creation refuses before an orphan effect is created. That extra refusal is a bounded
replacement-server error policy, not proven source reentry behavior. Invalid/negative
post-callback values also refuse; general callback recovery remains open.

Spell damage consumes regular shields before inherent resource shields, with lifesteal
using pre-shield damage. Existing hero basic and soldier attacks preview all numeric
targets without spending, then consume once. Tower addition damage remains after main
shield/inherent absorption, matching source extra_damage_list ordering. Fatal preflights
run before spending and repeat where callbacks can alter health. Arbitrary callback
effects are not transactional. Fully absorbed human hits send ABSORB combat text; partial
hits carry touch_shield in the existing damage frame. No new live cast is exposed.

Tests:27 shield cases and15 ownership cases. Current focused313/313 includes the
retained C selection with the explicit buff-refresh v3 successor. Full owned-shields-v1
passed1345/1344/N1; shield-callbacks-v1 passed1350/1349/N1. Current full
sol2-buff-ownership-v1 passed1365/1364/N1, with no other failures/errors/skips.
New-test development corrections: the combined modifier frame is NotifyCombineUnitMod;
the secondary-target fixture must return only secondaries, and use an unsupported raw
shield to exercise numeric preflight (patching secondary_targets bypasses its validation).
These corrected only newly authored tests, not historical assertions or acceptance data.

Open: conditional consumers, combined attribute/shield buffs, broader lifecycle hooks and real
hero consumers. Do not report the full shared shield system or C checkpoint complete.
