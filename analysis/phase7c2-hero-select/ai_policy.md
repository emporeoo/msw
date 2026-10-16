# Bounded AI policy

CONFIRMED core map rule fills both five-slot factions before selection; online
client unpacks them. AI are ephemeral AI2 CombatMembers with globally unique
positions and ai_fill_ ObjectId-shaped GUIDs. See checkpoint01 for adapter limits.

CONFIRMED AI heroes are not preset by StartHeroSelect. BaseSelectHero initializes
benefitaihero intersected with the open select pool; each AI receives that
in-memory availability with HAD_HERO1. Normal selection chooses heroes using
remaining lane coverage and core randomness, respecting duplicate restrictions.
AISelectHeroLikeMan schedules picks/re-picks/confirmation during SELECT_HERO,
not on receipt of 1400. Allied and enemy AI share this path. Special single-play
branches can defer an allied pick for the human; match6 is the ordinary PvE mode.
AIMapProto6 selects AI1018 and takeover1025. AIForge can add spells, proficiency,
talents and skins later; they are not prerequisites for this initial empty state.

This milestone constructs the roster and captures the human's first request.
It does not run AI selection timers, preselect bot heroes, create bot player
profiles, acknowledge a pick, finish selection or begin loading.
