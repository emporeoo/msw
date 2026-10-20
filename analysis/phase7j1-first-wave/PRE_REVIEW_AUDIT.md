# Source and integration pre-review

This is an implementation pre-review, not the independent Opus FINAL_REVIEW.

The review found one source mismatch and corrected it before final validation: a ranged
soldier's launched missile was discarded when its shooter died. `SoldierCombat.remove`
cleared outgoing and incoming missiles, `advance_bullets` rejected a dead shooter, and
`CombatDamage.wave_damage` required the shooter to remain in the live registry. A launch,
shooter death, next-frame deletion and later arrival therefore produced no damage.

CONFIRMED recovered-source control flow: `cd2eae89` SpellLaunchMissile attaches the spell
to the global core bullet's arrival callback; MissileDestroyCallback calls MakeDamage.
`e385eb2c` DealArriveBullet calls that callback without a caster-dead check, and `0e910edd`
Action_DealDamage filters dead victims, not dead attackers. `6832c884` _DeathRemove calls
the unit's death/mapper release, AI removal and buff/passive cleanup. `61300108` release
does not explicitly remove outgoing global bullets. `18d2c403` owns those bullets in the
separate BulletManager. The native effect of RemoveUnit on owned bullets remains UNKNOWN;
this correction follows the recovered source, not a new claim of native flight parity.

The handoff's lifecycle instruction that pending missiles are cleared is applied to
incoming missiles targeting the dead unit and to unfinished casts. A launched core bullet
is already owned by the separate bullet system and may complete after its shooter dies.
All bullets are cleared on teardown and stop advancing on OVER.

The corrected implementation retains the exact launched Missile object. Only its active
arrival callback authorizes post-death damage. A copied object, a forged context, or even
the real pending object presented outside its arrival callback is refused. The exact
ActionContext is retained through the current frame's death settlement, allowing source
soldier rewards and non-hero hero-kill credit after the shooter leaves the live registry.
It is then discarded. Dead units are not re-registered or revived.

Targeted validation: 33 soldier AI/combat tests, 15 reward tests and one new detached
projectile/provenance test passed. The projectile test proves a deleted shooter can kill
an opposing soldier, credits the original soldier GUID, applies EXP to its source faction,
rejects copied and early projectile arguments, and clears provenance on close. The
integration owner separately runs the updated real-frame lifecycle test and regenerates
the golden. No historical test was changed, no full suite was run by this audit, and no
device, Git staging, commit or push operation was performed.

The reviewed visibility implementation preserves faction masks at creation, delivers
later AOI-enter before a fresh movement state, fades visibility through the bounded
model, and suppresses ordinary movement for non-entitled factions. Native sight-grid
eligibility and moving-chase residuals remain explicitly INFERRED as documented in
NATIVE_FINDINGS.md. No additional definite source/integration defect was established by
this bounded review.
