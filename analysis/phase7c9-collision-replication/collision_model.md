# Collision model

The map is MapInfoProto pvp_5v5_match_pre_com -> mapper5v5_marvel. Original NPK records use Oodle compression3, unsupported by the existing extractor. The original client's C_file.get_res_file recovered the actual map bytes. Size and Murmur3(seed0x9747B28C) match the archive index; the checksum is not CRC32. map_assets.json records the initial archive/extractor diagnostic; successful bytes and masks are pinned in server/combat_gateway/mapper_data.json and collision_contract.json.

VANT version5 has a96-byte header. Root: cell4,281x281,x/z minimum-560. Fountain layer3:282x283,xmin-564,zmin-568. Header byte62 bit1 selects half-cell offset; it is clear in both maps. Native queries impose a two-cell blocked border.

Native AddUnit loads42 real startup building circles/OBBs with source radius/orientation/faction/obstacle class. Faction doors subtype65/68 use classes12/13 and allow their own faction according to the original obstacle table. Native IsObstacle2 then samples every cell for actual radius2 hero parameters in each faction/layer. Root masks change1966 faction1 /1893 faction2 cells versus raw flags and differ at73 faction-door cells. No additional fountain mask changes occur.

The Python mapper reads actual bytes and pinned native obstacle results, preserving static high obstacle flags while SetNoObstacleTrue ignores dynamic low unit flags. It advances at native float32 substeps and reconstructs the bounded32-node rocker search, LOS smoothing and correction. It does not emulate all native mapper services. Destroying/moving a building, another radius or collision mode requires new asset/query support before being served.

Captain1001 and IronMan1002 both have radius2/model_radius5.5. Their source base speeds are36 and34.5. The native oracle uses Captain's radius/speed36; live Iron Man proves the second source speed through the same radius mask. Arbitrary heroes and airborne/layer2 movement remain out of scope.

Live collision-02 begins(-495,-519), first free gesture ends near(-478.018,-519). A right hold ends near(-378.488,-487.329), showing terrain-edge deflection rather than free straight movement. Downward holds end(-510,-550), with40 continued moving snapshots at the same wall position. All recorded root progress positions are walkable. This proves those original terrain paths and edges, not exhaustive traversal of the whole map.

Fountain-03 proves original exit and return. Fidelity-04 and both paired-08 paths remain walkable at recorded root progress samples. Full path/wire/runtime data stay private; public summaries contain numerical outcomes and hashes.
