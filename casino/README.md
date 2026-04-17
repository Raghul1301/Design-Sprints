# The High Roller's Gambit

Crypto challenge: `nc crypto.labs.nerdslab.in 6767`.

## Vulnerability

`casino.py` builds a "secure" entropy provider around a truncated LCG with
public constants:

```
M = 2**64
A = 6364136223846793005
C = 1442695040888963407
state <- A*state + C (mod M)
output = state >> 40     # 24-bit truncation
```

Each output block is then base-36 encoded (least-significant digit first)
into `entropy_buffer`, and `draw_faces` pops digits from the end
(most-significant digit first). Two dice faces are derived from a single
base-36 digit as `face_a = d//6 + 1`, `face_b = d%6 + 1`, so each visible
roll leaks one full base-36 digit of an LCG output.

A "dealer scoops up" notice is printed every time the buffer is refilled,
which makes it trivial to split the stream into individual 24-bit LCG
outputs. Collect ~6 full 24-bit outputs, then run a standard
truncated-LCG lattice attack (Frieze/Hastad/Shamir) to recover the
40 hidden low bits of the state. From that point on, every future roll
can be predicted exactly, so the VIP "guess the exact product" table
becomes a printing press.

## Exploitation flow

1. Play table bets (always guessing `even`, which wins for 3/4 of
   all (face_a, face_b) pairs), logging every roll and every notice.
2. Keep going until 7 full blocks are observed.
3. Use LLL on a lattice encoding the truncated-LCG equations to recover
   the low 40 bits of the first block's internal state. Verify against
   the remaining captured blocks.
4. Keep playing safe table bets (now with correct guesses every time)
   until balance ≥ $600.
5. Buy the VIP pass ($500).
6. At the VIP table, predict the exact product each roll until the
   balance exceeds $1,000,000.
7. Buy the flag.

## Running

```
pip install olll
python3 solve.py
```

## Flag

`defcon{pr3d1ct4ble_r4nd0mn4s5}`
