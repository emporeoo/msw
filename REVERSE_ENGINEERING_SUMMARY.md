# Marvel Super War — Reverse Engineering Progress & Technical Summary

## 1. Executive Summary

This document details the reverse engineering progress, findings, toolchain adaptations, and technical discoveries made on **MARVEL Super War** (`com.netease.g104na.gb`).

---

## 2. Game Engine & Runtime Identification

### Initial Finding: Not a Unity Game
* The investigation began by searching for `libil2cpp.so` and `global-metadata.dat`.
* Neither file exists in the package; tools designed for Unity (such as `Il2CppDumper`) are **not applicable**.

### Actual Engine Architecture
* **Engine:** NetEase's in-house **NeoX Engine** (PPG3D), configured via [`extracted-apk/assets/neox.xml`](extracted-apk/assets/neox.xml).
* **Core Native Libraries:** Located in [`extracted-apk/lib/arm64-v8a/`](extracted-apk/lib/arm64-v8a/):
  * `libclient.so` (core game runtime & NeoX Python embedding)
  * `libNgModules.so` (NeoX engine modules)
* **Embedded Scripting Runtime:** **Python 2.7.3**
  * Discovered directly via debug strings in `libclient.so`:
    ```
    F:\common\neox_conan\python\2.7.3\G104\stable\source\Objects\dictobject.c
    ```
  * Game project internal code: `G104`.
* **Script Storage:** Compiled game scripts are packaged in [`extracted-obb/script.npk`](extracted-obb/script.npk).

---

## 3. Toolchain Adaptation: `denpk2` Patching & Extraction

The archive `script.npk` was unpacked using a patched version of [`denpk2`](tools/denpk2/).

### Upstream Issues Resolved
1. **Missing Private Dependency (`pytools`):**
   * Upstream `Cargo.toml` referenced `pytools = { path = "../pytools" }`, an uncommitted local crate meant for Python 3.11 bytecode manipulation in *Identity V*. Removed in favor of pure extraction.
2. **Windows Platform Incompatibility:**
   * [`src/mmap.rs`](tools/denpk2/src/mmap.rs) had an unconditional Unix import (`use std::os::fd::AsRawFd;`). Added `#[cfg(target_os = "linux")]` guard.
3. **Archive Magic Byte Mismatch:**
   * `denpk2` hardcoded `0x4B50584E` (`NXPK`). Marvel Super War uses `0x4B505845` (`EXPK`). Updated [`src/npk.rs`](tools/denpk2/src/npk.rs) to accept both.
4. **Extraction Pipeline:**
   * Reworked [`src/main.rs`](tools/denpk2/src/main.rs) to directly unpack all entries into `./extracted/blobs/<id>.bin` and gracefully handle malformed stream edge cases.

### Extraction Result
* **Command:** `cargo run --release -- ..\..\extracted-obb\script.npk`
* **Output Path:** [`D:\projects\superwar\tools\denpk2\extracted\blobs\`](tools/denpk2/extracted/blobs)
* **Total Extracted Files:** **11,485 unique files** (out of 11,488 archive entries).

---

## 4. Script Format & Cryptographic Analysis

### 4.1 Filename Hashing (Murmur3)
* The unpacked files do not retain plaintext virtual paths; they are named by their 32-bit hex hash.
* Hashing verification confirmed that filenames are **Murmur3_x86_32** hashes (seed `0x9747B28C`):

| Hash / Filename | Resolved Virtual Path | File Size | Header Prefix | Purpose |
|---|---|---|---|---|
| `f416002a.bin` | `redirect.nxs` | 1,165 B | `CF C3` | Engine script bootstrap & loader hook |
| `95aebfc2.bin` | `__init__.nxs` | 176 B | `AA 5B` | Python package init |
| `ba668dfa.bin` | `game.nxs` | 2,916 B | `AA 5B` | Game logic initialization |

### 4.2 File Header Classification
Across all 11,485 files, only two distinct 2-byte prefixes exist:
1. **`f416002a.bin` (`redirect.nxs`):** Starts with `CF C3 88 4C ...`
   * **Shannon Entropy:** `7.8169 / 8.0000` (encrypted end-to-end).
   * **Repeating n-grams:** 0.
   * **Readable ASCII:** None.
2. **All other 11,484 files:** Start with `AA 5B ...`
   * Uniformly encrypted NetEase Python bytecode payloads.

### 4.3 Engine Cryptography Architecture
* **`libclient.so` Analysis:**
  * Active symbols: `initrotor`, `rotor.rotor`, `newrotor`, `setkey`, `encryptmore`, `decryptmore`.
  * NetEase NeoX 2.7.3 utilizes Python's legacy **`rotor`** stream cipher alongside custom byte substitution and `zlib` compression.
* **The Bootstrap Mechanism:**
  * Native function at string offset `0x01e7232e` (`neox::python`) loads and decrypts `redirect.nxs` (`f416002a.bin`).
  * `redirect.nxs` executes inside the embedded Python runtime, registers an import hook (`sys.meta_path`), and decrypts all subsequent `AA 5B` files on-the-fly using the `rotor` module and custom opcode mapping.

---

## 5. Reverse Engineering Roadmap (historical, completed)

> **Historical.** This roadmap and the action items below describe the early script-decryption
> stage, which is **complete**: the native loader was analysed, `redirect.nxs` and the rotor/opcode
> mapping were recovered, and the batch pipeline now recovers 11,484/11,485 original and
> 988/988 revival sources. The content is kept unchanged for context. Current work and next
> actions are in [HANDOFF.md](HANDOFF.md) and [ROADMAP.md](ROADMAP.md).

```mermaid
flowchart TD
    A["f416002a.bin (redirect.nxs)"] --> B["Analyze Native Loader in libclient.so (0x01e7232e)"]
    B --> C["Decrypt redirect.nxs to Python 2.7 Bytecode"]
    C --> D["Extract Rotor Key & Opcode Translation Table"]
    D --> E["Batch Decrypt 11,484 'AA 5B' Blobs to .pyc"]
    E --> F["Decompile with uncompyle6 / pycdc to .py Source"]
```

### Next Immediate Action Items (historical, completed; not current):
1. **Native Loader Analysis:** Disassemble/decompile the `neox::python` initialization function in `libclient.so` referencing `redirect.nxs` to retrieve the primary decryption routine/key.
2. **Decrypt `redirect.nxs`:** Obtain the plaintext bootstrap script to read the exact rotor initialization string (`rotor.newrotor(...)`) and opcode mapping dictionary.
3. **Batch Pipeline:** Build an automated unpacker to restore original file paths, decrypt all blobs, apply the opcode fix, and decompile into Python sources.
