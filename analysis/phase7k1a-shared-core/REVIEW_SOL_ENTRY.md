# Independent Sol entry review

2026-10-22. Stable snapshot: HEAD `4109ce4871a79ea416a215f3eb068b509876b126` plus the uncommitted files hash-listed below. Reviewer did not author or change the reviewed implementation. Read-only scrutiny except this report. No staging, commit, DB, device, native probe, full runner or interactive Ghidra use.

**Verdict: SOUND WITH REQUIRED CORRECTIONS for the implemented subset. Checkpoint C remains incomplete. OD-A1a is not approved.**

## Confirmed checks

38 focused offline tests passed, zero failures/errors/skips/expected failures: `test_rehash_v11`, `test_force_rate_v14`, `test_kit_core`, `test_kit_damage`, `test_kit_selection`, `test_successors_c`, loaded together through `unittest` using `.venv\Scripts\python.exe -X utf8`. Full phase regression and live verification are the implementing agent's separate work and were not rerun here.

CONFIRMED: v11 comparator regenerates the frozen specs and all 900 ordered queries. Primary 10/10; registration-order 6/10; reverse-key-order 4/10; no-update-rehash 4/10. This adds real discrimination beyond v9. Movement remains conditional on recorded native positions, so this is not a C-PATH proof.

CONFIRMED: v12 wells, failed v13 forecasts, and v14 comparison regenerate byte-for-byte. Build records v11-v14 bind the current frozen prediction hashes; probe builders gate host and installed-package ARM64 hash. These are local chronology anchors, not an external pre-capture publication. Integrity records report byte-identical restoration. No new device verification was performed by the reviewer.

CONFIRMED: historical test-source and golden companions preserve original seal/replay hashes. Successor C chains production changes from B or entry; the golden companion copies original expected output fields while replacing only approved input provenance. Seven focused successor tests pass. C companion regeneration overwrites the current C provenance companion by design; it does not overwrite historical goldens. No evidence here that this bypasses output comparison. The runner and manifests remain implementation tooling, not independent behavior evidence.

## Required corrections

### R-S1: Recall sends the wrong FX destruction flag (P2)

CONFIRMED source mismatch: `kit_core.py`, `_recall_channel_break`, emits `NotifyDestroyFxByGuid(fx_guid, True)`. Pinned promoted `gcore/spells/common_town_portal.py`, `SpellChannelBreak`, calls `Action_DestroyFxByGuid(sfx_guid, False)`. Pinned `gcore/action/sfx_action.py` forwards the boolean unchanged; schema identifies it as `is_fade_out`. Thus both normal completion and interruption request a fade instead of the immediate destruction used by the source. Existing tests check event names but miss this argument. Change to False and add a meaningful completion/interruption assertion. Client-visible effect remains unverified until live proof.

### R-S2: Selection port does not enforce its asserted domain (P2, blocks consumers)

CONFIRMED: `SelectionIndex` says every call outside OD-A1's domain raises, but accepts an off-root centre `(1000,1000)` and arbitrary circle buildings. Offline reproduction: add a radius-5.5 unit at `(1000,1000)`, then a hostile circle query there returns that unit. A separate index accepts 129 buildings. Neither matches the asserted root-map centre and original 42-building configuration; the proposal explicitly caps buildings at 128. Duplicate building registration is also unchecked and can leave stale hash registrations.

The port has no live consumer yet, so this does not invalidate existing live gameplay claims. Before wiring one, enforce the map centre predicate using accepted evidence, bind the original building registry/configuration rather than accepting arbitrary circles, reject excess/duplicate buildings before mutation, and make relevant unit exclusion/priority assumptions explicit at the adapter. Do not broaden OD-A1 to justify these inputs. Membership/order replay within captured configurations remains confirmed.

### R-S3: v14 checker does not substantiate the stated complete v7 criterion (P2, owner request)

