# Loader and precedence evidence

The installed importer is the unchanged redirect bootstrap. Its `find_module`
requests `<fullname>/__init__.nxs` first, then `<fullname>.nxs`, through C_file
against the virtual script filesystem. Its `load_module` decrypts rotor, expands
zlib, reverses/XORs, marshal-loads, then creates the module. Native bootstrap
loading itself uses a distinct direct marshal path; this work did not replace it.

The successful marker reports `sys.path=['script']`. The Android runtime has no
ordinary project directory on sys.path. A loose `.py` is not a candidate for this
installed importer. No `.py`-only override was staged or claimed proven.

The preserved loose runtime `neox.xml` declares:

1. script NPK loader, sys opener, `%DOC_DIR%\\script`, depth 0;
2. script NPK loader, obb opener, `script`, depth 0.

The first mounts `Documents/script.npk`, the official updater delta. The OBB
mount supplies base entries missing from the 987-entry patch. The active
3.23.1327 build and earlier runtime alignment inventory establish that the patch
is active, with base fallback, rather than replacing all 11,485 entries.

For this test the following loader was inserted **before** those two:

```xml
<loader name='discrete' opener='sys' root='%DOC_DIR%/dev-phase5a/script' depth='0'/>
```

The effective tested lookup order is newly mounted loose `.nxs` override, official
document updater NPK, then base OBB NPK. The loose marker replaces an existing
empty base initializer and proves its precedence over base. The official patch's
precedence comes from its configured order and the previously observed active
updated build; no proprietary patch entry was replaced to retest that separately.

There is **no default loose script loader** in the preserved configuration. The
document `script` root is an NPK mount, not an ordinary Python source directory.
An arbitrary sibling document NPK overlay is not automatically registered by
this configuration. Existing `LauncherUpdateCallback` explicitly adds a separate
launcher NPK loader for its fix package, then removes it; that path was not used.
No NPK writer or new archive format was needed for the successful override.

The `Documents/engine.xml` experiment opened successfully but did not add the
discrete loader. Its marker did not run. Bounded ARM64 config analysis found
`client.ReplaceXML` handling in 0x7687f4 and separate document config registration;
filesystem child traversal is distinct from individual attribute lookup. The
test does not establish arbitrary subtree replacement through document XML.
Changing the loose runtime root neox.xml worked and persisted across launch.

Marker target: `game_hall/__init__.nxs`, original blob 23ea6f5a. The recovered
initializer is empty, and the updater has no entry for it. Its original blob and
loose config were backed up in ignored `dev-overrides/backups`. All generated NXS
and config files stayed under `dev-overrides/generated`, never recovered-client.

The newly authored wrapper calls the client's built-in compile on project-owned
source, then EXEC_STMT. It contains only ten instructions using the existing
NeoX opcode mapping. The historical rotor encoder already existed in project
tooling. build_nxs adds marshal serialization for these fixed wrapper values and
checks the complete inverse with the established decoder. Marker success proves
this narrow wrapper on actual ARM64; it does not assert a general NeoX compiler.

See marker_evidence.txt, override_marker_test.json, native/README.md, and
../../dev-overrides/README.md for exact commands, hashes, and rollback.
