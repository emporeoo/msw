# Independent incoming Batch 2 review

2026-10-24. The next implementer reviewed Opus-authored incoming code, source and
tests-opus-speed-v1.json before repair. Entry hashes:
../phase7-autonomous-foundations/speed-repair-entry-v1.json.
This review does not approve this implementer's subsequent repairs.

Verdict: CONFIRMED defective, requires repair and another review. The saved
full failed: 1849 run, 1845 successful, three failures plus expected N1.

- Accepted 7E-1/7F-1 tests pin fountain.py. Incoming checkout has the exact
  restored hash; the saved failed full used a different fountain hash.
- The unchanged new speed test calls the reverted speed_owner keyword and
  cannot pass against the restored fountain API.
- Incoming refusal occurs in set_speed after KitAttributes.modify installs the
  model. Buff preflight does not catch the unsupported lane owner.
- KitAttrMod.calculate returns modifier locks before speed adjustment. Pinned
  UpdateResult and modUpdateAttr show that lock_list still receives
  SpeedSpecialModify; is_lock_calc is a different flag.
- register_lane ignores previously modified speed, so late lanes start stale.
- The buff-group test uses attribute 1012, speed pct, as its unsupported trigger.
  A guarded successor must retain refusal coverage with a still-unported trigger,
  plus positive speed replacement coverage. Original bytes remain unchanged.
- Contract prose claims a fountain ownership API absent from the checkout and
  omits measured-native preconditions. It must describe the final adapter.

Native evidence remains separately reviewed and limited to measured fixtures.
No native capture, original-client gameplay, milestone or owner acceptance follows.
The repair's initial runtime probe incorrectly expected a constant fountain ratio
through 334 ms. Historical damping updates after 100 ms; the corrected fixture
expects 62.9, 62.9, 62.62 at 200, 267, 334 ms. No criterion was relaxed.