CONFIRMED: `force_rate_v14.compare_rows` checks x/z positions, code-3 record x/z, and code sequence only. It ignores y, remaining TRANS fields and frame-list length; nested zip truncates absent frames. `FORCE_RATE_FINDINGS_v14.md` nevertheless states all approved v7 numeric criteria are satisfied. This must be tightened before presenting OD-A1a as a fully checked extension. Preserve v14 frozen evidence, add a successor validator with explicit exact counts and every required field, and distinguish added retrospective checks from the original forecast.

Independent retrospective raw-data cross-check (16 first repetitions, nine frames each): all 240 own-faction TRANS records have expected type=5, id=900001, guid=0 and zero x2/z2/x3/z3; record event sequences match the model. Last-substep y prediction using the existing vertical expression and RootTerrain has max residual 0. However **all 16 cases have y=0 throughout**. Hence this confirms flat-ground height only; it does not discriminate vertical timing or the terrain-clamp/reset behavior at the completion substep. v14 returns add_source=True and translate=True throughout. The existing x/z maximum is 0.000030517578125 and event-frame errors zero. Repetitions are identical.

### R-S4: Damage hook fail-closed list is incomplete (P2, blocks richer consumers)

CONFIRMED: `KitDamage._refuse_subscribers` omits source damage callbacks including `ON_MAKE_DAMAGE` and `ON_CAL_HEALTH`. Registering those through the shared hook registry is allowed, but spell damage silently proceeds without publishing or rejecting them. This contradicts the module/report claim that any damage-event subscriber fails closed. The existing recall-specific ON_TAKE_DAMAGE dispatch is intentional and should remain. Before hooks/passives become damage consumers, audit all source callback sites, implement supported dispatches or refuse unsupported subscribers. Current arithmetic-only tests and no-live-consumer status limit the immediate impact.

## OD-A1a recommendation

INFERRED: native FPS=30 uses fixed 33 ms expression substeps even when Update is called with the project's alternating 66/67 ms cadence. v13 rejected both one-record-per-Update hypotheses; v14 prospectively tests that replacement rule on 16 fresh seeded casts. This supports presenting a **bounded decision**, after R-S3 is repaired. It does not approve itself and does not show dedicated-server behavior.

Exact candidate request: retain every OD-A1 asserted precondition and crash-free exclusion, radius 5.5, original root map/buildings, native FPS 30, 100121 source parameters duration 400 ms/speed_rate 0.5/offset 150*0.1, and additionally permit only the alternating integer 15 Hz Update schedule used in v14, starting with a fresh expression accumulator. At elapsed floor((k+1)*1000/15), emit every due 33 ms substep in order; the duration-reaching substep emits code 3 then 6 at duration; first Update begins with code 2; frame state is the last substep. Keep x/z and TRANS position <=0.000031, y <=0.000002, other TRANS fields and event frames exact. Above |coordinate| 512 this still demands f32 exactness.

Evidence-backed smallest domain: the 16 preserved v14 flat-ground fixtures, including their starts/headings/distances. A live generalization across the whole prior OD-A1 spatial domain is an owner decision with **non-flat 15 Hz height unmeasured**, and cannot be described as directly proven. Prefer one held-out non-flat fixture matrix and a full successor validator before asking for that broad extension. No GM or crash-path approval is implied. spl2 must stay off live allowlists regardless because its crash path is uncaptured. Other 15 Hz deltas, jittered cadence, overlapping translations, arbitrary durations and FPS values were not measured.

## Scope and limits

Accepted master scope section 3.4 and owner OD-A1 option A were read. The continuation and workflow addendum authorize sequential C/D/E implementation but preserve new GB/GM owner decisions. Current kits are default-off, recall-only cast allowlist; damage and selection have no live ability consumer. Learning/recall tests support the narrow offline mechanism, not original-client success or full 7K-1A completion. RNG, cooldown notifications, charges, full attributes/buffs/passives and remaining abilities remain open as recorded. Reviewer made no production edits; subsequent fixes need independent scrutiny.

## Exact reviewed hashes (SHA-256)

Hash list covers the production snapshot, directly reviewed evidence/tools, and pinned source references. It does not imply every line of each dependency received equal scrutiny.

