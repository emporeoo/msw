# Source contract

CONFIRMED: clean working tree, 7D-2 commit `64b6525`, installed ARM64 hash matched before
edits. See `prerequisites.json`. ADB needed host access; no prerequisite was waived.

Read CLAUDE/HANDOFF/ROADMAP/README/ARCHITECTURE, combat operations, 7D-2 report, review
package, final review, docs closure and unresolved records, then the cited source.

`source_hashes.json` pins 17 recovered sources. `prepare_evidence.py` uses project AST
literal readers for tables only. No recovered game module is executed on the host.
`notification_order.md` records audience, conditions, ordering and receiver types.

All 36 delayed placements match by unit/faction/position/orientation, not positional zip.
18 are towers, 18 pedestals. The six 631 identities are explicitly checked. The earlier
catalog uses `-facing*pi/180`; using `math.radians` differs by one ULP for base 34. The
join uses the accepted expression exactly, without a numerical tolerance.

Orientation zero affects cure facing after position calculation. The server has no
source-backed visual main-unit fallback and rejects the transition without partial
notifications. The pure helper tests the source-facing fallback when supplied.
