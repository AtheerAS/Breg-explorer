"""Pass 2: statistics for the Breg marker report, from the pass-1 unit sums.

Unit of analysis = pseudobulk (sample x group), mean log-normalised expression, >= 10 cells.
Every compartment (tissue_group) is analysed on its own (blood is never pooled with tissue).
Views: level (overall / main / level 2 / ADT main / ADT sub; ADT is per dataset = one ADT dataset per compartment)
       x split (none / disease / disease subtype). One "box" = one set of pseudobulk rows (group, or group x dataset x condition).
Correlations (per box, >= 8 rows): Spearman on values centred within dataset (dataset effects removed);
       p from t approximation, BH within box. Across-group test: Cochran Q heterogeneity of Fisher z across groups
       (split none) or Fisher z difference vs the reference condition of the same dataset and group (split disease).
Boxes: Mann-Whitney U group vs rest (split none) or vs reference condition of the same dataset (healthy; ileum uninvolved;
       SLN negative); datasets without a reference get Kruskal-Wallis across their conditions. BH per feature x view.
       Kruskal-Wallis across all boxes of a view is also given.
Writes pass2/report_data.json"""
import json, re, time, numpy as np, pandas as pd, scipy.sparse as sp
from scipy import stats
B = "/well/immune-rep/users/hql758/Bregs/breg_markers"; P1 = f"{B}/pass1"; t0 = time.time()
import os, shutil; OUTD = f"{B}/Breg_marker_explorer"; shutil.rmtree(f"{OUTD}/data", ignore_errors=True); os.makedirs(f"{OUTD}/data", exist_ok=True)
def log(*a): print(f"[{(time.time() - t0) / 60:6.1f} min]", *a, flush=True)

MARKERS = ["IL10", "TGFB1", "EBI3", "IL12A", "CD274", "PDCD1LG2", "CD80", "CD86", "CD1D", "CR1", "ENTPD1", "NT5E", "GZMB",
           "IDO1", "FASLG", "FOXP3", "HAVCR1", "IL32", "THBS1", "SDC1", "MME", "SPDL1"]
LEVELS = [("overall", None), ("main", "main_annotation"), ("l2", "annotation_level2"),
          ("adt_main", "adt_main_annotation"), ("adt_sub", "adt_sub_annotation")]
ORDER = ["Naive", "Transitional", "Memory", "Unswitched memory", "Switched memory", "Atypical/ABC-like/FCRL5+",
         "Activated/stressed memory", "GC", "Plasma", "Plasma/plasmablast"]
REF = {"healthy", "Crohns_ileum_uninvolved", "Melanoma_SLN_negative"}
COMP_ORDER = ["PBMC", "tonsil", "lymph_node", "ileum", "adjacent_normal", "tumor", "metastasis"]
MIN_CELLS, MIN_BOX, MIN_COR, NTOP_G, NTOP_TF = 10, 5, 8, 25, 15

units = pd.read_parquet(f"{P1}/units.parquet")
S = np.load(f"{P1}/S.npy"); NZ = np.load(f"{P1}/NZ.npy"); T = np.load(f"{P1}/T.npy")
genes = open(f"{P1}/genes.txt").read().split("\n"); feats = open(f"{P1}/features.txt").read().split("\n")
G = len(genes); gi = {g: i for i, g in enumerate(genes)}; MI = [gi[m] for m in MARKERS]
TFI = [i for i, f in enumerate(feats) if f.startswith("TF:")]; PWI = [i for i, f in enumerate(feats) if f.startswith("PW:")]
excl = np.array([bool(re.match(r"^(RP[SL]\d|RPLP|MT-)", g)) for g in genes])
DROP_DATASETS = ["GSE144744_MS", "GSE189050_SLE"]   # excluded from the report on request (2026-12-03)
keepu = ~units.dataset_id.isin(DROP_DATASETS).values
units = units[keepu].reset_index(drop=True); S = S[keepu]; NZ = NZ[keepu]; T = T[keepu]
units["sk"] = units.dataset_id + "|" + units.sample_id + "|" + units.disease_subtype
# gene x dataset with zero detection in the whole dataset = not measured (gene absent from that dataset's matrix)
UNMEAS = {d: NZ[ix].sum(0) == 0 for d, ix in units.groupby("dataset_id").indices.items()}
log("not measured (gene x dataset):", {d: int(v.sum()) for d, v in UNMEAS.items()})
log(f"units {len(units):,}; genes {G}; TFs {len(TFI)}; pathways {len(PWI)}")