```text
37dce169c60b2dea563ef6dbc4e3d6188b517304e2ea64288f84a465b24a4047  server/combat_gateway/kit_core.py
f99f6ef86a0fc4ea6ac5cee40f587e320ba9f89c1a14a715c22457408d572a34  server/combat_gateway/kit_core_data.json
61d8861f40bfc080de4eff88c3b180f8c739f98fcf7acf2617b014f78373301a  server/combat_gateway/kit_damage.py
de68c301b8826e17d4f8416661b095e4d66a0aa0c35d38368db4dc675266880b  server/combat_gateway/kit_input.py
ecbb49fa4d3843f58981909d817347d27fe81548a727ea8c5d17da22d2d5a815  server/combat_gateway/kit_selection.py
2c41f3d863b890df15e20b6f0909a7da4b2f4b86a0e34f5b6f652e79c508aa03  server/combat_gateway/basic_attack.py
cb092972548ed3d4e3f1c5068f0088d83a618c12c9f560c7c99e8712ee33c6f0  server/combat_gateway/combat_damage.py
2d6c6d9d15b88a7255d70eddb696bade159b1b62d9c9593ebca966d872ceed66  server/combat_gateway/gameplay_start.py
fee9fefbc9d5e96c798999ec89bd5ee89592ffb6cd5646605aa569a1b85ba07b  server/combat_gateway/match_runtime.py
e44e183e05187b4ec93e15821465552d2f673d30b24f67284eb2c3b7f629020e  analysis/phase7k1a-shared-core/REPORT.md
3216f654799c9f0f7a4c3a09e71ec2701cf698849c28b6397968179191c1f5a1  analysis/phase7k1a-shared-core/extract_core_data.py
5d65f47ddf5eb88eda79f7279aad455d7bc1849b943fe8f06d21be229ed66879  analysis/phase7k1a-shared-core/test_kit_core.py
321c30c164515eed9151ac9c823e07fe28fdcee4523c358dd153d2ceca4e08f4  analysis/phase7k1a-shared-core/test_kit_damage.py
2a9b267a71d2f4abecd89c908f46d0b299add950115e23d6949aea25f3d4baf9  analysis/phase7k1a-shared-core/test_kit_selection.py
587555a795d731113c550be73881917a4a2c6ce1a1bb18d79b65b2ec1285ee69  analysis/phase7-autonomous-foundations/successors.py
75d1481ad8ff298ad50f29b2b382a802cba0a272dad687d3630830b7027227df  analysis/phase7-autonomous-foundations/golden_successors.py
22b7073254e0167c6f00ebfbc1e0dbb17f4810ae790a420e414de8ab0420d384  analysis/phase7-autonomous-foundations/register_c.py
47a3ac17fefd8eb609fc008c8738375d6069ccd212f23996f7878e487bb312cd  analysis/phase7-autonomous-foundations/test_successors_c.py
58675943a678fe112a1d0cf6d8e17eed92768c85d0b7327e2067f367fb7a017e  analysis/phase7-autonomous-foundations/run_tests.py
a697f3ffd2c0ef77d1724b9fc27ce55b188b21eaaac2db0e0f3e42f367ffc445  analysis/phase7-autonomous-foundations/production_successors_c.json
58b5842f7479f063ad5ef3ff63dd45e86c003f93346ec7a18016667e111f0f33  analysis/phase7-autonomous-foundations/golden_wave_replay_c.json
cd4cd2360c5dd1b3511dc0f70dd669dc0fca0c7297b64a0b0bcd77ac8915d715  analysis/phase7-autonomous-foundations/golden_continuous_replay_c.json
362900cdb9c7b59effa6d388ee8389f12d392286082129e3067bc73f4ef8a810  analysis/phase7k0b-native-contracts/DOMAIN_PROPOSAL_v11.md
902e61a5341e5f8ed429c86a2205000a33819b961f40598c1cdafbdc2fa21763  analysis/phase7k0b-native-contracts/OWNER_ACCEPTANCE_v11.md
2a4fa179ff5b4bb4331ac0498fba6f9c0e8301957cf8c57a4965f2bec0be90df  analysis/phase7k0b-native-contracts/FORCE_RATE_FINDINGS_v14.md
b3046ed9beb11513c44bb7db24608e6443d3f585308752c59f991eb3c598b9e7  analysis/phase7k0b-native-contracts/rehash_sweep_v11.py
e4dd62db2f46c3761b484040a1815d3e518db69d9c6e60b595ca67c5e96253c0  analysis/phase7k0b-native-contracts/rehash_frozen_v11.json
5aea6179134657de97d9648e90a65e3b803d636789e142075630bf52d85c891e  analysis/phase7k0b-native-contracts/rehash_comparison_v11.json
0f508562bfd2b185874b1b473d210f08f8d73d53874c0e0b0bba69b8458df90b  analysis/phase7k0b-native-contracts/wells_v12.py
c2f4013913e9a96c71d929ae1651115e086dcc693b2db801db088fcbcddc833e  analysis/phase7k0b-native-contracts/wells_frozen_v12.json
2e099b8938409225978a4e29a93d14f6525a68d6cc3b1b0f3aa450b613c84527  analysis/phase7k0b-native-contracts/wells_comparison_v12.json
e3f86bf278bce47929f5183ac4802a4c9881552132dae7d164cad6e84dc64a5e  analysis/phase7k0b-native-contracts/force_rate_v13.py
5b2381d1e668c2479f6698b0638a45c887d83a3b2bb59da33ec7a74cec4d881f  analysis/phase7k0b-native-contracts/force_rate_frozen_v13.json
ec8056b1ba75ad639886878ca8e140f734eefe7f87d5b8f025d5e7b273f91762  analysis/phase7k0b-native-contracts/force_rate_comparison_v13.json
6a035f4ad2e1f968f59241575a021f0399e7a8a492bc9a75b370a1f06980196e  analysis/phase7k0b-native-contracts/force_rate_v14.py
a45365d5f7b7ae397bca7ea0dcd9c26a43c581a6d849bf9f31f1b11ce0688230  analysis/phase7k0b-native-contracts/force_probe_v14.py
44d541bf8c2d3f02dde6129799f7fcdf13c99a2447237078cd664b74dc52f5c2  analysis/phase7k0b-native-contracts/build_probe_v14.py
7a9e6e1ea815d29795200f3e430bc0dce47b9fefe6f749cf6911ab4fabc56c4f  analysis/phase7k0b-native-contracts/force_rate_frozen_v14.json
ea61a1cdfcc1aec03df9c67ac9639a6ab50391463bcc8b939ad3bdccda71b38d  analysis/phase7k0b-native-contracts/force_rate_comparison_v14.json
7370d75eba3c117e5970352c3872a0b33bcadc9f5b64dba244ca0c01087f0c15  analysis/phase7k0b-native-contracts/test_rehash_v11.py
76f42b774ad7b9ced3b4688a0fe683ebdda377bfcd9851ec20d775aacdbf89eb  analysis/phase7k0b-native-contracts/test_force_rate_v14.py
14d367669ba5eb34ed27a501bf64c8ca8dd2f0103aa7a608be29ee4fa2a4e1bd  analysis/phase7k0b-native-contracts/private/session15/phase7k0-b-force-v14.json
179480ac20ac74427c81b59c726bc85384f4358b7e83ea6b88c282589b75fb6f  recovered-client/original/py/862f3428.py
829e59362b49a20f412abaa0bd20bb9b85f463d1f2f947af7448c8f1885f9f7d  recovered-client/original/py/4082d633.py
185e86cf7df2ab8507fc0e0802e5d74aa3f3cb9ed7b7173a71b628de7a04917a  recovered-client/original/py/977033b8.py
8b53558f5faadbdea459c311bc1e2ced70c76216a0c372e39a3d71a8abeafb4f  recovered-client/original/py/2c24cb1b.py
```
