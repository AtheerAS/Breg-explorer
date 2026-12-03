"""Pass 3: data for the "Disease & Breg markers" tab. One file per disease: Breg_marker_explorer/data/dis_<id>.js
Reuses the setup of pass2_stats.py (same pseudobulks, MS and SLE excluded, unmeasured gene x dataset = NaN).

Disease entities (each compartment separate):
  - non-cancer: (compartment, dataset, disease); its disease subtypes; reference = the same dataset's healthy samples
    (Crohn's: uninvolved ileum; melanoma SLN: SLN-negative). Reference allowed from 3 samples (flagged if < 5).
  - Cancer: one entity per cancer compartment (tumour / metastasis / adjacent normal); cancer types are the subtypes; no reference.
Per level (overall/main/l2/ADT) x group x marker:
  box stats + pooled % expressing for reference, disease (all), each subtype;
  tests: disease vs reference and each subtype vs reference (Mann-Whitney U, Cliff's delta); Kruskal-Wallis across subtypes;
  specificity: this group vs the other groups of the level, within disease samples;
  BH within disease x level over all tests of a kind.
  within-disease co-expression (Spearman on pseudobulks): top 10 genes, top 8 TFs, 14 PROGENy pathways."""
import json, os, re
src = open("/well/immune-rep/users/hql758/Bregs/breg_markers/pass2_stats.py").read()
src = src[:src.index('out = {"markers": MARKERS')].replace('shutil.rmtree(f"{OUTD}/data", ignore_errors=True); ', '')
assert "rmtree" not in src
exec(src)   # constants, data loading, helpers (pseudobulk, centred_ranks, bh, nl, ...)
OUTD = f"{B}/Breg_marker_explorer/data"
for f in os.listdir(OUTD):
    if f.startswith("dis_"): os.remove(f"{OUTD}/{f}")
MIN_DIS, MIN_REF = 5, 3
CANCER = {"tumor", "metastasis", "adjacent_normal"}
NAMES = {"COVID-19": "COVID-19", "Influenza": "Influenza", "Sepsis": "Sepsis", "pSS": "Sjögren's (pSS)", "T1D": "Type 1 diabetes",
         "Crohns": "Crohn's disease", "Melanoma": "Melanoma", "BC": "Breast (BC)", "BRCA": "Breast (BRCA)", "CRC": "Colorectal (CRC)",
         "LC": "Lung (LC)", "RCC": "Renal (RCC)", "OvC": "Ovarian (OvC)", "OV": "Ovarian (OV)", "BCC": "Basal cell carcinoma",
         "ESCA": "Oesophageal (ESCA)", "THCA": "Thyroid (THCA)", "FTC": "Follicular thyroid (FTC)", "PACA": "Pancreatic (PACA)",
         "UCEC": "Endometrial (UCEC)", "RC": "RC"}
COMPN = {"PBMC": "blood", "tonsil": "tonsil", "lymph_node": "lymph node", "ileum": "ileum", "adjacent_normal": "adjacent normal tissue",
         "tumor": "tumour", "metastasis": "metastasis"}


def sig(x, n=3):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(f"{x:.{n}g}")


def mwu1(a, b):
    a = a[~np.isnan(a)]; b = b[~np.isnan(b)]
    if len(a) < 2 or len(b) < 2: return np.nan, np.nan
    r = stats.mannwhitneyu(a, b); return r.pvalue, 2 * r.statistic / (len(a) * len(b)) - 1


def box5(v):
    v = v[~np.isnan(v)]
    if len(v) == 0: return None
    q1, md, q3 = np.percentile(v, [25, 50, 75]); iqr = q3 - q1
    return [sig(q1), sig(md), sig(q3), sig(v[v >= q1 - 1.5 * iqr].min()), sig(v[v <= q3 + 1.5 * iqr].max()), sig(v.mean())]


