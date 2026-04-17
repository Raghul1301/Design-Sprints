#!/usr/bin/env python3
"""
Helper tool: parse the MEMDUMP format and list processes.
Players use this to list processes and identify the suspicious one.
They must then use --dump-pid to dump the process heap.
"""
import sys, struct, argparse

def read_processes(data):
    if data[:8] != b"MEMDUMP\x01":
        print("Error: not a valid MEMDUMP file", file=sys.stderr)
        sys.exit(1)
    n_procs = struct.unpack_from('<I', data, 26)[0]
    procs = []
    offset = 128  # after header
    for _ in range(n_procs):
        block = data[offset:offset+512]
        if block[:8] != b"EPROCESS":
            break
        pid  = struct.unpack_from('<I', block, 8)[0]
        ppid = struct.unpack_from('<I', block, 12)[0]
        name = block[16:32].rstrip(b'\x00').decode(errors='replace')
        heap_size = struct.unpack_from('<I', block, 40)[0]
        procs.append({'pid': pid, 'ppid': ppid, 'name': name, 'heap_size': heap_size})
        offset += 512
    return procs, offset

def read_heaps(data, procs, header_end):
    heaps = {}
    offset = header_end + len(procs) * 512
    for proc in procs:
        if offset >= len(data): break
        header_sig = data[offset:offset+12]
        if header_sig != b"HEAP_REGION\x00": break
        pid = struct.unpack_from('<I', data, offset+12)[0]
        size = struct.unpack_from('<I', data, offset+16)[0]
        heap_data = data[offset+20:offset+20+size]
        heaps[pid] = heap_data
        offset += 20 + size + 64  # +64 for trailing noise
    return heaps

def main():
    p = argparse.ArgumentParser(description="MEMDUMP parser")
    p.add_argument("dumpfile")
    p.add_argument("--dump-pid", type=int, help="Dump strings from process heap")
    p.add_argument("--list", action="store_true", help="List all processes")
    args = p.parse_args()

    data = open(args.dumpfile, "rb").read()
    procs, header_end = read_processes(data)
    heaps = read_heaps(data, procs, header_end)

    if args.list or not args.dump_pid:
        print(f"{'PID':<8} {'PPID':<8} {'Name':<20} {'HeapSize'}")
        print("-" * 60)
        for proc in procs:
            print(f"{proc['pid']:<8} {proc['ppid']:<8} {proc['name']:<20} {proc['heap_size']}")

    if args.dump_pid:
        heap = heaps.get(args.dump_pid)
        if not heap:
            print(f"No heap data for PID {args.dump_pid}")
            sys.exit(1)
        print(f"\n=== Heap dump for PID {args.dump_pid} ===")
        # Print null-terminated strings
        for s in heap.split(b'\x00'):
            s = s.strip()
            if len(s) >= 4:
                print(s.decode(errors='replace'))

if __name__ == "__main__":
    main()
