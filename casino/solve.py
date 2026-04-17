#!/usr/bin/env python3
import socket, sys, time, re
from olll import reduction

A = 6364136223846793005
C = 1442695040888963407
M = 2**64

HOST = "crypto.labs.nerdslab.in"
PORT = 6767

def solve_lcg(ys):
    """Recover low 40 bits of s_0 given truncated outputs y_i = s_i >> 40."""
    n_eqs = len(ys) - 1
    T = [1]
    S = [0]
    for _ in range(len(ys)):
        T.append((T[-1] * A) % M)
        S.append((S[-1] * A + C) % M)
    Ls = []
    for n in range(len(ys)):
        L = (T[n] * (ys[0] << 40) + S[n] - (ys[n] << 40)) % M
        Ls.append(L)
    dim = n_eqs + 2
    basis = []
    for i in range(n_eqs):
        row = [0] * dim
        row[i] = M
        basis.append(row)
    row = [T[i+1] for i in range(n_eqs)] + [1, 0]
    basis.append(row)
    row = [Ls[i+1] for i in range(n_eqs)] + [0, 1]
    basis.append(row)
    reduced = reduction(basis, 0.75)
    for v in reduced:
        if v[-1] == 0:
            continue
        for candidate in [v[-2], -v[-2]]:
            sign = 1 if v[-1] > 0 else -1
            cand = candidate * sign
            if 0 <= cand < 2**40:
                s0 = (ys[0] << 40) + cand
                state = s0
                ok = True
                for n in range(len(ys)):
                    if (state >> 40) != ys[n]:
                        ok = False
                        break
                    state = (state * A + C) % M
                if ok:
                    return s0
    return None


class Conn:
    def __init__(self, host, port):
        self.s = socket.socket()
        self.s.settimeout(20)
        self.s.connect((host, port))
        self.buf = b""

    def recv_until(self, pattern=b"> "):
        while pattern not in self.buf:
            chunk = self.s.recv(4096)
            if not chunk:
                break
            self.buf += chunk
        idx = self.buf.find(pattern)
        if idx == -1:
            out = self.buf
            self.buf = b""
            return out
        out = self.buf[:idx + len(pattern)]
        self.buf = self.buf[idx + len(pattern):]
        return out

    def send(self, data):
        if isinstance(data, str):
            data = data.encode()
        self.s.sendall(data)


