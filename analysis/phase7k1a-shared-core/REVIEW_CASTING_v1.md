# Independent casting and resource/refresh correction review v1

2026-10-22. Paused snapshot; reviewer edited only this report. No recovered code execution, DB, native probe, device/client, full phase runner, staging or commit.

**Verdict: resource/refresh corrections SOUND; new casting subset SOUND WITH A REQUIRED START-FAILURE LIFECYCLE CORRECTION before general callback consumers. No new live ability is approved.**

82 focused tests passed: casting8 + resource5 + refresh5 + limits5 + damage5 + core15 + attributes14 + attack7 + amounts8 + RNG5 + corrections5; zero failures/errors/skips/expected failures,6.070 s, venv unittest. Parent owns the next full phase run;1130/1129/N1 predates this snapshot.

## Corrected prior findings

R1: narrow GOHOME refresh now omits the inactive ModifyEffectDuration packet; original GUID/display maximum/timer replacement remain. The adjusted unaccepted test follows the source active-priority-effect predicate rather than client's cur_show_effect_name.

R2: action entry preflights mana-zero subscribers before shared roll; direct modify_mana checks before mutation. The new regression covers the source-reachable zero-mana path. Resource callback refusal remains separate and preserved.

## Source correspondence for tokens and costs

Compared the same pinned spell_comp/spell_system/spell entity sources from prior scrutiny.

- Global None token key precedes all exemptions. cannot_forbid2 uses key presence. cannot_forbid root-tile exception is refused without represented parent-tile evidence. Extra/summoner prefixes and active nonpassive equipment category match source predicates. Unrepresented active effect eligibility is explicitly refused.
- Falsy supplied tokens allocate a GUID; falsy cancel token clears the key; cancellation still privately notifies when absent. Each timed callback cancels only its token. Timed calls assert neutral unit clock instead of claiming source scaled-yield behavior. Untimed forbids do not need a timer-scale assertion.
- Costs default to cost_value0 and MANA; percentage iff0<cost<1 bypasses affordability and multiplies current resource. Health affordability is strict<; mana/other-resource <=. SetCost only mutates currently learned/switch ID ownership and privately notifies as source. It does not resolve an obsolete spell ID; upgrades use their new proto default unless a new explicit override is set. Old map entries are not consulted by current IDs.
- Cast order is cooldown, amount, direct cost subtraction, ON_CAST_SPELL,85 with post-cost resources. The cost service intentionally does not use economy clamp/health-zero/resource callbacks. Default cost notification is suppressed. Explicit overrides subtract unchanged and do not write custom real_cost; calculated cost does. Non-cost/WTF/debug skip paths are bounded service inputs. No passive/charge/free-cast generalization is established.
- Pre-existing ON_SPELL_COST_RESOURCE subscriber refusal occurs before GUID/current-spell/cooldown/amount mutation, as tested. Source's zero-cost cost event remains unsupported rather than silently dispatched incorrectly.

## C1 (P2): a late unsupported cost hook can leave an active spell without its lifecycle

CONFIRMED independent scratch reproduction using supported public hook registration, no source edits:

1. Subscribe an ON_SPELL_ENTER_CD callback that registers ON_SPELL_COST_RESOURCE.
2. Invoke the existing recall command.
3. Initial prepare_cost passes because the cost subscriber does not yet exist. _start registers the active spell/status and StartCD invokes the callback.
4. consume_cost performs its second preflight and raises UnsupportedCombat.
5. The command exits with GUID allocation+1, current spell10000, hero status SPELL and cooldown record present, but no recall timer or85 packet. Subsequent recall commands return busy, so this is a ghost active spell.

The existing test asserts refusal for hooks present before start and misses this sequential registration path. No current live recall module installs that callback, so the original-client path is not demonstrated broken. However future passives/hooks are an explicit shared-core consumer and the public API can already reach the state.

Correct the failed-start lifecycle before claiming callback-safe casting: either constrain supported callback interactions so the unsupported branch is identified before cast mutation, or add explicit start failure cleanup/rollback for the state and emissions owned by this cast. A subscription guard that merely raises inside the cooldown callback after mutation is insufficient on its own. Do not suppress the refusal or silently invoke an unported cost callback. Cover a callback registering the hook during StartCD/amount processing and prove no ghost spell, stuck status, orphaned cooldown/amount journal or timer remains.

## Remaining bounded behavior

Arbitrary callback side effects are not a general transactional service. Category keys/token types come from source-shaped inputs, not untrusted arbitrary containers; broad wire validation is not supplied by these internal APIs. Timed token cancellation across death, rebirth, explicit token reuse and scaled clocks needs consumer-specific lifecycle proof; only neutral clock per-token expiry/close behavior is currently tested. Exact source scaled-yield ownership was not independently proven here.

Cost hooks, ON_CAST parameter semantics, passive/charge lifecycle and native effect checks remain open shared-core work. No new geometry contract or original dedicated-server parity follows. Keep allowlists unchanged while addressing the new failure path.

## Exact reviewed hashes (SHA-256)

```text
816893c8f3786e3c6f41a869418f85a4a2c08a36fb5e9a47f82bb8746e018ad9  server/combat_gateway/kit_casting.py
5041c89aae8e011a389d3c62c6cdde847f0ab90916cb494dce7df0303051daf4  server/combat_gateway/kit_core.py
be9587c0a482a8b8ca4b4d051b3e6b4b030ae55dbabcdbb45cdc9e4eba5956c5  server/combat_gateway/kit_damage.py
498b436cc420d70c52dd3609869350e0605e85a6fd9ecae7fe857871c675d1c0  server/combat_gateway/match_economy.py
c2fced33c4c347e4b97cc5ce631b927696f9527dcb5c62f3172bc3365a36eebd  analysis/phase7k1a-shared-core/test_kit_casting.py
d3490458a139dce7eadcbbd1a01757fe0caeadc46d36eb79e713c13e17d40914  analysis/phase7k1a-shared-core/test_resource_cure.py
593a36ad158fdb80e4be7390ed88332f7c9bb3300d008b32925cfacb12e64e39  analysis/phase7k1a-shared-core/test_buff_refresh.py
0bbbb179be7f9a453b5ef377934c851d81cf6ce7b7cb008764d4d1498204dbb2  analysis/phase7k1a-shared-core/extract_core_data.py
cf89176aab9f390888dc27403727d5887713a75519a160fe68047a679bf382b7  recovered-client/original/py/f3484e0b.py
eddcbee9dcb6b6403f8152cf94de198c183d6f51869304e35ae48cc25f51e225  recovered-client/original/py/598332bf.py
649e83893dbb9b5490437dcf4d13f41e4cf9dece982b973e11305f0e73f12d48  dump/script-decoder/p4-folded-constants-v1/original/py/a5e7d797.py
```
