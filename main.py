"""Exact N-Queens counter with forbidden squares, built for speed.

The search is the classic bitmask backtracking, row by row: three
integers hold the columns and the two diagonals already under attack,
so the squares a queen may take in the current row are one AND-NOT
away, and the last row is counted with a single bit_count instead of
being searched.  Each row's forbidden squares are folded into a
per-row "free" mask before the search starts.

Three things make it faster than a plain recursive search:

* The nested loops are unrolled for the board size at hand.  A small
  generated function has one loop level per row and keeps every
  level's masks in local variables, so there are no function calls,
  no stack tuples and no list indexing in the hot path.  Iterating
  the set bits of the available mask goes through a precomputed
  table from mask to tuple of bits, which beats extracting the low
  bit by hand in CPython.

* When the forbidden squares are symmetric under a left-right mirror
  (the plain board always is), only the left half of the first row
  is searched and doubled, plus the centre column on odd boards.

* The board may be flipped top-to-bottom or transposed without
  changing the count.  Among those orientations the one that puts
  the forbidden squares earliest in the search order is used, so
  they prune the tree as high up as possible; a symmetric
  orientation is preferred over any asymmetric one, since halving
  the first row beats early pruning.  A board whose forbidden
  squares are symmetric top-to-bottom becomes left-right symmetric
  after transposing, so both kinds of symmetry are caught.
"""

import os


def _bits_table(n):
    """BITS[m] = tuple of the set bits of m, for every n-bit mask m."""
    bits = [()] * (1 << n)
    for m in range(1, 1 << n):
        low = m & -m
        bits[m] = bits[m ^ low] + (low,)
    return bits


def _unrolled(n, symmetric):
    """Generate the search function for an n by n board.

    The generated function takes the n free-row masks as separate
    arguments f0..f(n-1).  Level i computes av{i}, the squares still
    open in row i, and for each chosen bit derives c{i} (columns in
    use), e{i} (one diagonal family, shifted left for the next row)
    and g{i} (the other family, shifted right).  With symmetric=True
    the first row is restricted to its left half and the subtotal is
    doubled, with the centre column of an odd board added once.
    """
    lines = []
    params = ", ".join("f%d" % i for i in range(n))
    lines.append("def solve(%s, BITS=BITS):" % params)
    lines.append("    total = 0")

    def emit(first_row_avail, acc, indent):
        # Emit levels 0..n-1 accumulating into variable acc, where
        # first_row_avail is the expression for row 0's open squares.
        for i in range(n):
            if i == 0:
                lines.append("%sav0 = %s" % (indent, first_row_avail))
            else:
                lines.append(
                    "%sav%d = f%d & ~(c%d | e%d | g%d)"
                    % (indent, i, i, i - 1, i - 1, i - 1)
                )
            if i == n - 1:
                lines.append("%s%s += av%d.bit_count()" % (indent, acc, i))
                break
            lines.append("%sfor bit%d in BITS[av%d]:" % (indent, i, i))
            indent += "    "
            if i == 0:
                lines.append("%sc0 = bit0; e0 = bit0 << 1; g0 = bit0 >> 1" % indent)
            else:
                lines.append(
                    "%sc%d = c%d | bit%d; e%d = (e%d | bit%d) << 1; "
                    "g%d = (g%d | bit%d) >> 1"
                    % (indent, i, i - 1, i, i, i - 1, i, i, i - 1, i)
                )

    if symmetric:
        half = n // 2
        left_mask = (1 << half) - 1
        lines.append("    sub = 0")
        emit("f0 & %d" % left_mask, "sub", "    ")
        lines.append("    total = sub * 2")
        if n % 2:
            centre = 1 << half
            lines.append("    if f0 & %d:" % centre)
            # Row 0 is fixed to the centre column; emit rows 1.. by
            # seeding the level-0 masks and starting the loop nest
            # one level down.  Reuse emit with a first row whose
            # only open square is the centre: the loop runs once.
            emit(str(centre), "total", "        ")
    else:
        emit("f0", "total", "    ")
    lines.append("    return total")
    namespace = {"BITS": _bits_table(n)}
    exec("\n".join(lines), namespace)
    return namespace["solve"]


def count(n, cells):
    """Number of N-queens placements avoiding the forbidden cells."""
    if n == 1:
        return 0 if cells else 1
    full = (1 << n) - 1
    weights = [0.5 ** r for r in range(n)]

    # The four orientations that keep rows as the search order:
    # as-is, flipped top-to-bottom, transposed, transposed+flipped.
    # Each is a list of forbidden masks per row plus the cell set,
    # for the mirror-symmetry test.
    best_symmetric = None  # (early score, free masks)
    best_plain = None
    for transpose in (False, True):
        for flip in (False, True):
            masks = [0] * n
            placed = set()
            for r, c in cells:
                rr, cc = (c, r) if transpose else (r, c)
                if flip:
                    rr = n - 1 - rr
                masks[rr] |= 1 << cc
                placed.add((rr, cc))
            # Forbidden squares early in the search prune highest.
            score = 0.0
            for r in range(n):
                score += weights[r] * masks[r].bit_count()
            free = [full & ~m for m in masks]
            symmetric = all((r, n - 1 - c) in placed for r, c in placed)
            if symmetric:
                if best_symmetric is None or score > best_symmetric[0]:
                    best_symmetric = (score, free)
            elif best_plain is None or score > best_plain[0]:
                best_plain = (score, free)

    if best_symmetric is not None:
        return _unrolled(n, True)(*best_symmetric[1])
    return _unrolled(n, False)(*best_plain[1])


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(input_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(input_dir, name), "rb") as fh:
        numbers = list(map(int, fh.read().split()))
    n, k = numbers[0], numbers[1]
    cells = [(numbers[2 + 2 * i], numbers[3 + 2 * i]) for i in range(k)]
    answer = count(n, cells)
    os.makedirs(output_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(output_dir, out_name), "w") as fh:
        fh.write("%d\n" % answer)


if __name__ == "__main__":
    main()