entities = []
for comp in COMP_ORDER:
    Uc = units[units.tissue_group == comp]
    if comp in CANCER:
        entities.append(dict(id=f"cancer_{comp}", label=f"Cancer — {COMPN[comp]}", comp=comp, kind="cancer", U=Uc, ref=None))
        continue
    for d in sorted(Uc.dataset_id.unique()):
        Ud = Uc[Uc.dataset_id == d]
        for D in sorted(Ud.disease.unique()):
            if D == "healthy": continue
            entities.append(dict(id=re.sub(r"[^A-Za-z0-9]+", "_", f"{comp}_{d}_{D}"), label=f"{NAMES.get(D, D)} — {COMPN[comp]} ({d})",
                                 comp=comp, kind="disease", U=Ud, disease=D, dataset=d))

index = []
for E_ in entities:
    comp, U = E_["comp"], E_["U"]
    levels = {}
    for lev, col in LEVELS:
        if lev.startswith("adt") and (U.adt_sub_annotation == "NA").all(): continue
        rows, E, PC, TT, NZs, ncell = pseudobulk(U, col)
        if E_["kind"] == "cancer":
            isref = np.zeros(len(rows), bool); isdis = np.ones(len(rows), bool); sub = rows.disease.values
        else:
            isref = ((rows.disease == "healthy") | rows.disease_subtype.isin(REF)).values
            isdis = ((rows.disease == E_["disease"]) & ~rows.disease_subtype.isin(REF)).values; sub = rows.disease_subtype.values
        subs = sorted(pd.Series(sub[isdis]).value_counts().loc[lambda s: s >= MIN_DIS].index)
        groups = [g for g in order_groups(rows.group.unique()) if (isdis & (rows.group == g).values).sum() >= MIN_DIS]
        if not groups: continue
        conds = (["ref"] if isref.any() else []) + ["dis"] + subs
        X = np.hstack([E, TT]); Gm = X[:, MI]
        L = {"groups": groups, "conds": conds, "box": [], "pct": [], "n": [], "test": [], "coexp": []}
        P_dis, P_sub, P_kw, P_spec = [], [], [], []   # collect p for BH: (marker, gi, [si]) -> p
        for gi, g in enumerate(groups):
            gm = (rows.group == g).values
            sel = {"ref": gm & isref, "dis": gm & isdis}
            for s in subs: sel[s] = gm & isdis & (sub == s)
            okc = {c: sel[c].sum() >= (MIN_REF if c == "ref" else MIN_DIS) for c in conds}
            L["n"].append([int(sel[c].sum()) if okc[c] else 0 for c in conds])
            L["box"].append([[box5(Gm[sel[c], j]) if okc[c] else None for c in conds] for j in range(len(MI))])
            L["pct"].append([[sig(pooled_pct(NZs, ncell, np.where(sel[c])[0], [MI[j]])[0], 2) if okc[c] else None for c in conds]
                             for j in range(len(MI))])
            T_ = []
            for j in range(len(MI)):
                t = {}
                if okc.get("ref") and okc["dis"]:
                    p, e = mwu1(Gm[sel["dis"], j], Gm[sel["ref"], j]); t["dis"] = [sig(e, 2), p]; P_dis.append((gi, j, p))
                    t["sub"] = {}
                    for s in subs:
                        if okc[s]:
                            p, e = mwu1(Gm[sel[s], j], Gm[sel["ref"], j]); t["sub"][s] = [sig(e, 2), p]; P_sub.append((gi, j, s, p))
                okS = [s for s in subs if okc[s]]
                if len(okS) > 1:
                    gg = [v[~np.isnan(v)] for v in [Gm[sel[s], j] for s in okS]]; gg = [v for v in gg if len(v)]
                    try: p = stats.kruskal(*gg).pvalue if len(gg) > 1 and np.unique(np.concatenate(gg)).size > 1 else np.nan
                    except ValueError: p = np.nan
                    t["kw"] = p; P_kw.append((gi, j, p))
                if lev != "overall" and len(groups) > 1:
                    oth = isdis & ~gm
                    p, e = mwu1(Gm[sel["dis"], j], Gm[oth, j]); t["spec"] = [sig(e, 2), p]; P_spec.append((gi, j, p))
                T_.append(t)
            L["test"].append(T_)
            # within-disease co-expression
            ix = np.where(sel["dis"])[0]; ds = rows.dataset_id.values[ix]
            ix = ix[np.isin(ds, pd.Series(ds).value_counts().loc[lambda s: s >= 2].index)]
            if len(ix) >= MIN_COR:
                Z = centred_ranks(X[ix], rows.dataset_id.values[ix]); R = Z[:, MI].T @ Z / len(ix); R[:, np.isnan(Z).all(0)] = np.nan
                pctg = np.nan_to_num(pooled_pct(NZs, ncell, ix, slice(None))) / 100; gok = (pctg >= 0.01) & ~excl
                cx = []
                for a in range(len(MI)):
                    rg = R[a, :G].copy(); rg[~gok] = np.nan; rg[MI[a]] = np.nan; qg = bh(rp(rg, len(ix)))
                    tfr = R[a, G:][TFI]; tfq = bh(rp(tfr, len(ix))); pwr = R[a, G:][PWI]; pwq = bh(rp(pwr, len(ix)))
                    og = [i for i in np.argsort(-np.nan_to_num(rg, nan=-9))[:10] if not np.isnan(rg[i])]
                    ot = [i for i in np.argsort(-np.nan_to_num(np.abs(tfr), nan=-9))[:8] if not np.isnan(tfr[i])]
                    cx.append({"g": [[genes[i], sig(rg[i], 2), nl(qg[i])[0]] for i in og],
                               "t": [[feats[TFI[i]][3:], sig(tfr[i], 2), nl(tfq[i])[0]] for i in ot],
                               "p": [[sig(pwr[i], 2), nl(pwq[i])[0]] for i in range(len(PWI))], "n": int(len(ix))})
                L["coexp"].append(cx)
            else:
                L["coexp"].append(None)
        # BH per disease x level, then replace p by -log10 FDR
        for lst, put in [(P_dis, lambda gi, j, q: L["test"][gi][j]["dis"].__setitem__(1, q)),
                         (P_kw, lambda gi, j, q: L["test"][gi][j].__setitem__("kw", q)),
                         (P_spec, lambda gi, j, q: L["test"][gi][j]["spec"].__setitem__(1, q))]:
            if lst:
                qs = nl(bh([x[2] for x in lst]))
                for (gi, j, _), q in zip(lst, qs): put(gi, j, q)
        if P_sub:
            qs = nl(bh([x[3] for x in P_sub]))
            for (gi, j, s, _), q in zip(P_sub, qs): L["test"][gi][j]["sub"][s][1] = q
        levels[lev] = L
    if not levels: continue
    ov = levels.get("overall")
    meta = {"id": E_["id"], "label": E_["label"], "comp": comp, "kind": E_["kind"],
            "datasets": sorted(U.dataset_id.unique()), "conds": ov["conds"] if ov else [],
            "n_ref": (ov["n"][0][0] if ov and ov["conds"][0] == "ref" else 0), "n_dis": (ov["n"][0][ov["conds"].index("dis")] if ov else 0),
            "ref_label": None if E_["kind"] == "cancer" else
            ("uninvolved ileum" if comp == "ileum" else "SLN-negative" if comp == "lymph_node" else "healthy (same dataset)")}
    index.append(meta)
    with open(f"{OUTD}/dis_{E_['id']}.js", "w") as fh:
        fh.write(f"BREG_DIS({json.dumps(E_['id'])},"); json.dump(clean(dict(meta=meta, levels=levels)), fh, separators=(",", ":"), allow_nan=False); fh.write(");")
    log(E_["label"], {k: len(v["groups"]) for k, v in levels.items()}, "ref n", meta["n_ref"], "dis n", meta["n_dis"])
with open(f"{OUTD}/dis_index.js", "w") as fh:
    fh.write("BREG_DIS_INDEX("); json.dump(clean(index), fh, separators=(",", ":"), allow_nan=False); fh.write(");")
log("written", len(index), "diseases")
