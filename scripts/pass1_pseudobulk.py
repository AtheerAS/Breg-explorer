"""Pass 1 over all 2,583,971 cells of the final object (read in row chunks straight from the h5ad).
For each base unit = dataset|sample x main_annotation x annotation_level2 x adt_main x adt_sub it accumulates:
  S  : sum of log-normalised expression, all 11,388 genes
  NZ : number of cells with expression > 0, all genes
  T  : sum of per-cell decoupler ULM scores (CollecTRI TFs, tmin 5; PROGENy top-500 pathways)
  n  : cells
ULM is computed in closed form (t-value of the per-cell regression of expression on the network weights,
over all genes, as decoupler's ulm does) and checked against decoupler.mt.ulm on the first 2,000 cells.
Output: breg_markers/pass1/{units.parquet, S.npy, NZ.npy, T.npy, genes.txt, features.txt}"""
import os, time, h5py, numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
B = "/well/immune-rep/users/hql758/Bregs"; F = f"{B}/final/B_cells_main_annotation.h5ad"
OUT = f"{B}/breg_markers/pass1"; os.makedirs(OUT, exist_ok=True); t0 = time.time()
def log(*a): print(f"[{(time.time() - t0) / 60:6.1f} min]", *a, flush=True)

cols = ["dataset_id", "sample_id", "tissue_group", "disease", "disease_subtype", "tissue",
        "main_annotation", "annotation_level2", "adt_main_annotation", "adt_sub_annotation"]
o = ad.read_h5ad(f"{B}/final/B_cells_main_annotation_light.h5ad", backed="r").obs[cols].copy()
f = h5py.File(F, "r")
full_names = f["obs"][f["obs"].attrs["_index"]][:].astype(str)
assert len(full_names) == len(o) and (full_names == o.index.values).all(), "obs order differs light vs full"
genes = f["var"][f["var"].attrs["_index"]][:].astype(str); G = len(genes); gi = {g: i for i, g in enumerate(genes)}
for c in cols: o[c] = o[c].astype(str).replace({"nan": "NA", "None": "NA", "": "NA"})
uk = pd.MultiIndex.from_frame(o[cols]); codes, uniq = pd.factorize(uk)
units = uniq.to_frame(index=False); units.columns = cols; U = len(units)
log(f"cells {len(o):,}  genes {G:,}  units {U:,}")

# networks -> sparse weight matrix (genes x features)
col = pd.read_csv(f"{B}/breg_markers/nets/collectri_human.csv")[["source", "target", "weight"]]
pro = pd.read_csv(f"{B}/breg_markers/nets/progeny_human_top500.csv")[["source", "target", "weight"]]
col = col[col.target.isin(gi)].groupby(["source", "target"], as_index=False).weight.mean()
col = col[col.groupby("source").target.transform("size") >= 5]
pro = pro[pro.target.isin(gi)].groupby(["source", "target"], as_index=False).weight.mean()
pro = pro[pro.groupby("source").target.transform("size") >= 5]
pro["source"] = "PW:" + pro.source; col["source"] = "TF:" + col.source
net = pd.concat([col, pro]); feats = sorted(net.source.unique()); fi = {s: i for i, s in enumerate(feats)}
W = sp.csr_matrix((net.weight.values, (net.target.map(gi).values, net.source.map(fi).values)), shape=(G, len(feats)))
sw = np.asarray(W.sum(0)).ravel(); sww = np.asarray(W.multiply(W).sum(0)).ravel()
mw = sw / G; vw = sww / G - mw ** 2
log(f"features: {sum(s.startswith('TF:') for s in feats)} TFs, {sum(s.startswith('PW:') for s in feats)} pathways")

def ulm(X):
    sx = np.asarray(X.sum(1)).ravel(); sxx = np.asarray(X.multiply(X).sum(1)).ravel()
    mx = sx / G; vx = np.maximum(sxx / G - mx ** 2, 1e-12)
    cov = (X @ W).toarray() / G - np.outer(mx, mw)
    r = np.clip(cov / np.sqrt(np.outer(vx, vw)), -0.999999, 0.999999)
    return (r * np.sqrt((G - 2) / (1 - r ** 2))).astype(np.float32)

S = np.zeros((U, G), np.float64); NZ = np.zeros((U, G), np.float32)
T = np.zeros((U, len(feats)), np.float64); n = np.bincount(codes, minlength=U)
ip = f["X/indptr"]; dat = f["X/data"]; ind = f["X/indices"]; N = len(o); CH = 100_000
for a in range(0, N, CH):
    b = min(a + CH, N); p = ip[a:b + 1]; lo, hi = int(p[0]), int(p[-1])
    X = sp.csr_matrix((dat[lo:hi].astype(np.float32), ind[lo:hi], p - lo), shape=(b - a, G))
    if a == 0:
        try:
            import decoupler as dc
            A = ad.AnnData(X[:2000].copy(), var=pd.DataFrame(index=genes))
            dc.mt.ulm(data=A, net=net, tmin=5, verbose=False)
            ref = A.obsm["score_ulm"].reindex(columns=feats); mine = ulm(X[:2000])
            ok = ~ref.isna().values
            log(f"ULM check vs decoupler: max |diff| {np.abs(ref.values[ok] - mine[ok]).max():.4g}, "
                f"corr {np.corrcoef(ref.values[ok], mine[ok])[0, 1]:.6f}, features compared {ok.any(0).sum()}")
        except Exception as e:
            log("ULM check skipped:", repr(e))
    c = codes[a:b]; M = sp.csr_matrix((np.ones(b - a, np.float32), (c, np.arange(b - a))), shape=(U, b - a))
    S += (M @ X).toarray(); NZ += (M @ (X > 0).astype(np.float32)).toarray(); T += M @ ulm(X)
    log(f"{b:,}/{N:,}")

units["n_cells"] = n; units.to_parquet(f"{OUT}/units.parquet")
np.save(f"{OUT}/S.npy", S.astype(np.float32)); np.save(f"{OUT}/NZ.npy", NZ); np.save(f"{OUT}/T.npy", T.astype(np.float32))
open(f"{OUT}/genes.txt", "w").write("\n".join(genes)); open(f"{OUT}/features.txt", "w").write("\n".join(feats))
log("done")