def bh(p):
    p = np.asarray(p, float); out = np.full(p.shape, np.nan); ok = ~np.isnan(p)
    if ok.sum():
        q = p[ok]; o = np.argsort(q); r = q[o] * ok.sum() / np.arange(1, ok.sum() + 1)
        r = np.minimum.accumulate(r[::-1])[::-1]; tmp = np.empty_like(r); tmp[o] = np.minimum(r, 1); out[ok] = tmp
    return out


def nl(p):  # -log10 p, 1 decimal, None for NaN
    return [None if (x is None or np.isnan(x)) else round(float(-np.log10(max(x, 1e-300))), 1) for x in np.atleast_1d(p)]


def r2(a):
    return [None if np.isnan(x) else round(float(x), 2) for x in np.atleast_1d(a)]


def order_groups(g):
    return sorted(g, key=lambda x: (ORDER.index(x) if x in ORDER else 50, x))


def pseudobulk(U, col):
    g = pd.Series("All B cells", index=U.index) if col is None else U[col]
    keep = g != "NA"; U = U[keep]; g = g[keep]
    key = pd.MultiIndex.from_arrays([U.sk.values, g.values]); codes, uniq = pd.factorize(key)
    M = sp.csr_matrix((np.ones(len(U), np.float32), (codes, np.arange(len(U)))), shape=(len(uniq), len(U)))
    idx = U.index.values; n = M @ U.n_cells.values.astype(np.float64)
    rows = pd.DataFrame({"sk": uniq.get_level_values(0), "group": uniq.get_level_values(1), "n": n})
    meta = U.drop_duplicates("sk").set_index("sk")[["dataset_id", "disease", "disease_subtype"]]
    rows = rows.join(meta, on="sk"); ok = (rows.n >= MIN_CELLS).values
    E = (M @ S[idx]) / n[:, None]; NZc = M @ NZ[idx]; PC = NZc / n[:, None]; TT = (M @ T[idx]) / n[:, None]
    um = np.stack([UNMEAS[d] for d in rows.dataset_id.values])          # rows x genes, True = not measured
    E[um] = np.nan; PC[um] = np.nan; NZc[um] = np.nan
    return rows[ok].reset_index(drop=True), E[ok].astype(np.float32), PC[ok].astype(np.float32), TT[ok].astype(np.float32), \
        NZc[ok], n[ok]


def pooled_pct(NZs, ncell, ix, c):
    """% of cells expressing, pooled over rows ix, ignoring rows where the gene is not measured (NaN if none measured)."""
    A = NZs[ix][:, c]; den = (~np.isnan(A) * ncell[ix][:, None]).sum(0)
    with np.errstate(invalid="ignore", divide="ignore"): return np.where(den > 0, 100 * np.nansum(A, 0) / den, np.nan)


def centred_ranks(X, ds):
    X = X.copy()
    for d in np.unique(ds):
        m = ds == d
        with np.errstate(all="ignore"): X[m] -= np.nan_to_num(np.nanmean(X[m], 0))
    X = np.nan_to_num(X)   # not-measured values sit at the dataset mean
    R = stats.rankdata(X, axis=0).astype(np.float32); R -= R.mean(0); sd = R.std(0); sd[sd == 0] = np.nan
    return R / sd


NONFINITE = [0]
def clean(o):
    if isinstance(o, float):
        if o != o or o in (float("inf"), float("-inf")): NONFINITE[0] += 1; return None
        return o
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    return o


def kwp(groups):
    out = np.full(groups[0].shape[1], np.nan)
    for j in range(len(out)):
        gg = [g[:, j][~np.isnan(g[:, j])] for g in groups]; gg = [x for x in gg if len(x) >= MIN_BOX]
        if len(gg) < 2 or np.unique(np.concatenate(gg)).size < 2: continue   # all values identical -> no test
        try: out[j] = stats.kruskal(*gg).pvalue
        except ValueError: pass
    return out


