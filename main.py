import binascii
import gc
import os
import zlib

TRANS_CELL = (0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15)
TRANS_TILE = (0, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15, 4, 8, 12)

GRP_A = ((1, 2, 3, 4, 6), (5, 9, 10, 13, 14), (7, 8, 11, 12, 15))
GRP_B = ((1, 2, 3, 5, 7), (6, 9, 10, 13, 14), (4, 8, 11, 12, 15))

MD = tuple(
    None
    if t == 0
    else tuple(abs((p >> 2) - ((t - 1) >> 2)) + abs((p & 3) - ((t - 1) & 3)) for p in range(16))
    for t in range(16)
)


def _group_meta(groups):
    og = [0] * 16
    osh = [0] * 16
    rg = [0] * 16
    rsh = [0] * 16
    for gid, grp in enumerate(groups):
        for slot, tile in enumerate(grp):
            sh = (4 - slot) << 2
            og[tile] = gid
            osh[tile] = sh
            rt = TRANS_TILE[tile]
            rg[rt] = gid
            rsh[rt] = sh
    return tuple(og), tuple(osh), tuple(rg), tuple(rsh)


OG_A, OSH_A, RG_A, RSH_A = _group_meta(GRP_A)
OG_B, OSH_B, RG_B, RSH_B = _group_meta(GRP_B)


def _build_moves():
    move_data = {}
    nbs_by_b = []
    for b in range(16):
        r, c = b >> 2, b & 3
        nbs = []
        if r > 0:
            nbs.append(b - 4)
        if r < 3:
            nbs.append(b + 4)
        if c > 0:
            nbs.append(b - 1)
        if c < 3:
            nbs.append(b + 1)
        nbs_by_b.append(nbs)
        sh_b = b << 2
        tb = TRANS_CELL[b]
        for nb in nbs:
            sh_nb = nb << 2
            d_o = nb ^ b
            d_r = TRANS_CELL[nb] ^ tb
            swap_tbl = tuple(0 if t == 0 else ((t << sh_nb) ^ (t << sh_b)) for t in range(16))
            md_tbl = tuple(0 if t == 0 else (MD[t][b] - MD[t][nb]) for t in range(16))
            ox_a = tuple(0 if t == 0 else (d_o << OSH_A[t]) for t in range(16))
            rx_a = tuple(0 if t == 0 else (d_r << RSH_A[t]) for t in range(16))
            ox_b = tuple(0 if t == 0 else (d_o << OSH_B[t]) for t in range(16))
            rx_b = tuple(0 if t == 0 else (d_r << RSH_B[t]) for t in range(16))
            move_data[(b, nb)] = (nb, sh_nb, swap_tbl, md_tbl, ox_a, rx_a, ox_b, rx_b)
    return tuple(
        tuple(tuple(move_data[(b, nb)] for nb in nbs_by_b[b] if nb != prev_b) for prev_b in range(17))
        for b in range(16)
    )


MOVES_BP = _build_moves()


def _load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "table.txt")
    m = 1 << 20
    with open(path, "rb") as f:
        raw = zlib.decompress(binascii.a2b_base64(f.read()), -15, 6 * m)
    return (
        raw[0:m],
        raw[m : 2 * m],
        raw[2 * m : 3 * m],
        raw[3 * m : 4 * m],
        raw[4 * m : 5 * m],
        raw[5 * m : 6 * m],
    )


def _init_indices(pos, groups):
    oi0 = oi1 = oi2 = ri0 = ri1 = ri2 = 0
    tc = TRANS_CELL
    tt = TRANS_TILE
    g0, g1, g2 = groups
    for t in g0:
        oi0 = (oi0 << 4) | pos[t]
        ri0 = (ri0 << 4) | tc[pos[tt[t]]]
    for t in g1:
        oi1 = (oi1 << 4) | pos[t]
        ri1 = (ri1 << 4) | tc[pos[tt[t]]]
    for t in g2:
        oi2 = (oi2 << 4) | pos[t]
        ri2 = (ri2 << 4) | tc[pos[tt[t]]]
    return oi0, oi1, oi2, ri0, ri1, ri2


