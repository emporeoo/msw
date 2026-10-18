# Original-client positioning fixture

The owner explicitly permits source-justified positioning fixtures that preserve
the organic attack mechanism. This fixture isolates that mechanism; it cannot prove
natural traversal from one base to the other. The accepted 7H-1 run already documents
the obstructing enemy-base geometry and its approximately 237-unit closest approach.

The phase-local driver wraps `StaticWorld.create_heroes` only in its own process.
It changes the initial x/z of the existing enemy actor heroes 16 and 17 to positions
20 units ahead of the existing human spawn, with a five-unit lateral separation.
The same actor/GUID/unit/faction, full source HP/armor, ordinary 245 constructor,
initialization, target registry and authoritative combat engine are retained. No
extra entity, attack request, damage event, HP change or kill notification is injected.
This mirrors `_CreateHeroForActor` (`6832c884.py`), whose creation inputs include
the configured born x/z, using modified configuration coordinates solely as a fixture.
The fixture is opt-in and writes exact original/replacement records under private
evidence. Source files, map assets and production configuration remain unchanged.

Both enemies are within camera reach and can be chosen by the original attack UI.
The second permits a real secondary swing. Respawn remains at each faction's source
well, so a model respawning off-screen must still be labelled off-screen. This fixture
does not relocate a reborn hero or change the well. Attempt 1's returns were off-screen;
attempt 4 used the original minimap camera to see the returned models at the enemy well.
That observation does not prove natural traversal from the original enemy spawn.
Nearby original allied heroes may receive source proximity rewards without assist KDA.
Damaging-assist and repeat-kill source/integration tests remain a separate evidence tier
unless an original client independently demonstrates them.
