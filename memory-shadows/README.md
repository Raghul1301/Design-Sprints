# Memory Shadows — Writeup

**Category:** Forensics · **Difficulty:** Medium

> A memory dump captured mid-execution of a volatile implant. Nothing on disk.
> No persistence. The process tree shows an anomaly. The heap shows fragments.
> A parser is provided — something to start from.

**Flag:** `defcon{m3m0ry_f0r3ns1cs_pr0c3ss_dump}`

## Artifacts

- `parse_memdump.py` — the parser shipped with the challenge (buggy)
- `memdump.bin` — 22,676-byte custom memory dump
- `parse_memdump_fixed.py` — corrected parser used to extract the flag

## Step 1 — The bundled parser prints nothing

Running the provided parser against the dump produces an empty table:

```
$ python3 parse_memdump.py memdump.bin --list
PID      PPID     Name                 HeapSize
------------------------------------------------------------
```

That is the first shadow: the helper is lying. The hint in the prompt
("something to start from") is telling us we need to fix it.

## Step 2 — Reverse the container format

A quick look at the raw bytes shows a clear custom layout:

```
00000000  4d 45 4d 44 55 4d 50 01  00 00 00 00 00 00 00 4c   MEMDUMP........L
00000010  54 4c 45 4e 44 49 41 4e  0c 00 00 00 00 00 00 00   TLENDIAN........
...
0000007c  45 50 52 4f 43 45 53 53  04 00 00 00 00 00 00 00   EPROCESS........
0000008c  53 79 73 74 65 6d 00 ..                             System..
```

The header layout is:

| Offset | Value           | Meaning                                   |
|-------:|-----------------|-------------------------------------------|
| `0x00` | `MEMDUMP\x01`   | magic + version                           |
| `0x08` | `LTLENDIAN`     | byte-order marker (padded to 9 bytes)     |
| `0x18` | `0x0000000C`    | `n_procs = 12` (little-endian uint32)     |
| `0x7C` | `EPROCESS...`   | start of the EPROCESS table               |

Each EPROCESS block is 512 bytes:

| Offset | Field           |
|-------:|-----------------|
| `+0x00` | `b"EPROCESS"` |
| `+0x08` | `uint32 pid`  |
| `+0x0C` | `uint32 ppid` |
| `+0x10` | `char[16] name` |
| `+0x28` | `uint32 heap_size` |
| `...`   | random filler |

After the 12 EPROCESS blocks the heaps follow, each framed as:

```
HEAP_REGION\x00 | uint32 pid | uint32 size | size bytes | 64 bytes trailer
```

The stock parser has two off-by-ones:

1. `n_procs` is read from offset **26** instead of **24** (so it evaluates
   to 0 — that's why nothing prints).
2. The EPROCESS table start is hard-coded to **128**, but the file places
   it at **124**.

Correct both and the parser comes back to life. See `parse_memdump_fixed.py`.

## Step 3 — The process-tree anomaly

With the fixed parser:

```
$ python3 parse_memdump_fixed.py memdump.bin --tree
- System (pid=4, ppid=0, heap=138)
  - smss.exe (pid=348, ppid=4, heap=238)
    - csrss.exe (pid=512, ppid=348, heap=180)
    - winlogon.exe (pid=620, ppid=348, heap=146)
      - services.exe (pid=728, ppid=620, heap=128)
        - svchost.exe (pid=1024, ppid=728, heap=221)
        - svchost.exe (pid=1288, ppid=728, heap=224)
        - explorer.exe (pid=1920, ppid=728, heap=335)
          - chrome.exe (pid=2048, ppid=1920, heap=442)
          - gh0st_srv.exe (pid=3331, ppid=1920, heap=330)
            - conhost.exe (pid=3332, ppid=3331, heap=113)
      - lsass.exe (pid=736, ppid=620, heap=105)
```

Two red flags:

- `gh0st_srv.exe` is a classic name for the *Gh0st RAT* implant family.
- It is parented by `explorer.exe` (pid 1920), which is itself
  incorrectly parented by `services.exe` (pid 728). On a real Windows
  host `explorer.exe` is launched by the user's `userinit.exe`, so this
  tree already looks staged — but the real giveaway is the anomalous
  `gh0st_srv.exe` child spawning a `conhost.exe` with an unusually low
  out-of-range PID (3331/3332).

## Step 4 — Dump the implant's heap

```
$ python3 parse_memdump_fixed.py memdump.bin --dump-pid 3331
=== Heap dump for PID 3331 ===
Connection established.
Exfiltration module loaded.
Target: NERDSLAB_CTF_VAULT
Status: ACTIVE
SECRET_PAYLOAD: defcon{m3m0ry_f0r3ns1cs_pr0c3ss_dump}
C2: 185.220.101.47:443
Encrypted channel: AES-256-GCM
```

The "heap fragments" from the prompt are verbatim strings left behind by
the implant mid-execution — operator notes, target label, C2 endpoint,
cipher, and the flag.

## Flag

```
defcon{m3m0ry_f0r3ns1cs_pr0c3ss_dump}
```

## Quick replay

```bash
# Show the broken behavior (ships with the challenge).
python3 parse_memdump.py memdump.bin --list

# Use the corrected parser.
python3 parse_memdump_fixed.py memdump.bin --tree
python3 parse_memdump_fixed.py memdump.bin --dump-pid 3331
```