def solve_board(cells, tA0, tA1, tA2, tB0, tB1, tB2):
    s0 = 0
    b0 = 0
    md0 = 0
    pos = [0] * 16
    for i, v in enumerate(cells):
        pos[v] = i
        s0 |= v << (i << 2)
        if v == 0:
            b0 = i
        else:
            md0 += MD[v][i]
    if md0 <= 1:
        return md0

    i0, i1, i2, r0, r1, r2 = _init_indices(pos, GRP_A)
    j0, j1, j2, s_0, s_1, s_2 = _init_indices(pos, GRP_B)
    sA = tA0[i0] + tA1[i1] + tA2[i2]
    sRA = tA0[r0] + tA1[r1] + tA2[r2]
    sB = tB0[j0] + tB1[j1] + tB2[j2]
    sRB = tB0[s_0] + tB1[s_1] + tB2[s_2]

    ex0 = sA
    if sRA > ex0:
        ex0 = sRA
    if sB > ex0:
        ex0 = sB
    if sRB > ex0:
        ex0 = sRB
    h0 = md0 + ex0

    buckets = [None] * 82
    fg0 = [[] for _ in range(h0 + 1)]
    fg0[0].append((s0, b0, 16, md0, i0, i1, i2, r0, r1, r2, j0, j1, j2, s_0, s_1, s_2, sA, sRA, sB, sRB))
    buckets[h0] = fg0
    best_g = {s0: 0}
    best_get = best_g.get
    ogA = OG_A
    rgA = RG_A
    ogB = OG_B
    rgB = RG_B
    moves_bp = MOVES_BP

    for f in range(h0, 82, 2):
        fg = buckets[f]
        if fg is None:
            continue
        buckets[f] = None
        g = f
        while g >= 0:
            stack = fg[g]
            if not stack:
                g -= 1
                continue
            ng = g + 1
            fg_ng = fg[ng] if ng <= f else None
            while stack:
                (
                    u, b, prev_b, md,
                    i0, i1, i2, r0, r1, r2,
                    j0, j1, j2, s_0, s_1, s_2,
                    sA, sRA, sB, sRB,
                ) = stack.pop()
                if best_g[u] < g:
                    continue
                pushed = False
                for nb, sh_nb, swap_tbl, md_tbl, oxA, rxA, oxB, rxB in moves_bp[b][prev_b]:
                    t = (u >> sh_nb) & 15
                    v = u ^ swap_tbl[t]
                    if best_get(v, 99) <= ng:
                        continue
                    best_g[v] = ng
                    nmd = md + md_tbl[t]
                    if nmd <= 1:
                        if not nmd:
                            return ng
                        if ng + 1 <= f:
                            return ng + 1

                    go = ogA[t]
                    if not go:
                        ni0 = i0 ^ oxA[t]; ni1 = i1; ni2 = i2
                        nsA = sA + tA0[ni0] - tA0[i0]
                    elif go == 1:
                        ni0 = i0; ni1 = i1 ^ oxA[t]; ni2 = i2
                        nsA = sA + tA1[ni1] - tA1[i1]
                    else:
                        ni0 = i0; ni1 = i1; ni2 = i2 ^ oxA[t]
                        nsA = sA + tA2[ni2] - tA2[i2]

                    gr = rgA[t]
                    if not gr:
                        nr0 = r0 ^ rxA[t]; nr1 = r1; nr2 = r2
                        nsRA = sRA + tA0[nr0] - tA0[r0]
                    elif gr == 1:
                        nr0 = r0; nr1 = r1 ^ rxA[t]; nr2 = r2
                        nsRA = sRA + tA1[nr1] - tA1[r1]
                    else:
                        nr0 = r0; nr1 = r1; nr2 = r2 ^ rxA[t]
                        nsRA = sRA + tA2[nr2] - tA2[r2]

                    gbo = ogB[t]
                    if not gbo:
                        nj0 = j0 ^ oxB[t]; nj1 = j1; nj2 = j2
                        nsB = sB + tB0[nj0] - tB0[j0]
                    elif gbo == 1:
                        nj0 = j0; nj1 = j1 ^ oxB[t]; nj2 = j2
                        nsB = sB + tB1[nj1] - tB1[j1]
                    else:
                        nj0 = j0; nj1 = j1; nj2 = j2 ^ oxB[t]
                        nsB = sB + tB2[nj2] - tB2[j2]

                    gbr = rgB[t]
                    if not gbr:
                        ns0 = s_0 ^ rxB[t]; ns1 = s_1; ns2 = s_2
                        nsRB = sRB + tB0[ns0] - tB0[s_0]
                    elif gbr == 1:
                        ns0 = s_0; ns1 = s_1 ^ rxB[t]; ns2 = s_2
                        nsRB = sRB + tB1[ns1] - tB1[s_1]
                    else:
                        ns0 = s_0; ns1 = s_1; ns2 = s_2 ^ rxB[t]
                        nsRB = sRB + tB2[ns2] - tB2[s_2]

                    ex = nsA
                    if nsRA > ex:
                        ex = nsRA
                    if nsB > ex:
                        ex = nsB
                    if nsRB > ex:
                        ex = nsRB

                    nf = ng + nmd + ex
                    if nf <= f:
                        fg_ng.append(
                            (v, nb, b, nmd, ni0, ni1, ni2, nr0, nr1, nr2, nj0, nj1, nj2, ns0, ns1, ns2, nsA, nsRA, nsB, nsRB)
                        )
                        pushed = True
                    elif nf <= 80:
                        bf = buckets[nf]
                        if bf is None:
                            bf = [[] for _ in range(nf + 1)]
                            buckets[nf] = bf
                        bf[ng].append(
                            (v, nb, b, nmd, ni0, ni1, ni2, nr0, nr1, nr2, nj0, nj1, nj2, ns0, ns1, ns2, nsA, nsRA, nsB, nsRB)
                        )
                if pushed:
                    g = ng
                    break
            else:
                g -= 1
    return -1


def main():
    gc.disable()
    tA0, tA1, tA2, tB0, tB1, tB2 = _load_tables()

    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

    entries = sorted(os.listdir(in_dir))
    in_files = [name for name in entries if name.endswith(".in")]
    fname = in_files[0] if in_files else entries[0]
    in_path = os.path.join(in_dir, fname)

    with open(in_path, "r", encoding="utf-8") as f:
        tokens = f.read().split()

    out_lines = []
    n = len(tokens)
    for off in range(0, n, 16):
        cells = tuple(int(x) for x in tokens[off : off + 16])
        out_lines.append(str(solve_board(cells, tA0, tA1, tA2, tB0, tB1, tB2)))

    out_name = (fname[:-3] + ".out") if fname.endswith(".in") else (fname + ".out")
    out_path = os.path.join(out_dir, out_name)
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out_lines) + "\n")


if __name__ == "__main__":
    main()
