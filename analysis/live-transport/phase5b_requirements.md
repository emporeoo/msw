# Phase 5B prerequisites and next step

**Do not begin login implementation. Phase 5A remains incomplete.**

The immediate next action is to obtain a test installation with a legitimate
usable SDK session, reapply the isolated document server_list row and manual
selection switch, prove development-gate selection, then capture the real initial
UDP probe and natural TCP fallback's first RPC with the existing passive harness.
Do not use the synthetic six-byte fixture as that evidence.

If no usable session is available, separately scope a newly authored diagnostic
entry point that invokes the installed transport before SDK login through an
existing loader whose precedence is first proven. This would change the startup
path under test and must be reported as such. No recovered game module may be
executed, no authentication implementation or fake SDK session is permitted, and
no native patch is justified while cleaner approaches remain untested. This
alternative is a requirement to investigate, not an implementation supplied here.

After Phase 5A succeeds, the first Phase 5B action should be a **matched-build
session compatibility audit**, before any response is sent:

1. Preserve the actual installed native descriptor, script/resource and native
   library identities. Validate wire IDs against that build and ABI.
2. If the real first method is seed_request/index 0, examine the active installed
   seed callback, SessionKey serialization/RSA wrapping and cipher activation
   boundaries. Resolve the Phase 4 integer-versus-seed.seed and native/Python
   session mismatch on the matched build. Determine zipped_channel as well.
3. If the real first method is connect_server/index 2, preserve and decode its
   exact native-described payload. Establish active compression behavior and
   the installed ConnectServerReply schema before separately scoping a response
   experiment.

A first method alone does not prove a compatible encrypted session or all stream
transforms. KCP data framing, AccountAvatar responses, promotion, TryLoginGame and
PlayerAvatar/profile bootstrap remain separate work. No such responses, entities
or implementation were added in Phase 5A.
