# Source animation clock and break cooldown reentry

2026-10-23. Sol2-authored, pending independent review. No new native or live proof.

CONFIRMED recovered-source contracts are fingerprinted in animation_source_sol2.json.
Main and NORMAL-parallel controls follow anim_comp/AnimTimeControl; SWITCH selects main,
FAST has no control. Playback uses the source animation length/events. Explicit event
registration replaces callbacks for matching event names, preserves repeated events and
sorts by trigger time. Zero-time events do not trigger from initial zero. Events use the
source raw callback signature (par, saved arguments); coroutine/action wrapper dispatch
is still separate open work.

Time follows movement-clock delta when real_time is truthy, otherwise the supplied delta.
The source rate/range-rate/scale arithmetic, integer truncation and forced one-millisecond
advance on an unchanged time are retained, including at zero rate. Main updates before
parallel. A parallel animation started by a main event is visited in that frame. Project
unit iteration is sorted by GUID, an INFERRED ordering rather than source set-order parity.
No geometry is evaluated and no animation/native trajectory tolerance is approved here.

Event callback exceptions log and later events continue, as ExecuteCallback does. Play
reentry releases old event callbacks; natural/early stop passes zero/elapsed time to the
stop callback and then releases events. General stop-callback/coroutine recovery remains
open. Invalid active clock/owner/rate inputs refuse. An idle service imposes no animation
clock invariant on unrelated buff-only fixture time; the initial regression and unchanged
historical test are recorded in development-animation-empty-clock-v1.json.

Recall binds its source return animation without default animation-end dispatch, matching
end_with_anim=False. End/interruption clears the clock before ON_SPELL_END; a callback's
new cast survives old cleanup. ON_PLAY_SPELL_ANIM now publishes source slot/GUID arguments.
No recall wire change or new original-client result is claimed.

SpellEnd now reads the matching animation's passed time and first break-event time. An
early non-NONE break starts break_cd after spell status NONE and before end notification,
using the existing current-ID/cooldown-reduction/hook/private-notification services. A
missing event returns source zero; stopped/mismatched animations skip reentry. Normal or
late ends do not restart it. C-SIGHT-dependent cooldown sharing remains refused before
local cleanup. Current Captain America rows have no break_cd; this is an offline shared
lifecycle dependency, not proof that a new skill works.

Fifteen clock and eight break-cooldown cases pass. The original cast-forbid suite remains
unchanged; a separately recorded v2 successor replaces only its obsolete blanket refusal.
PRE_CAST/input charge, parallel cast eligibility, immune animation, default skill event
dispatch and real projectile consumers remain open. Do not enable a partial live skill.