def parse_roll(text):
    m = re.search(r"\[ROLL\] \[(\d+)\] \* \[(\d+)\] = (\d+)", text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def blocks_from_digits(digits_groups):
    """digits_groups: list of lists of base-36 digits (MSB-first)."""
    blocks = []
    for g in digits_groups:
        val = 0
        for d in g:
            val = val * 36 + d
        blocks.append(val)
    return blocks


def main():
    c = Conn(HOST, PORT)

    c.recv_until(b"> ")

    # Groups of digits per block. First group in-progress (no notice yet).
    groups = [[]]
    total_rolls = 0
    balance = 200

    # Play table bets until we have at least 7 notices -> 7 full blocks
    NEEDED_NOTICES = 7

    notices_seen = 0

    print(f"[+] starting table bets (need {NEEDED_NOTICES} notices)")
    while notices_seen < NEEDED_NOTICES:
        c.send("1\n")
        c.recv_until(b"'exit': ")
        c.send("even\n")
        resp = c.recv_until(b"> ").decode(errors='replace')
        had_notice = "Dealer scoops up the dice" in resp
        r = parse_roll(resp)
        if r is None:
            print("[-] no roll parsed! resp:", resp)
            break
        face_a, face_b, product = r
        raw_val = (face_a - 1) * 6 + (face_b - 1)
        total_rolls += 1
        if had_notice:
            notices_seen += 1
            groups.append([])
            print(f"[.] NOTICE #{notices_seen}")
        groups[-1].append(raw_val)
        # update balance based on actual game
        won = ("Nice roll" in resp)
        balance += (-2 + 10) if won else (-2 - 3)
        bal_m = re.search(r"\[Balance: \$([\-\d]+)\]", resp)
        if bal_m:
            balance = int(bal_m.group(1))
        if total_rolls % 5 == 0:
            print(f"[.] rolls={total_rolls} notices={notices_seen} bal={balance}")

    print(f"[+] rolls={total_rolls} notices={notices_seen} bal={balance}")

    # The completed groups are groups[0 .. notices_seen-1] (but be careful: groups[0] is first block).
    # Each notice increments notices_seen after a new block starts; so:
    # - groups[0]: block_1 digits (MSB first). Complete once notice #1 happens.
    # - After notice_seen = NEEDED_NOTICES, we have NEEDED_NOTICES full blocks in groups[0:NEEDED_NOTICES], and groups[-1] is partial block #(NEEDED_NOTICES+1).
    complete_groups = groups[:notices_seen]
    partial_group = groups[notices_seen]
    full_blocks = blocks_from_digits(complete_groups)
    print(f"[+] full_blocks = {full_blocks}")
    print(f"[+] partial (in-progress) digits = {partial_group}")

    # Solve LCG state from first 6 full blocks
    ys = full_blocks[:6]
    s0 = solve_lcg(ys)
    if s0 is None:
        print("[-] LCG recovery failed")
        return
    print(f"[+] recovered s_0 = {s0:#x}")

    # Validate against remaining full blocks
    state = s0
    for i, y in enumerate(full_blocks):
        pred = state >> 40
        if pred != y:
            print(f"[-] mismatch block {i}: pred={pred} actual={y}")
            return
        state = (state * A + C) % M

    # After the loop, state = s_{notices_seen} which equals the seed right after
    # producing the (notices_seen+1)th block. state >> 40 is exactly that block's value.
    current_block = state >> 40
    current_digits = encode_stream(current_block)  # LSB first

    print(f"[+] current_block (block #{notices_seen+1}) predicted = {current_block}")
    print(f"[+] its digit list (LSB first) = {current_digits}")

    # partial_group has some digits already popped (MSB first, i.e., from end of current_digits).
    # Verify they match the end of current_digits reversed.
    already_popped_count = len(partial_group)
    expected_popped = list(reversed(current_digits))[:already_popped_count]
    if expected_popped != partial_group:
        print(f"[-] partial mismatch! expected {expected_popped}, got {partial_group}")
        return
    print("[+] partial block verified.")

    remaining_digits_in_current = current_digits[:len(current_digits) - already_popped_count]
    # These are LSB-first still; next pops take from end.

    # Now simulate the forward entropy buffer starting with remaining_digits_in_current as current buffer.
    buffer = list(remaining_digits_in_current)
    lcg_state = state

    def next_raw_val():
        nonlocal buffer, lcg_state
        if not buffer:
            lcg_state = (lcg_state * A + C) % M
            blk = lcg_state >> 40
            buffer = encode_stream(blk)
        return buffer.pop()

    # Strategy:
    # 1. Play a few more table bets with correct guesses to safely accumulate > $500 for VIP pass.
    #    Each correct bet: -2 + 10 = +8.
    # 2. Buy VIP pass ($500). Need balance >= 500.
    # 3. Play VIP bet correctly (-100 + 100000 = +99900).
    # 4. Keep VIP betting until balance >= 1,000,000.
    # 5. Buy flag.

    # Do table bets until we have >= 502 (leave buffer). Each roll is +8 (correct guess).
    need_for_vip_pass = 602
    while balance < need_for_vip_pass:
        raw_val = next_raw_val()
        face_a = raw_val // 6 + 1
        face_b = raw_val % 6 + 1
        product = face_a * face_b
        guess = 'odd' if product % 2 != 0 else 'even'
        c.send("1\n")
        c.recv_until(b"'exit': ")
        c.send(guess + "\n")
        resp = c.recv_until(b"> ").decode(errors='replace')
        r = parse_roll(resp)
        if r is None:
            print("[-] roll parse fail", resp); return
        actual = r
        if actual != (face_a, face_b, product):
            print(f"[-] prediction mismatch! expected {(face_a,face_b,product)} got {actual}")
            return
        if "Nice roll" not in resp:
            print(f"[-] lost despite correct guess?!"); return
        bal_m = re.search(r"\[Balance: \$([\-\d]+)\]", resp)
        if bal_m:
            balance = int(bal_m.group(1))
        print(f"[+] won table: roll {face_a}*{face_b}={product} guess={guess} bal={balance}")

    # Buy VIP pass
    print("[+] buying VIP pass")
    c.send("3\n")
    c.recv_until(b"'exit': ")
    c.send("1\n")
    resp = c.recv_until(b"> ").decode(errors='replace')
    print(resp)
    bal_m = re.search(r"\[Balance: \$([\-\d]+)\]", resp)
    if bal_m:
        balance = int(bal_m.group(1))

    # Keep VIP betting until >= 1,000,000
    while balance < 1_000_000:
        raw_val = next_raw_val()
        face_a = raw_val // 6 + 1
        face_b = raw_val % 6 + 1
        product = face_a * face_b
        c.send("2\n")
        c.recv_until(b"'exit': ")
        c.send(str(product) + "\n")
        resp = c.recv_until(b"> ").decode(errors='replace')
        r = parse_roll(resp)
        if r is None:
            print("[-] VIP parse fail", resp); return
        actual = r
        if actual != (face_a, face_b, product):
            print(f"[-] VIP mismatch! expected {(face_a,face_b,product)} got {actual}")
            return
        if "JACKPOT" not in resp:
            print("[-] VIP miss despite correct guess:", resp); return
        bal_m = re.search(r"\[Balance: \$([\-\d]+)\]", resp)
        if bal_m:
            balance = int(bal_m.group(1))
        print(f"[+] VIP win roll {face_a}*{face_b}={product} bal={balance}")

    # Buy flag
    print("[+] buying flag")
    c.send("3\n")
    c.recv_until(b"'exit': ")
    c.send("2\n")
    final = b""
    c.s.settimeout(8)
    try:
        while True:
            chunk = c.s.recv(8192)
            if not chunk:
                break
            final += chunk
    except Exception:
        pass
    print(final.decode(errors='replace'))


def encode_stream(data, chunk_size=36):
    # LSB-first list
    if data < chunk_size:
        return [data]
    return [data % chunk_size] + encode_stream(data // chunk_size, chunk_size)


if __name__ == "__main__":
    main()
