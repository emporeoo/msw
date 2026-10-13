# MSW Revival Roadmap

This roadmap describes work in stages. A stage is complete when its exit criteria are met and the result is recorded. Order may change as evidence arrives.

## 1. Preserve and inventory — in progress

- [x] Extracted APK and OBB contents are present in the workspace.
- [x] Script archive blobs have been unpacked with denpk2.
- [ ] Record source package versions, hashes, extraction commands, and tool revisions.
- [ ] Establish a clear generated-output and backup policy.

**Exit:** the source inputs and derived outputs are identifiable and repeatable without overwriting originals.

## 2. Understand the client — in progress

- [x] Recover redirect.nxs and document the script-loading pipeline.
- [x] Decode representative Python scripts and determine whether their opcodes are shuffled.
- [ ] Inventory boot, login, lobby, matchmaking, and gameplay client flows.
- [ ] Identify network endpoints, message formats, state transitions, and client assumptions from evidence.
- [ ] Keep a protocol reference with packet examples scrubbed of account secrets.

**Exit:** there is a documented client flow and a tested local way to inspect relevant client behavior.

See HANDOFF.md and dump/script-decoder/REPORT.md for the validated 35-script recovery pipeline.

## 3. Define a playable first slice — not started

- [ ] Choose the smallest useful target flow, such as local boot to a lobby or a controlled practice session.
- [ ] Identify which client screens and services that flow requires.
- [ ] Decide whether the first milestone is an emulator, a partial service, or a full client connection.

**Exit:** the first playable slice has observable acceptance criteria and bounded scope.

## 4. Build the replacement server — not started

- [ ] Document the server architecture and protocol boundaries before implementation hardens.
- [ ] Implement only the services required for the first playable slice.
- [ ] Add reproducible local setup and sample non-sensitive configuration.
- [ ] Validate client/server behavior against captured or observed flows.

**Exit:** the chosen slice works in a local environment and its limitations are documented.

## 5. Expand and preserve — not started

- [ ] Add additional systems based on fan priorities and available evidence.
- [ ] Document compatibility, missing features, and known defects.
- [ ] Review distribution plans for code, assets, patches, and trademarks before publishing anything.

**Exit:** each expansion has a documented behavior target and validation evidence.

## Current blockers

- Full archive recovery and the 57 regular opcode mappings absent from the validated samples remain to be checked.
- The decoder is ready for controlled batches and currently limits each invocation to 35 inputs.
- No client protocol flows have yet been documented here.
- The server directory has no implementation yet.