def rp(r, n):
    t = r * np.sqrt((n - 2) / np.clip(1 - r ** 2, 1e-12, None)); return 2 * stats.t.sf(np.abs(t), n - 2)


out = {"markers": MARKERS, "comps": {}, "meta": {}}
for comp in [c for c in COMP_ORDER if c in set(units.tissue_group)]:
    Uc = units[units.tissue_group == comp]; C = {"boxes": [], "views": {}, "datasets": sorted(Uc.dataset_id.unique())}
    adt_ds = sorted(Uc[Uc.adt_sub_annotation != "NA"].dataset_id.unique()); C["adt_dataset"] = adt_ds
    boxes = []  # (level, split, group, dataset, cond, isref, rows-index array, level-data key)
    data = {}
    for lev, col in LEVELS:
        if lev.startswith("adt") and not adt_ds: continue
        rows, E, PC, TT, NZs, ncell = pseudobulk(Uc, col); data[lev] = (rows, E, PC, TT, NZs, ncell)
        groups = order_groups(rows.group.unique())
        for split, ccol in [("none", None), ("disease", "disease"), ("subtype", "disease_subtype")]:
            if split != "none" and rows[ccol].nunique() <= 1: continue
            if split == "subtype" and (rows.disease_subtype == rows.disease).all(): continue
            v = f"{lev}|{split}"; C["views"][v] = []
            for g in groups:
                if split == "none":
                    ix = np.where(rows.group == g)[0]
                    if len(ix) >= MIN_BOX: C["views"][v].append(len(boxes)); boxes.append((lev, split, g, "", "", False, ix))
                    continue
                for d in sorted(rows.dataset_id.unique()):
                    rr = rows[(rows.group == g) & (rows.dataset_id == d)]
                    conds = sorted(rr[ccol].unique(), key=lambda x: (x not in REF, x))
                    for cnd in conds:
                        ix = rr.index[rr[ccol] == cnd].values
                        if len(ix) >= MIN_BOX:
                            C["views"][v].append(len(boxes)); boxes.append((lev, split, g, d, cnd, cnd in REF, ix))
    log(comp, f"boxes {len(boxes)}", {k: len(v) for k, v in C["views"].items()})

    # none-split box of each (level, group): its gene / TF lists define the heatmap rows of the condition views of that group
    nonebox = {(b[0], b[2]): i for i, b in enumerate(boxes) if b[1] == "none"}

    # ---- correlations per box ----
    assert boxes[0][0] == "overall" and boxes[0][1] == "none"
    res = {m: {"mk_r": [], "mk_q": [], "n": [], "hm_key": [], "hm_r": [], "hm_q": [], "tf_r": [], "tf_q": [],
               "pw_r": [], "pw_q": [], "own_g": {}, "own_tf": {}, "lists": {}, "tlists": {}} for m in MARKERS}
    glist, tlist = {}, {}   # (marker, key) -> gene idx list / TF feature idx list ; key "overall" or "lev|group"
    raw_r = {}
    for bi, (lev, split, g, d, cnd, isref, ix) in enumerate(boxes):
        rows, E, PC, TT, NZs, ncell = data[lev]
        ds = rows.dataset_id.values[ix]
        ixk = ix[np.isin(ds, pd.Series(ds).value_counts().loc[lambda s: s >= 2].index)]; n = len(ixk)
        key = "overall" if split == "none" else f"{lev}|{g}"
        if split != "none" and (MARKERS[0], key) not in glist: key = "overall"
        if n < MIN_COR:
            for m in MARKERS:
                for k in ["mk_r", "mk_q", "n", "hm_r", "hm_q", "tf_r", "tf_q", "pw_r", "pw_q"]: res[m][k].append(None)
                res[m]["hm_key"].append(key)
            raw_r[bi] = None; continue
        Z = centred_ranks(np.hstack([E[ixk], TT[ixk]]), rows.dataset_id.values[ixk])
        R = Z[:, MI].T @ Z / n; R[:, np.isnan(Z).all(0)] = np.nan
        pct = np.nan_to_num(pooled_pct(NZs, ncell, ixk, slice(None))) / 100; gene_ok = (pct >= 0.01) & ~excl
        raw_r[bi] = (R[:, MI], n)
        for a, m in enumerate(MARKERS):
            rm = R[a, MI].copy(); rm[a] = np.nan
            res[m]["mk_r"].append(r2(rm)); res[m]["mk_q"].append(nl(bh(rp(rm, n)))); res[m]["n"].append(n)
            rg = R[a, :G].copy(); rg[~gene_ok] = np.nan; rg[MI[a]] = np.nan; qg = bh(rp(rg, n))
            tfr = R[a, G:][TFI]; tfq = bh(rp(tfr, n)); pwr = R[a, G:][PWI]; pwq = bh(rp(pwr, n))
            if split == "none":
                og = [int(i) for i in np.argsort(-np.nan_to_num(rg, nan=-9))[:NTOP_G] if not np.isnan(rg[i])]
                ot = [int(i) for i in np.argsort(-np.nan_to_num(np.abs(tfr), nan=-9))[:NTOP_TF] if not np.isnan(tfr[i])]
                res[m]["own_g"][bi] = [[genes[i], round(float(rg[i]), 2), nl(qg[i])[0]] for i in og]
                res[m]["own_tf"][bi] = [[feats[TFI[i]][3:], round(float(tfr[i]), 2), nl(tfq[i])[0]] for i in ot]
                k2 = "overall" if lev == "overall" else f"{lev}|{g}"
                glist[(m, k2)] = og; tlist[(m, k2)] = [TFI[i] for i in ot]
                if lev == "overall": glist[(m, "overall")] = og; tlist[(m, "overall")] = [TFI[i] for i in ot]
            kk = key if (m, key) in glist else "overall"
            gl = glist[(m, kk)]; tl = [TFI.index(i) for i in tlist[(m, kk)]]
            res[m]["hm_key"].append(kk); res[m]["hm_r"].append(r2(rg[gl])); res[m]["hm_q"].append(nl(qg[gl]))
            res[m]["tf_r"].append(r2(tfr[tl])); res[m]["tf_q"].append(nl(tfq[tl]))
            res[m]["pw_r"].append(r2(pwr)); res[m]["pw_q"].append(nl(pwq))
    for (m, k), gl in glist.items(): res[m]["lists"][k] = [genes[i] for i in gl]
    for (m, k), tl in tlist.items(): res[m]["tlists"][k] = [feats[i][3:] for i in tl]
    log(comp, "correlations done")

    # across tests for marker-marker correlations
    across = {m: [None] * len(boxes) for m in MARKERS}
    fz = lambda r: np.arctanh(np.clip(r, -0.999, 0.999))
    for v, bl in C["views"].items():
        lev, split = v.split("|")
        if split == "none":
            ok = [b for b in bl if raw_r[b] is not None]
            if lev == "overall" or len(ok) < 2: continue
            Zs = np.stack([fz(raw_r[b][0]) for b in ok]); w = np.array([raw_r[b][1] - 3 for b in ok])[:, None, None]
            zbar = (w * Zs).sum(0) / w.sum(0); Q = (w * (Zs - zbar) ** 2).sum(0); pq = stats.chi2.sf(Q, len(ok) - 1)
            for a, m in enumerate(MARKERS):
                pa = pq[a].copy(); pa[a] = np.nan; q = nl(bh(pa))
                for b in ok: across[m][b] = q
        else:
            for b in bl:
                _, _, g, d, cnd, isref, _ = boxes[b]
                if isref or raw_r[b] is None: continue
                refb = [x for x in bl if boxes[x][2] == g and boxes[x][3] == d and boxes[x][5] and raw_r[x] is not None]
                if not refb: continue
                (r1, n1), (r0, n0) = raw_r[b], raw_r[refb[0]]
                z = (fz(r1) - fz(r0)) / np.sqrt(1 / (n1 - 3) + 1 / (n0 - 3)); p = 2 * stats.norm.sf(np.abs(z))
                for a, m in enumerate(MARKERS):
                    pa = p[a].copy(); pa[a] = np.nan; across[m][b] = nl(bh(pa))

    # ---- which boxes each feature needs box statistics for ----
    allb = set(range(len(boxes))); noneb = {i for i, b in enumerate(boxes) if b[1] == "none"}
    need = {}   # feature column (gene idx, or G + feature idx) -> set of boxes
    def add(f, bs): need.setdefault(f, set()).update(bs)
    for i in MI: add(i, allb)
    for i in PWI: add(G + i, allb)
    for (m, k), gl in glist.items():
        if k == "overall": bs = noneb
        else:
            lev, g = k.split("|", 1)
            bs = {i for i, b in enumerate(boxes) if b[0] == lev and (b[1] == "none" or b[2] == g)}
        for i in gl: add(i, bs)
        for i in tlist[(m, k)]: add(G + i, bs)
    cols = sorted(need); ci = {f: j for j, f in enumerate(cols)}
    isgene = np.array([f < G for f in cols]); gcols = [f for f in cols if f < G]
    NEED = np.zeros((len(cols), len(boxes)), bool)
    for f, bs in need.items(): NEED[ci[f], list(bs)] = True
    log(comp, f"features with boxplots: {len(cols)} ({isgene.sum()} genes)")

    def mat(lev, ix, kind):
        rows, E, PC, TT, NZs, ncell = data[lev]
        if kind == "pct": return PC[ix][:, MI]
        return np.hstack([E[ix], TT[ix]])[:, cols]

    def pooled(lev, ix, kind):
        NZs, ncell = data[lev][4], data[lev][5]; c = MI if kind == "pct" else gcols
        out = np.full(len(MI) if kind == "pct" else len(cols), np.nan)
        v = pooled_pct(NZs, ncell, ix, c)
        if kind == "pct": return v
        out[isgene] = v; return out

    def boxstats(V):
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore")
            q1, md, q3 = np.nanpercentile(V, [25, 50, 75], axis=0); iqr = q3 - q1
            lo = np.where(V >= q1 - 1.5 * iqr, V, np.inf).min(0); hi = np.where(V <= q3 + 1.5 * iqr, V, -np.inf).max(0)
            st = np.stack([q1, md, q3, lo, hi, np.nanmean(V, 0)], 1)
        st[(~np.isnan(V)).sum(0) < MIN_BOX] = np.nan   # fewer than MIN_BOX measured samples -> no box
        return st

    def mwu(a, b):
        if not (np.isnan(a).any() or np.isnan(b).any()):
            r = stats.mannwhitneyu(a, b, axis=0); return r.pvalue, 2 * r.statistic / (len(a) * len(b)) - 1
        p = np.full(a.shape[1], np.nan); e = np.full(a.shape[1], np.nan)
        for j in range(a.shape[1]):
            x = a[:, j][~np.isnan(a[:, j])]; y = b[:, j][~np.isnan(b[:, j])]
            if len(x) >= MIN_BOX and len(y) >= MIN_BOX:
                r = stats.mannwhitneyu(x, y); p[j] = r.pvalue; e[j] = 2 * r.statistic / (len(x) * len(y)) - 1
        return p, e

    def fmt(x): return None if x is None or np.isnan(x) else float(f"{x:.4g}")

    STORE = {}
    for kind, NF, NEEDk in [("expr", len(cols), NEED), ("pct", len(MI), np.ones((len(MI), len(boxes)), bool))]:
        BX = [dict() for _ in range(NF)]; PR = [[] for _ in range(NF)]; KW = [dict() for _ in range(NF)]
        for v, bl in C["views"].items():
            lev, split = v.split("|")
            vals = {b: mat(lev, boxes[b][6], kind) for b in bl}; det = {b: pooled(lev, boxes[b][6], kind) for b in bl}
            for b in bl:
                st = boxstats(vals[b])
                for j in np.where(NEEDk[:, b])[0]:
                    if not np.isnan(st[j, 1]): BX[j][b] = [fmt(x) for x in st[j]] + [fmt(det[b][j])]
            # pairs to test
            if split == "none":
                pairs = [(bl[i], bl[j]) for i in range(len(bl)) for j in range(i + 1, len(bl))]
            else:
                pairs = []
                for key in dict.fromkeys((boxes[b][2], boxes[b][3]) for b in bl):
                    sib = [b for b in bl if (boxes[b][2], boxes[b][3]) == key]; ref = [b for b in sib if boxes[b][5]]
                    pairs += [(ref[0], b) for b in sib if b != ref[0]] if ref else \
                             [(sib[i], sib[j]) for i in range(len(sib)) for j in range(i + 1, len(sib))]
            if pairs:
                P = np.full((len(pairs), NF), np.nan); Dl = np.full((len(pairs), NF), np.nan); DG = np.full((len(pairs), NF), np.nan)
                for k, (b1, b2) in enumerate(pairs):
                    fm = NEEDk[:, b1] & NEEDk[:, b2]
                    if not fm.any(): continue
                    p, e = mwu(vals[b2][:, fm], vals[b1][:, fm]); P[k, fm] = p; Dl[k, fm] = e
                    DG[k] = np.fmax(det[b1], det[b2])
                for j in range(NF):
                    q = bh(P[:, j])
                    for k in np.where(q < 0.05)[0]:
                        PR[j].append([int(pairs[k][0]), int(pairs[k][1]), nl(q[k])[0], round(float(Dl[k, j]), 2),
                                      None if np.isnan(DG[k, j]) else fmt(DG[k, j])])
            if split == "none" and len(bl) > 1:
                for j in range(NF):
                    bb = [b for b in bl if NEEDk[j, b]]
                    if len(bb) > 1:
                        kp = kwp([vals[b][:, [j]] for b in bb])[0]
                        if not np.isnan(kp): KW[j][v] = nl(kp)[0]
        STORE[kind] = {"bx": [{str(b): s for b, s in d.items()} for d in BX], "pairs": PR, "kw": KW}
        log(comp, kind, "box stats and pairwise tests done")

    C["boxes"] = [[b[0], b[1], b[2], b[3], b[4], bool(b[5]), int(len(b[6])), int(data[b[0]][5][b[6]].sum())] for b in boxes]
    C["det_m"] = []
    for b in boxes:
        NZs, ncell = data[b[0]][4], data[b[0]][5]
        C["det_m"].append([None if np.isnan(x) else float(f"{x:.3g}") for x in pooled_pct(NZs, ncell, b[6], MI)])
    C["pw_names"] = [feats[i][3:] for i in PWI]
    names = [genes[f] if f < G else feats[f - G][3:] for f in cols]
    kinds = ["marker" if f in MI else "gene" if f < G else ("tf" if feats[f - G].startswith("TF:") else "pathway") for f in cols]
    for a, m in enumerate(MARKERS):   # one data file per compartment x marker: only the features this marker's views use
        fm = {MI[a]} | {G + i for i in PWI}
        for (mm, k), gl in glist.items():
            if mm == m: fm |= set(gl) | {G + i for i in tlist[(mm, k)]}
        js = sorted(ci[f] for f in fm)
        M = {"store": {"names": [names[j] for j in js], "kind": [kinds[j] for j in js],
                       "bx": [STORE["expr"]["bx"][j] for j in js], "pairs": [STORE["expr"]["pairs"][j] for j in js],
                       "kw": [STORE["expr"]["kw"][j] for j in js]},
             "pct": {"bx": STORE["pct"]["bx"][a], "pairs": STORE["pct"]["pairs"][a], "kw": STORE["pct"]["kw"][a]},
             "cor": dict(res[m], across=across[m], own_g={str(k): v for k, v in res[m]["own_g"].items()},
                         own_tf={str(k): v for k, v in res[m]["own_tf"].items()})}
        with open(f"{OUTD}/data/{comp}__{m}.js", "w") as fh:
            fh.write(f"BREG_DATA({json.dumps(comp)},{json.dumps(m)},"); json.dump(clean(M), fh, separators=(",", ":"), allow_nan=False); fh.write(");")
    out["comps"][comp] = C
    log(comp, "done")

out["meta"] = {"n_cells": int(units.n_cells.sum()), "n_tfs": len(TFI), "pathways": [feats[i][3:] for i in PWI],
               "min_cells": MIN_CELLS, "min_box": MIN_BOX, "min_cor": MIN_COR, "date": time.strftime("%Y-%m-%d")}
with open(f"{OUTD}/data/meta.js", "w") as fh:
    fh.write("BREG_META("); json.dump(clean(out), fh, separators=(",", ":"), allow_nan=False); fh.write(");")
log("written; non-finite values set to null:", NONFINITE[0])
