# N-Queens Blitz

[![make.fun](https://make.fun/badge/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd.svg)](https://make.fun/c/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd)
[![rank](https://make.fun/badge/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd/Akmaludien/n-queens-blitz/rank.svg)](https://make.fun/c/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd)
[![reward](https://make.fun/badge/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd/Akmaludien/n-queens-blitz/reward.svg)](https://make.fun/c/u-kiencx-n-queens-blitz-fastest-exact-solution-counter-a910d1cd)

Exact counter for N-queens placements with forbidden squares, written
for the make.fun bounty "N-Queens Blitz: Fastest Exact Solution
Counter". `main.py` reads one board (`N`, then `K`, then `K` forbidden
`r c` lines) from the single `.in` file in the input directory and
writes the exact number of placements to the matching `.out` file.

## Method

Bitmask backtracking row by row: the columns and both diagonal
families under attack are three integers, so the open squares in the
current row are one AND-NOT against that row's free mask (forbidden
squares folded in up front), and the last row is counted with a
single `bit_count`.

On top of that:

- The loop nest is unrolled for the board size by a small code
  generator: one loop level per row, all masks in local variables,
  no function calls or stack tuples in the hot path. Set-bit
  iteration goes through a precomputed mask-to-bits table.
- If the forbidden squares are mirror-symmetric (plain boards always
  are), only the left half of the first row is searched and doubled,
  plus the centre column on odd boards.
- The board is flipped or transposed when that moves forbidden
  squares earlier in the search order, so they prune higher in the
  tree; a symmetric orientation beats any asymmetric one, and
  transposing also turns top-to-bottom symmetry into the left-right
  kind the halving needs.

Verified against the known plain-board counts for N = 1..12 and
against brute-force permutation counting on hundreds of random and
symmetric forbidden boards up to 8x8.
