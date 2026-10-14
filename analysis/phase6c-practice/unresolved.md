# Limits and remaining unknowns

- Original backend policy and bookkeeping are unavailable. Project lifecycle
  record is not a reconstruction of a proprietary match allocator.
- StartLocalGame{} carries no mode/map/hero. Initial backend record deliberately
  does not assert them. Later local result upload reports match301; actual battle
  proof comes from original runtime/UI, not trusting an empty request.
- Online match allocation, combat handoff, crypto/session tokens, framing and
  continuous synchronization remain untested. No Phase7 implementation.
- Only one Captain America practice battle is control-proven. Other training
  modes, heroes/skins and complete battle balance/outcomes are not certified.
- Original public openhero91 availability is supplied. Practice selection excludes
  pay-only heroes through original rules. No hero ownership or progression granted.
- Client synthesizes default hero settings and local match stats. Server persists
  neither those defaults nor local battle results/rewards. SQL JSONB remains minimal.
- Ordinary Quit Game uses original local force-game-over behavior and displays WIN.
  This is an exit path, not proof of winning through combat objectives.
- Existing optional store/social/mail/award/progression/SDK failures remain. Local
  practice and return to hall do not wait for those replies.
- The gateway is one-client, local ADB-associated and bounded. Keep it running
  during practice; deliberate expiry still invokes original hall disconnect UI.
- Cleanup needed a Windows CRCRLF hash-report comparison correction. All nonempty
  SHA256/path records were identical; no package hash actually changed.
