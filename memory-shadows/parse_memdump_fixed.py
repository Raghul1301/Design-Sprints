#!/usr/bin/env python3
"""
Fixed MEMDUMP parser for the "Memory Shadows" challenge.

The original parser that ships with the challenge (parse_memdump.py) silently
returns an empty list of processes and never prints any heap.  That is because
its on-disk layout assumptions do not match the real format of memdump.bin.

Layout of memdump.bin (reverse engineered by reading the raw bytes):

    Offset 0x00 : b"MEMDUMP\x01"              (8 bytes magic + version)
    Offset 0x08 : b"LTLENDIAN"                (9 bytes, padded)
    Offset 0x18 : uint32 little-endian        -> number of EPROCESS blocks (= 12)
    Offset 0x7C : first EPROCESS block starts (note: 0x7C == 124, NOT 128)
    Each EPROCESS block is 512 bytes with layout:
        +0x00 : b"EPROCESS"                   (8 bytes)
        +0x08 : uint32 pid
        +0x0C : uint32 ppid
        +0x10 : char[16] image name (NUL padded)
        +0x28 : uint32 heap_size
        ...   : rest is random filler noise

After the 12 EPROCESS blocks, each process heap is stored as:
        +0x00 : b"HEAP_REGION\x00"            (12 bytes)
        +0x0C : uint32 pid
        +0x10 : uint32 size
        +0x14 : <size> bytes of heap data
        +0x14+size : 64 bytes of trailing noise

The stock parser has two off-by-one mistakes:
    1. It reads n_procs from offset 26 instead of 24.
    2. It assumes the EPROCESS table starts at offset 128 instead of 124.

Both bugs together mean the player sees "no processes" until they actually
read the file bytes.  Fixing the offsets immediately reveals an anomaly in
the process tree (a gh0st_srv.exe with PPID = explorer.exe and a child
conhost.exe with an unusual PID range of 3331-3332), and dumping that
heap yields the flag.
"""
import sys
import struct
import argparse


MAGIC = b"MEMDUMP\x01"
HEADER_END = 124
EPROC_SIZE = 512
HEAP_TRAILER = 64


def read_processes(data):
    if data[:8] != MAGIC:
        print("Error: not a valid MEMDUMP file", file=sys.stderr)
        sys.exit(1)

    n_procs = struct.unpack_from("<I", data, 24)[0]
    procs = []
    offset = HEADER_END
    for _ in range(n_procs):
        block = data[offset:offset + EPROC_SIZE]
        if block[:8] != b"EPROCESS":
            break
        pid = struct.unpack_from("<I", block, 8)[0]
        ppid = struct.unpack_from("<I", block, 12)[0]
        name = block[16:32].rstrip(b"\x00").decode(errors="replace")
        heap_size = struct.unpack_from("<I", block, 40)[0]
        procs.append({
            "pid": pid,
            "ppid": ppid,
            "name": name,
            "heap_size": heap_size,
        })
        offset += EPROC_SIZE
    return procs, offset


def read_heaps(data, procs, header_end):
    heaps = {}
    offset = header_end
    for _ in procs:
        if offset >= len(data):
            break
        if data[offset:offset + 12] != b"HEAP_REGION\x00":
            break
        pid = struct.unpack_from("<I", data, offset + 12)[0]
        size = struct.unpack_from("<I", data, offset + 16)[0]
        heap_data = data[offset + 20:offset + 20 + size]
        heaps[pid] = heap_data
        offset += 20 + size + HEAP_TRAILER
    return heaps


def print_tree(procs):
    by_ppid = {}
    for p in procs:
        by_ppid.setdefault(p["ppid"], []).append(p)
    known_pids = {p["pid"] for p in procs}

    def walk(pid, depth):
        for p in by_ppid.get(pid, []):
            marker = "  " * depth
            print(f"{marker}- {p['name']} (pid={p['pid']}, ppid={p['ppid']}, heap={p['heap_size']})")
            walk(p["pid"], depth + 1)

    roots = [p["ppid"] for p in procs if p["ppid"] not in known_pids]
    for root in sorted(set(roots)):
        walk(root, 0)


def main():
    p = argparse.ArgumentParser(description="Fixed MEMDUMP parser")
    p.add_argument("dumpfile")
    p.add_argument("--dump-pid", type=int, help="Dump strings from process heap")
    p.add_argument("--list", action="store_true", help="List all processes")
    p.add_argument("--tree", action="store_true", help="Show process tree")
    p.add_argument("--all-heaps", action="store_true", help="Print strings from every heap")
    args = p.parse_args()

    with open(args.dumpfile, "rb") as f:
        data = f.read()

    procs, header_end = read_processes(data)
    heaps = read_heaps(data, procs, header_end)

    if args.list or (not args.dump_pid and not args.tree and not args.all_heaps):
        print(f"{'PID':<8} {'PPID':<8} {'Name':<20} {'HeapSize'}")
        print("-" * 60)
        for proc in procs:
            print(f"{proc['pid']:<8} {proc['ppid']:<8} {proc['name']:<20} {proc['heap_size']}")

    if args.tree:
        print("\n=== Process tree ===")
        print_tree(procs)

    def dump(pid):
        heap = heaps.get(pid)
        if not heap:
            print(f"No heap data for PID {pid}")
            return
        print(f"\n=== Heap dump for PID {pid} ===")
        for s in heap.split(b"\x00"):
            s = s.strip()
            if len(s) >= 4:
                print(s.decode(errors="replace"))

    if args.dump_pid:
        dump(args.dump_pid)

    if args.all_heaps:
        for p in procs:
            dump(p["pid"])


if __name__ == "__main__":
    main()
