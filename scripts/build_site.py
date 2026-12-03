"""Builds the shareable report folder Breg_marker_explorer/ (index.html + lib/plotly.min.js + data/*.js written by
pass2_stats.py) and zips it to Breg_marker_explorer.zip. Data are plain <script> files so the page works offline from
a double-click (browsers block fetch() of local files, but allow local <script src>). Only the selected
compartment x marker file is loaded."""
import json, os, shutil, zipfile
B = "/well/immune-rep/users/hql758/Bregs/breg_markers"; OUT = f"{B}/Breg_marker_explorer"
os.makedirs(f"{OUT}/lib", exist_ok=True); shutil.copy(f"{B}/plotly-2.35.2.min.js", f"{OUT}/lib/plotly.min.js")
meta = json.loads(open(f"{OUT}/data/meta.js").read()[len("BREG_META("):-2])["meta"]


def sig(x, n=2):
    return x if x is None or x == 0 else float(f"{x:.{n}g}")


def compact(bx):
    """box stats {box: [q1, med, q3, lo, hi, mean, det%]} -> {lo, hi, b, q (5 x n ints 0-999 on the feature's range), d}.
    The mean is dropped and detection % kept to 2 significant figures (keeps the shareable zip < 30 MB)."""
    if bx is None or "b" in bx: return bx
    ks = sorted(bx, key=int); vals = [v for k in ks for v in bx[k][:5] if v is not None]
    if not vals: return None
    lo, hi = min(vals), max(vals); sc = (hi - lo) or 1
    q = lambda v: None if v is None else round((v - lo) / sc * 999)
    return {"lo": float(f"{lo:.4g}"), "hi": float(f"{hi:.4g}"), "b": [int(k) for k in ks],
            "q": [[q(bx[k][i]) for k in ks] for i in range(5)], "d": [sig(bx[k][6]) for k in ks]}


import glob
for f in glob.glob(f"{OUT}/data/*__*.js"):
    s = open(f).read(); head = s[:s.index(",", s.index(",") + 1) + 1]; M = json.loads(s[len(head):-2])
    M["store"]["bx"] = [compact(d) for d in M["store"]["bx"]]; M["pct"]["bx"] = compact(M["pct"]["bx"])
    for pl in M["store"]["pairs"] + [M["pct"]["pairs"]]:
        for p in pl: p[4] = sig(p[4])
    open(f, "w").write(head + json.dumps(M, separators=(",", ":")) + ");")

HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Breg Marker Explorer</title>
<style>
:root{--bg:#fbfbfa;--panel:#ffffff;--ink:#1d1d1b;--ink2:#55554f;--muted:#9a9a93;--line:#e4e3de;--accent:#2f6fb0;--ref:#8f8f88;--dis:#c2553a;--sel:#eef3f9;--bad:#b3261e}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#161615;--panel:#1f1f1e;--ink:#ecebe6;--ink2:#b9b8b1;--muted:#77766f;--line:#34342f;--accent:#6ea6dd;--ref:#8a8a83;--dis:#e07a5f;--sel:#26303b;--bad:#f2b8b5}}
:root[data-theme=dark]{--bg:#161615;--panel:#1f1f1e;--ink:#ecebe6;--ink2:#b9b8b1;--muted:#77766f;--line:#34342f;--accent:#6ea6dd;--ref:#8a8a83;--dis:#e07a5f;--sel:#26303b;--bad:#f2b8b5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
nav.pages{display:flex;gap:6px;padding:10px 24px 0;max-width:1400px;margin:0 auto}
nav.pages button{font:inherit;font-weight:600;border:1px solid var(--line);background:var(--panel);color:var(--ink2);padding:6px 14px;border-radius:8px;cursor:pointer}
nav.pages button.on{background:var(--accent);border-color:var(--accent);color:#fff}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;vertical-align:middle}
td.up{color:var(--dis);font-weight:600}td.down{color:var(--accent);font-weight:600}
header{padding:20px 24px 8px;max-width:1400px;margin:0 auto}h1{font-size:22px;margin:0 0 4px}header p{margin:0;color:var(--ink2)}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
.controls{display:flex;flex-wrap:wrap;gap:12px 18px;align-items:end;padding:12px 24px;max-width:1400px;margin:0 auto}
label{display:flex;flex-direction:column;font-size:12px;color:var(--ink2);gap:3px}
select{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);min-width:140px}
.tabs{display:flex;gap:4px;padding:0 24px;max-width:1400px;margin:0 auto;flex-wrap:wrap}
.tabs button{font:inherit;border:0;background:none;color:var(--ink2);padding:8px 12px;border-bottom:2px solid transparent;cursor:pointer}
.tabs button.on{color:var(--ink);border-bottom-color:var(--accent);font-weight:600}
main{max-width:1400px;margin:0 auto;padding:16px 24px 60px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:16px}
.card h2{font-size:16px;margin:0 0 4px}.card .sub{color:var(--ink2);font-size:13px;margin:0 0 8px}
.row{display:flex;gap:16px;flex-wrap:wrap}.row>.card{flex:1 1 420px;min-width:0}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:4px 8px;border-bottom:1px solid var(--line)}
th{color:var(--ink2);font-weight:600}td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.click{cursor:pointer}tr.click:hover,tr.on{background:var(--sel)}
.note{color:var(--ink2);font-size:12px}#err{border-color:var(--bad);color:var(--bad)}
#loading{padding:60px;text-align:center;color:var(--ink2)}.hide{display:none!important}
.methods li{margin-bottom:6px}
@media (max-width:640px){header,.controls,.tabs,main{padding-left:16px;padding-right:16px}select{min-width:110px}}
</style></head><body>
<header><h1>Breg marker explorer</h1>
<p>__NCELLS__ B cells from 11 datasets. Each data point is one sample's cells in a group (pseudobulk, at least __MINC__ cells); a box needs at least __MINB__ samples. Blood and each tissue are analysed separately.</p></header>
<div class="bar"><nav class="pages" id="pages"><button data-p="ex" class="on">Breg marker explorer</button><button data-p="dis">Disease &amp; Breg markers</button><button data-p="refs">References</button></nav><div class="controls">
<span id="disSel" class="hide" style="display:contents"><label>Disease<select id="dDis"></select></label>
<label>Subtype level<select id="dLevel"></select></label>
<label title="Compare the whole disease group with the reference, or each disease subtype separately.">Compare<select id="dCmp"><option value="dis">Disease (all) vs reference</option><option value="sub">Each disease subtype vs reference</option></select></label></span>
<span id="exSel" style="display:contents"><label>Marker<select id="marker"></select></label>
<label>Compartment<select id="comp"></select></label>
<label>Subtype level<select id="level"></select></label>
<label>Split by<select id="split"></select></label>
<label id="grpWrap">Subtype<select id="grp"></select></label></span>
<label title="A gene counts as detected in a group when at least this % of the group's cells express it (pooled over samples).">Detected if ≥ (% cells)<select id="thr"><option>0.5</option><option selected>1</option><option>2</option><option>5</option><option>10</option></select></label>
<label title="A pair is marked significant when BH FDR &lt; 0.05 AND |Cliff's δ| is at least this (0.15 small, 0.33 medium, 0.47 large).">Min |Cliff's δ|<select id="eff"><option value="0">0 (FDR only)</option><option value="0.15" selected>0.15 small</option><option value="0.33">0.33 medium</option><option value="0.47">0.47 large</option></select></label>
</div><div class="tabs" id="tabs"></div></div>
<div id="loading">Loading…</div>
<main class="hide" id="main">
<div class="card hide" id="err"></div>
<div id="pgDis" class="hide">
 <div class="card" id="dSummary"></div>
 <div class="card"><h2 id="dHeatTitle">Marker screen</h2><p class="sub" id="dHeatSub"></p><div id="dHeat"></div><p class="note" id="dHeatNote"></p></div>
 <div class="card"><h2>Candidate markers</h2><p class="sub" id="dRankSub"></p>
  <label style="flex-direction:row;gap:8px;align-items:center"><input type="checkbox" id="dOnlyPass" checked> only marker × subtype pairs that pass the detection, FDR and effect gates</label>
  <div id="dRank" style="margin-top:8px;max-height:520px;overflow:auto"></div></div>
 <div class="card"><h2>Where each marker is expressed</h2><p class="sub">Dot size = % of cells expressing (pooled over samples); colour = mean log-normalised expression across samples. Columns: each subtype × condition. Click a dot for details.</p><div id="dDot"></div></div>
 <div class="row"><div class="card"><h2 id="dBoxTitle">Details</h2><p class="sub" id="dBoxSub">Click a heatmap cell, a table row or a dot.</p><div id="dBox"></div></div>
  <div class="card"><h2 id="dCoTitle">Within-disease co-expression</h2><p class="sub" id="dCoSub"></p><div id="dCo"></div></div></div>
</div>
<div id="pgEx">
<div class="card" id="detBanner"></div>
<section data-tab="cor"><div class="card"><h2 id="corTitle"></h2><p class="sub" id="corSub"></p><div id="corPlot"></div>
 <p class="note">Colour = Spearman r between pseudobulk values, after removing differences between datasets. Asterisks = BH FDR within the row (* &lt;0.05, ** &lt;0.01, *** &lt;0.001). Blank = one of the two genes is below the detection threshold in that group. Hover a cell for the test across groups: heterogeneity of r across subtypes (Cochran's Q) or the difference from the reference condition of the same dataset (Fisher z).</p></div></section>
<section data-tab="expr"><div class="card"><h2 id="exTitle"></h2><p class="sub" id="exSub"></p>
 <label style="flex-direction:row;gap:8px;align-items:center">Metric <select id="metric"><option value="expr">Mean log-normalised expression</option><option value="pct">% of cells expressing</option></select></label>
 <div id="exPlot"></div><p class="note" id="exNote"></p></div></section>
<section data-tab="genes">
 <div class="card"><h2 id="gTitle"></h2><p class="sub" id="gSub"></p><div id="gHeat"></div></div>
 <div class="row">
  <div class="card" id="gTableCard"><h2>Top 25 co-expressed genes in one group</h2><p class="sub">Genes expressed in ≥1% of the group's cells; ribosomal and mitochondrial genes excluded. Click a gene to plot it.</p>
   <label>Group<select id="gBox"></select></label><div id="gTable" style="margin-top:8px"></div></div>
  <div class="card"><h2 id="gbTitle"></h2><p class="sub" id="gbSub"></p><div id="gBoxPlot"></div></div>
 </div></section>
<section data-tab="tf">
 <div class="card"><h2 id="tTitle"></h2><p class="sub" id="tSub"></p><div id="tHeat"></div></div>
 <div class="row">
  <div class="card" id="tTableCard"><h2>Top 15 TFs in one group</h2><p class="sub">Ranked by |r| with the marker. Click a TF to plot it.</p><label>Group<select id="tBox"></select></label><div id="tTable" style="margin-top:8px"></div></div>
  <div class="card"><h2 id="tbTitle"></h2><p class="sub" id="tbSub"></p><div id="tBoxPlot"></div></div>
 </div></section>
<section data-tab="methods"><div class="card methods"><h2>Methods</h2><ul>
<li><b>Data:</b> the final B-cell object (__NCELLS__ cells, 11 datasets; MS and SLE excluded). Pass 1 summed log-normalised expression, the number of expressing cells and the per-cell decoupler scores for each sample × subtype. All statistics run on these pseudobulks.</li>
<li><b>Pseudobulk:</b> sample × group with at least __MINC__ cells. A box needs at least __MINB__ pseudobulks and a correlation at least __MINR__.</li>
<li><b>Compartments:</b> each <code>tissue_group</code> is analysed on its own. ADT levels exist only where the compartment has a CITE-seq dataset (PBMC = COMBAT, tonsil = Tonsil CITE, lymph node = Engelbrecht), so they are per dataset.</li>
<li><b>Pairwise tests:</b> two-sided Mann–Whitney U, with BH correction for each feature across the pairs of a view.
 <ul>
 <li>Subtype split: all pairs of groups.</li>
 <li>Disease or disease-subtype split: each condition against the reference of the same dataset (healthy; uninvolved ileum; SLN-negative). Datasets without a reference (tumour, adjacent normal, metastasis) get all pairs of their conditions.</li>
 <li>Only significant pairs are drawn. A pair counts as significant when FDR &lt; 0.05, |Cliff's δ| ≥ the chosen minimum, and the gene is detected (≥ threshold % of cells) in at least one of the two groups. The title gives a Kruskal–Wallis test across all groups.</li>
 <li>Subtypes from the same sample are treated as independent.</li>
 </ul></li>
<li><b>Correlations:</b> Spearman on pseudobulk values centred within dataset (datasets with only one pseudobulk in a group are dropped), with a t-approximation p-value and BH correction.
 <ul>
 <li>Test across subtypes: Cochran's Q on Fisher-z values.</li>
 <li>Test across conditions: Fisher z difference from the same dataset's reference.</li>
 </ul></li>
<li><b>Co-expressed genes:</b> genes expressed in at least 1% of the group's cells. RPS/RPL/MT- genes are excluded. With a disease split, heatmap rows are that subtype's own top 25.</li>
<li><b>TFs and pathways:</b> decoupler ULM is computed per cell in closed form over all 11,388 genes.
 <ul>
 <li>Networks: CollecTRI (__NTF__ TFs with ≥5 targets) and PROGENy top-500 (14 pathways).</li>
 <li>Agreement with <code>decoupler.mt.ulm</code>: r = 0.99. The only difference is that decoupler drops genes that are zero in a batch of cells.</li>
 </ul></li>
<li><b>Excluded / missing data:</b> the MS (GSE144744) and SLE (GSE189050) datasets are excluded from this report. A gene with zero detection across a whole dataset is treated as <i>not measured</i> in that dataset (absent from its gene matrix, e.g. IL12A and THBS1 in Tonsil CITE, HAVCR1 in COMBAT). Those samples are left out of that gene's boxes, tests and % expressing, and their groups show as "not measured".</li>
<li><b>Sparse markers:</b> IL10, FOXP3 and IDO1 are expressed in &lt; 0.1% of blood B cells, so with the default threshold they are not detected (n.d.) in blood.</li>
<li><b>Sharing:</b> unzip the folder and open <code>index.html</code>. Keep the <code>data/</code> and <code>lib/</code> folders next to it. It will not load if opened from inside the zip without extracting.</li>
<li><b>Disease &amp; Breg markers page:</b> each disease is taken within one compartment and one dataset.
 <ul>
 <li><b>Reference:</b> the same dataset's healthy samples (Crohn's: uninvolved ileum; melanoma SLN: SLN-negative). The reference may be as small as 3 samples (flagged when fewer than 5); disease groups need at least 5.</li>
 <li><b>Cancer:</b> one disease per cancer compartment (tumour, metastasis, adjacent normal), with cancer types as subtypes and no reference. Cancer types are compared with each other (Kruskal–Wallis).</li>
 <li><b>Tests:</b> Mann–Whitney U with Cliff's δ, BH-corrected within each disease × level.</li>
 <li><b>Specificity:</b> δ of a subtype against the other subtypes of the same level, using disease samples only.</li>
 <li><b>Candidate table:</b> keeps marker × subtype pairs where the marker is detected (≥ threshold % of cells in the disease or the reference) and that differ from the reference (FDR &lt; 0.05, |δ| ≥ minimum). They are ranked by |δ|; ties go to consistency across disease subtypes, then specificity.</li>
 <li><b>Co-expression:</b> Spearman correlation on that subtype's disease samples.</li>
 </ul></li>
</ul><p class="note">Generated __DATE__ by <a href="https://github.com/AtheerAS" target="_blank" rel="noopener">Atheer Alsayah</a>. Data sources: see References.</p></div></section>
<section data-tab="refs"><div class="card methods"><h2>References: datasets</h2>
<p class="sub">The 11 single-cell datasets behind this explorer. The atlas also contains a multiple sclerosis (GSE144744) and a lupus (GSE189050) dataset, which are excluded from this report.</p>
<div style="overflow-x:auto"><table><tr><th>Dataset</th><th>Tissue / conditions</th><th>Source</th><th>Publication</th></tr><tr><td><b>COVID_COMBAT</b></td><td>Blood (PBMC): COVID-19, sepsis, influenza, healthy; CITE-seq</td><td>COMBAT consortium</td><td>COMBAT Consortium (Ahern DJ et al.). A blood atlas of COVID-19 defines hallmarks of disease severity and specificity. <i>Cell</i> 2022<br><a href="https://doi.org/10.1016/j.cell.2022.01.012" target="_blank" rel="noopener">10.1016/j.cell.2022.01.012</a></td></tr><tr><td><b>GSE271896</b></td><td>Blood (PBMC): healthy adults</td><td>GEO GSE271896</td><td>Gong Q et al. Multi-omic profiling reveals age-related immune dynamics in healthy adults. <i>Nature</i> 2025 <span class='note'>(GEO series: “Deep longitudinal immune profiling reveals reprogramming of memory T cells that links to B cell dysregulation with age”)</span><br><a href="https://doi.org/10.1038/s41586-025-09686-5" target="_blank" rel="noopener">10.1038/s41586-025-09686-5</a></td></tr><tr><td><b>GSE275067</b></td><td>Blood (PBMC): healthy adults (fixed RNA)</td><td>GEO GSE275067</td><td>Gong Q et al. <i>Nature</i> 2025 (same study as GSE271896)<br><a href="https://doi.org/10.1038/s41586-025-09686-5" target="_blank" rel="noopener">10.1038/s41586-025-09686-5</a></td></tr><tr><td><b>GSE214974</b></td><td>Blood B cells: primary Sjögren's syndrome, healthy</td><td>GEO GSE214974</td><td>Arvidsson G et al. Multimodal single-cell sequencing of B cells in primary Sjögren's syndrome. <i>Arthritis Rheumatol</i> 2024<br><a href="https://doi.org/10.1002/art.42683" target="_blank" rel="noopener">10.1002/art.42683</a></td></tr><tr><td><b>GSE221297</b></td><td>Blood (PBMC): type 1 diabetes (new onset, partial remission), healthy</td><td>GEO GSE221297</td><td>Zhong T et al. TGF-β-mediated crosstalk between TIGIT<sup>+</sup> Tregs and CD226<sup>+</sup>CD8<sup>+</sup> T cells in the progression and remission of type 1 diabetes. <i>Nat Commun</i> 2024<br><a href="https://doi.org/10.1038/s41467-024-53264-8" target="_blank" rel="noopener">10.1038/s41467-024-53264-8</a></td></tr><tr><td><b>TonsilAtlas</b></td><td>Tonsil: healthy (scRNA-seq, Multiome)</td><td>Tonsil Atlas (CNAG-CRG)</td><td>Massoni-Badosa R et al. An atlas of cells in the human tonsil. <i>Immunity</i> 2024<br><a href="https://doi.org/10.1016/j.immuni.2024.01.006" target="_blank" rel="noopener">10.1016/j.immuni.2024.01.006</a></td></tr><tr><td><b>TonsilAtlas_CITE</b></td><td>Tonsil: healthy (CITE-seq)</td><td>Tonsil Atlas (CNAG-CRG)</td><td>Massoni-Badosa R et al. <i>Immunity</i> 2024 (same study)<br><a href="https://doi.org/10.1016/j.immuni.2024.01.006" target="_blank" rel="noopener">10.1016/j.immuni.2024.01.006</a></td></tr><tr><td><b>Engelbrecht2025</b></td><td>Sentinel lymph node: melanoma (SLN-positive / negative); CITE-seq</td><td>Zenodo 10.5281/zenodo.18177025</td><td>Engelbrecht E et al. Single-cell transcriptomics of melanoma sentinel lymph nodes identifies immune cell signatures associated with metastasis. <i>JCI Insight</i> 2025<br><a href="https://doi.org/10.1172/jci.insight.183080" target="_blank" rel="noopener">10.1172/jci.insight.183080</a></td></tr><tr><td><b>GSE134809</b></td><td>Ileum: Crohn's disease (involved / uninvolved)</td><td>GEO GSE134809</td><td>Martin JC et al. Single-cell analysis of Crohn's disease lesions identifies a pathogenic cellular module associated with resistance to anti-TNF therapy. <i>Cell</i> 2019<br><a href="https://doi.org/10.1016/j.cell.2019.08.008" target="_blank" rel="noopener">10.1016/j.cell.2019.08.008</a></td></tr><tr><td><b>GSE233236</b></td><td>Tumour and adjacent normal tissue: 8 cancer types</td><td>GEO GSE233236</td><td>Yang Y et al. Pan-cancer single-cell dissection reveals phenotypically distinct B cell subtypes. <i>Cell</i> 2024<br><a href="https://doi.org/10.1016/j.cell.2024.06.038" target="_blank" rel="noopener">10.1016/j.cell.2024.06.038</a></td></tr><tr><td><b>OriginalCohort</b></td><td>Tumour and metastasis: 7 cancer types, compiled from 15 studies (below)</td><td>Compiled B-cell cohort</td><td>See the 15 source studies below</td></tr></table></div>
<h2 style="margin-top:16px">OriginalCohort: 15 source studies</h2><ol><li>Azizi E et al. Single-cell map of diverse immune phenotypes in the breast tumor microenvironment. <i>Cell</i> 2018 · <a href="https://doi.org/10.1016/j.cell.2018.05.060" target="_blank" rel="noopener">10.1016/j.cell.2018.05.060</a></li><li>Bi K et al. Tumor and immune reprogramming during immunotherapy in advanced renal cell carcinoma. <i>Cancer Cell</i> 2021 · <a href="https://doi.org/10.1016/j.ccell.2021.02.015" target="_blank" rel="noopener">10.1016/j.ccell.2021.02.015</a></li><li>Braun DA et al. Progressive immune dysfunction with advancing disease stage in renal cell carcinoma. <i>Cancer Cell</i> 2021 · <a href="https://doi.org/10.1016/j.ccell.2021.02.013" target="_blank" rel="noopener">10.1016/j.ccell.2021.02.013</a></li><li>Chan JM et al. Signatures of plasticity, metastasis, and immunosuppression in an atlas of human small cell lung cancer. <i>Cancer Cell</i> 2021 · <a href="https://doi.org/10.1016/j.ccell.2021.09.008" target="_blank" rel="noopener">10.1016/j.ccell.2021.09.008</a></li><li>Kim N et al. Single-cell RNA sequencing demonstrates the molecular and cellular reprogramming of metastatic lung adenocarcinoma. <i>Nat Commun</i> 2020 · <a href="https://doi.org/10.1038/s41467-020-16164-1" target="_blank" rel="noopener">10.1038/s41467-020-16164-1</a></li><li>Krishna C et al. Single-cell sequencing links multiregional immune landscapes and tissue-resident T cells in ccRCC to tumor topology and therapy efficacy. <i>Cancer Cell</i> 2021 · <a href="https://doi.org/10.1016/j.ccell.2021.03.007" target="_blank" rel="noopener">10.1016/j.ccell.2021.03.007</a></li><li>Li H et al. Dysfunctional CD8 T cells form a proliferative, dynamically regulated compartment within human melanoma. <i>Cell</i> 2019 · <a href="https://doi.org/10.1016/j.cell.2018.11.043" target="_blank" rel="noopener">10.1016/j.cell.2018.11.043</a></li><li>Maynard A et al. Therapy-induced evolution of human lung cancer revealed by single-cell RNA sequencing. <i>Cell</i> 2020 · <a href="https://doi.org/10.1016/j.cell.2020.07.017" target="_blank" rel="noopener">10.1016/j.cell.2020.07.017</a></li><li>Pelka K et al. Spatially organized multicellular immune hubs in human colorectal cancer. <i>Cell</i> 2021 · <a href="https://doi.org/10.1016/j.cell.2021.08.003" target="_blank" rel="noopener">10.1016/j.cell.2021.08.003</a></li><li>Qian J et al. A pan-cancer blueprint of the heterogeneous tumor microenvironment revealed by single-cell profiling. <i>Cell Res</i> 2020 · <a href="https://doi.org/10.1038/s41422-020-0355-0" target="_blank" rel="noopener">10.1038/s41422-020-0355-0</a></li><li>Vishwakarma et al. <span class='note'>(reference to be added)</span></li><li>Wu SZ et al. A single-cell and spatially resolved atlas of human breast cancers. <i>Nat Genet</i> 2021 · <a href="https://doi.org/10.1038/s41588-021-00911-1" target="_blank" rel="noopener">10.1038/s41588-021-00911-1</a></li><li>Yost KE et al. Clonal replacement of tumor-specific T cells following PD-1 blockade. <i>Nat Med</i> 2019 · <a href="https://doi.org/10.1038/s41591-019-0522-3" target="_blank" rel="noopener">10.1038/s41591-019-0522-3</a></li><li>Zhang Y et al. Single-cell analyses reveal key immune cell subsets associated with response to PD-L1 blockade in triple-negative breast cancer. <i>Cancer Cell</i> 2021 · <a href="https://doi.org/10.1016/j.ccell.2021.09.010" target="_blank" rel="noopener">10.1016/j.ccell.2021.09.010</a></li><li>Zilionis R et al. Single-cell transcriptomics of human and mouse lung cancers reveals conserved myeloid populations across individuals and species. <i>Immunity</i> 2019 · <a href="https://doi.org/10.1016/j.immuni.2019.03.009" target="_blank" rel="noopener">10.1016/j.immuni.2019.03.009</a></li></ol>
<h2 style="margin-top:16px">Methods and tools</h2><ul><li>scVI: Lopez R et al. Deep generative modeling for single-cell transcriptomics. <i>Nat Methods</i> 2018 · <a href="https://doi.org/10.1038/s41592-018-0229-2" target="_blank" rel="noopener">10.1038/s41592-018-0229-2</a></li><li>scArches: Lotfollahi M et al. Mapping single-cell data to reference atlases by transfer learning. <i>Nat Biotechnol</i> 2022 · <a href="https://doi.org/10.1038/s41587-021-01001-7" target="_blank" rel="noopener">10.1038/s41587-021-01001-7</a></li><li>decoupler: Badia-i-Mompel P et al. decoupleR: ensemble of computational methods to infer biological activities from omics data. <i>Bioinform Adv</i> 2022 · <a href="https://doi.org/10.1093/bioadv/vbac016" target="_blank" rel="noopener">10.1093/bioadv/vbac016</a></li><li>CollecTRI: Müller-Dott S et al. Expanding the coverage of regulons from high-confidence prior knowledge for accurate estimation of transcription factor activities. <i>Nucleic Acids Res</i> 2023 · <a href="https://doi.org/10.1093/nar/gkad841" target="_blank" rel="noopener">10.1093/nar/gkad841</a></li><li>PROGENy: Schubert M et al. Perturbation-response genes reveal signaling footprints in cancer gene expression. <i>Nat Commun</i> 2018 · <a href="https://doi.org/10.1038/s41467-017-02391-6" target="_blank" rel="noopener">10.1038/s41467-017-02391-6</a></li><li>Plotly.js 2.35.2 (interactive plots)</li></ul>
<p class="note">Generated __DATE__ by <a href="https://github.com/AtheerAS" target="_blank" rel="noopener">Atheer Alsayah</a>.</p></div></section>
</div>
</main>
<script src="lib/plotly.min.js"></script>
<script>
const $=id=>document.getElementById(id);let META,D,M;const cache={};
window.BREG_META=d=>{META=d};window.BREG_DATA=(c,m,d)=>{cache[c+'__'+m]=d};
let st={tab:'cor',marker:'IL10',comp:'PBMC',level:'l2',split:'none',grp:null,gene:null,tf:null};
const LV={overall:'All B cells',main:'Main annotation',l2:'Annotation level 2',adt_main:'ADT main (protein)',adt_sub:'ADT subset (protein)'};
const SP={none:'None (compare subtypes)',disease:'Disease',subtype:'Disease subtype'};
const CP={PBMC:'Blood (PBMC)',tonsil:'Tonsil',lymph_node:'Lymph node (melanoma SLN)',ileum:'Ileum (Crohn’s)',adjacent_normal:'Adjacent normal tissue',tumor:'Tumour',metastasis:'Metastasis'};
const TABS=[['cor','1 · Correlation with markers'],['expr','2 · Expression'],['genes','3 · Co-expressed genes'],['tf','4 · TFs & pathways'],['methods','Methods'],['refs','References']];
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const star=q=>q==null?'':q>=3?'***':q>=2?'**':q>=1.30103?'*':'';
const THR=()=>+$('thr').value,EFF=()=>+$('eff').value;
const fq=q=>q==null?'n/a':'FDR '+(q>=10?'<1e-10':q>=1.30103?Math.pow(10,-q).toExponential(1):Math.pow(10,-q).toFixed(2));
const pc=v=>v==null?'n/a':(v<0.01?'<0.01':v<1?v.toFixed(2):v.toFixed(1))+'%';
const dsn=d=>d.replace(/^(GSE\d+)_healthy_pbmc$/,'Healthy cohort $1').replace(/^GSE\d+_/,'').replace('_healthy_pbmc',' healthy').replace('Engelbrecht2025_melanomaSLN','Engelbrecht').replace('OriginalCohort_7cancer','OrigCohort').replace('COVID_COMBAT','COMBAT');
function showErr(e){const el=$('err');el.classList.remove('hide');el.innerHTML='<b>Something went wrong:</b> '+String(e&&e.message||e)+'<br><span class="note">Please report this message, your browser and what you clicked.</span>';console.error(e)}
window.addEventListener('error',e=>showErr(e.error||e.message));window.addEventListener('unhandledrejection',e=>showErr(e.reason));
function loadScript(src){return new Promise((res,rej)=>{const s=document.createElement('script');s.src=src;s.onload=()=>res();s.onerror=()=>rej(new Error('could not load '+src+'. If you opened index.html from inside the zip, extract the whole folder first.'));document.head.appendChild(s)})}
function expand(x){const o={};if(!x)return o;const r=(x.hi-x.lo)/999;x.b.forEach((b,i)=>{o[b]=[0,1,2,3,4].map(j=>x.q[j][i]==null?null:x.lo+x.q[j][i]*r).concat([null,x.d[i]])});return o}
async function getData(c,m){const k=c+'__'+m;if(!cache[k])await loadScript('data/'+k+'.js');const d=cache[k];
 if(!d._x){d.store.bx=d.store.bx.map(expand);d.pct.bx=expand(d.pct.bx);d._x=1}return d}
function C(){return META.comps[st.comp]}
function viewBoxes(){const c=C(),v=c.views[st.level+'|'+st.split]||[];return st.split==='none'?v:v.filter(b=>c.boxes[b][2]===st.grp)}
function blabel(b){const x=C().boxes[b];return st.split==='none'?x[2]:(dsn(x[3])+' · '+x[4])}
const mi=()=>META.markers.indexOf(st.marker),mdet=b=>C().det_m[b][mi()];
function layout(extra){const ink=css('--ink'),line=css('--line');return Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:ink,size:12,family:'system-ui,sans-serif'},margin:{l:60,r:20,t:20,b:40},hoverlabel:{bgcolor:css('--panel'),font:{color:ink}}},extra||{})}
const cfg={displaylogo:false,responsive:true,toImageButtonOptions:{format:'svg'}};
function opt(sel,items,val){sel.innerHTML=items.map(([v,t])=>`<option value="${v}">${t}</option>`).join('');sel.value=items.some(i=>i[0]===val)?val:(items[0]||[''])[0];return sel.value}
function controls(){
 st.marker=opt($('marker'),META.markers.map(m=>[m,m]),st.marker);
 st.comp=opt($('comp'),Object.keys(META.comps).map(c=>[c,CP[c]||c]),st.comp);
 const c=C(),lv=[...new Set(Object.keys(c.views).map(v=>v.split('|')[0]))];
 st.level=opt($('level'),lv.map(l=>[l,LV[l]+(l.startsWith('adt')?' — '+dsn(c.adt_dataset[0]||''):'')]),st.level);
 const sp=Object.keys(c.views).filter(v=>v.startsWith(st.level+'|')).map(v=>v.split('|')[1]);
 st.split=opt($('split'),sp.map(s=>[s,SP[s]]),st.split);
 const show=st.split!=='none';$('grpWrap').classList.toggle('hide',!show);
 if(show){const gs=[...new Set((c.views[st.level+'|'+st.split]||[]).map(b=>c.boxes[b][2]))];st.grp=opt($('grp'),gs.map(g=>[g,g]),st.grp)}}
function where(){return `${CP[st.comp]} · ${LV[st.level]} · split: ${SP[st.split]}${st.split!=='none'?' · '+st.grp:''}`}
function heat(el,rowsLab,colsLab,Z,Q,hov,h,onclick,ctitle){
 const txt=Z.map((r,i)=>r.map((v,j)=>v==null?'':star(Q[i][j])));
 el.innerHTML='';Plotly.newPlot(el,[{type:'heatmap',x:colsLab,y:rowsLab,z:Z,text:txt,texttemplate:'%{text}',textfont:{size:11},customdata:hov,hovertemplate:'%{customdata}<extra></extra>',zmin:-1,zmax:1,
  colorscale:[[0,css('--accent')],[0.5,css('--line')],[1,css('--dis')]],colorbar:{title:{text:ctitle||'r'},thickness:12,len:.8},xgap:1,ygap:1,hoverongaps:false}],
  layout({height:h,margin:{l:10,r:10,t:10,b:10},yaxis:{autorange:'reversed',automargin:true,type:'category'},xaxis:{side:'top',automargin:true,type:'category',tickangle:-45}}),cfg);
 if(onclick)el.on('plotly_click',e=>onclick(e.points[0]))}
// ---- boxplot with pairwise significance brackets (significant pairs only) ----
function boxplot(el,bxd,pairs,kw,ytitle,titleEl,subEl,name,scale){
 const c=C(),bs=viewBoxes().filter(b=>bxd[b]);scale=scale||1;
 if(titleEl)titleEl.textContent=name;
 const kwq=kw?kw[st.level+'|'+st.split]:null;
 if(subEl)subEl.textContent=where()+(kwq!=null?` · Kruskal–Wallis across groups p ${kwq>=10?'<1e-10':Math.pow(10,-kwq).toExponential(1)}`:'');
 if(!bs.length){Plotly.purge(el);el.innerHTML='<p class="note">No groups with enough samples in this view.</p>';return}
 const S=b=>bxd[b].slice(0,6).map(v=>v==null?null:v*scale),det=b=>bxd[b][6],nd=b=>det(b)!=null&&det(b)<THR();
 const lab=bs.map(blabel),pos={};bs.forEach((b,i)=>pos[b]=i);
 const col=bs.map(b=>nd(b)?css('--muted'):st.split==='none'?css('--accent'):(c.boxes[b][5]?css('--ref'):css('--dis')));
 const traces=bs.map((b,i)=>{const s=S(b);return{type:'box',x:[lab[i]],q1:[s[0]],median:[s[1]],q3:[s[2]],lowerfence:[s[3]],upperfence:[s[4]],
  marker:{color:col[i]},line:{color:col[i],width:1.5},fillcolor:col[i]+'33',showlegend:false,name:'',hoverinfo:'skip'}});
 traces.push({type:'scatter',mode:'markers',x:lab,y:bs.map(b=>S(b)[1]),marker:{size:22,opacity:0},showlegend:false,
  customdata:bs.map(b=>{const s=S(b),x=c.boxes[b];return `<b>${blabel(b)}</b>${x[5]?' (reference)':''}<br>median ${+s[1].toPrecision(3)} · IQR ${+s[0].toPrecision(3)}–${+s[2].toPrecision(3)}<br>${x[6]} samples · ${x[7].toLocaleString()} cells`+(det(b)!=null?`<br>cells expressing (pooled): ${pc(det(b))}${nd(b)?' — not detected':''}`:'')}),hovertemplate:'%{customdata}<extra></extra>'});
 const top=Math.max(...bs.map(b=>S(b)[4])),bot=Math.min(...bs.map(b=>S(b)[3])),pad=(top-bot)*0.07||0.01;
 const sig=(pairs||[]).filter(p=>p[0] in pos&&p[1] in pos&&p[2]>=1.30103&&Math.abs(p[3])>=EFF()&&(p[4]==null||p[4]>=THR()))
  .map(p=>({a:Math.min(pos[p[0]],pos[p[1]]),b:Math.max(pos[p[0]],pos[p[1]]),p})).sort((x,y)=>(x.b-x.a)-(y.b-y.a)||x.a-y.a);
 const lv=[];sig.forEach(s=>{let l=0;while((lv[l]||[]).some(o=>!(s.b<=o.a||s.a>=o.b)))l++;(lv[l]=lv[l]||[]).push(s);s.l=l});
 const shapes=[],ann=[];
 sig.forEach(s=>{const y=top+pad*(1.4+s.l*1.25),[b0,b1,q,d]=s.p;
  shapes.push({type:'path',path:`M ${s.a} ${y-pad*0.35} L ${s.a} ${y} L ${s.b} ${y} L ${s.b} ${y-pad*0.35}`,xref:'x',yref:'y',line:{color:css('--ink2'),width:1}});
  ann.push({x:(s.a+s.b)/2,y:y,xref:'x',yref:'y',text:star(q),showarrow:false,yshift:7,font:{size:12,color:css('--ink')},
   hovertext:`${blabel(b1)} vs ${blabel(b0)}<br>${fq(q)} · Cliff's δ ${d>0?'+':''}${d} (${d>0?'higher':'lower'} in ${blabel(b1)})`})});
 bs.forEach((b,i)=>{const t=(c.boxes[b][5]?'ref':'')+(nd(b)?(c.boxes[b][5]?' · ':'')+'n.d.':'');if(t)ann.push({x:i,y:S(b)[4],xref:'x',yref:'y',text:t,showarrow:false,yshift:10,font:{size:11,color:css('--ink2')}})});
 const nl=lv.length,ymax=top+pad*(2.2+nl*1.25);
 el.innerHTML='';Plotly.newPlot(el,traces,layout({height:440+nl*14,shapes,annotations:ann,showlegend:false,
  yaxis:{title:{text:ytitle},range:[bot-pad,ymax],gridcolor:css('--line'),zeroline:false,automargin:true},
  xaxis:{type:'category',categoryorder:'array',categoryarray:lab,tickangle:-35,automargin:true}}),cfg);
 return sig.length}
function gateNote(n){return ` Brackets = significant pairs only (Mann–Whitney U, BH FDR < 0.05, |Cliff's δ| ≥ ${EFF()}, detected in ≥ ${THR()}% of cells in at least one group); ${n} shown. Hover a star for the details. Grey boxes = n.d. (below detection).`}
function renderCor(){
 const c=C(),m=st.marker,R=M.cor,bs=viewBoxes(),k=mi(),others=META.markers.map((x,i)=>i).filter(i=>i!==k);
 $('corTitle').textContent=`${m}: correlation with the other Breg markers`;$('corSub').textContent=where();
 const rows=bs.filter(b=>R.mk_r[b]!=null),dm=b=>c.det_m[b];
 if(!rows.length){Plotly.purge($('corPlot'));$('corPlot').innerHTML=`<p class="note">Not enough samples (need ≥${META.meta.min_cor}) in any group of this view.</p>`;return}
 if(!rows.some(b=>dm(b)[k]>=THR())){Plotly.purge($('corPlot'));$('corPlot').innerHTML=`<p class="note"><b>${m} is below the detection threshold (${THR()}% of cells) in every group of this view</b>, so its correlations are not interpretable. Lower the threshold to see them anyway.</p>`;return}
 const ok=(b,i)=>dm(b)[k]>=THR()&&dm(b)[i]>=THR(),ri=i=>i>k?i-1:i;
 const Z=rows.map(b=>others.map(i=>ok(b,i)?R.mk_r[b][i]:null)),Q=rows.map(b=>others.map(i=>R.mk_q[b][i]));
 const hov=rows.map(b=>others.map(i=>`${m} vs ${META.markers[i]}<br>${blabel(b)}<br>`+(ok(b,i)?`r = ${R.mk_r[b][i]}  (${fq(R.mk_q[b][i])})<br>n samples = ${R.n[b]}`+(R.across[b]&&R.across[b][i]!=null?`<br>across test: ${fq(R.across[b][i])}`:''):`not shown: below detection (${m} ${pc(dm(b)[k])}, ${META.markers[i]} ${pc(dm(b)[i])} of cells)`)+(c.boxes[b][5]?'<br>(reference condition)':'')));
 heat($('corPlot'),rows.map(b=>blabel(b)+` (n=${R.n[b]})`),others.map(i=>META.markers[i]),Z,Q,hov,Math.max(260,90+rows.length*24))}
function renderExpr(){
 const m=st.marker,met=$('metric').value,i=M.store.names.indexOf(m);
 const n=met==='pct'?boxplot($('exPlot'),M.pct.bx,M.pct.pairs,M.pct.kw,'% of cells expressing (per sample)',$('exTitle'),$('exSub'),`${m} expression`,100)
  :boxplot($('exPlot'),M.store.bx[i],M.store.pairs[i],M.store.kw[i],'mean log-normalised expression',$('exTitle'),$('exSub'),`${m} expression`);
 $('exNote').textContent=(st.split==='none'?'All pairs of groups tested.':'Grey = reference condition of the dataset; each condition is tested against it (datasets without a reference: all pairs).')+gateNote(n||0)}
function listTable(el,list,cur,onClick){
 if(!list||!list.length){el.innerHTML='<p class="note">Not enough samples for correlations in this group.</p>';return}
 el.innerHTML='<table><tr><th>#</th><th>Feature</th><th class="num">r</th><th class="num">FDR</th></tr>'+list.map((x,i)=>`<tr class="click${x[0]===cur?' on':''}" data-f="${x[0]}"><td>${i+1}</td><td>${x[0]}</td><td class="num">${x[1].toFixed(2)}</td><td class="num">${x[2]==null?'':(x[2]>=10?'<1e-10':Math.pow(10,-x[2]).toExponential(1))} ${star(x[2])}</td></tr>`).join('')+'</table>';
 el.querySelectorAll('tr.click').forEach(tr=>tr.onclick=()=>onClick(tr.dataset.f))}
function hasBox(f){const i=M.store.names.indexOf(f);return i>=0&&viewBoxes().some(b=>M.store.bx[i][b])}
function featBox(f,el,t,s,kind){const i=M.store.names.indexOf(f);
 if(i<0||!hasBox(f)){Plotly.purge(el);el.innerHTML='<p class="note">Pick a row above.</p>';t.textContent='';s.textContent='';return}
 const k=M.store.kind[i],n=boxplot(el,M.store.bx[i],M.store.pairs[i],M.store.kw[i],k==='tf'||k==='pathway'?'ULM activity score':'mean log-normalised expression',t,s,
  k==='tf'?`${f} activity (CollecTRI TF)`:k==='pathway'?`${f} activity (PROGENy pathway)`:`${f} expression`);
 s.textContent+=' ·'+gateNote(n||0)}
function tableSection(card,sel,tbl,key,cur,pick){
 const bs=viewBoxes().filter(b=>mdet(b)>=THR()&&M.cor[key][b]);
 if(st.split!=='none'){card.classList.add('hide');return}card.classList.remove('hide');
 const prev=sel.value;sel.innerHTML=bs.map(b=>`<option value="${b}">${blabel(b)}</option>`).join('');if(bs.map(String).includes(prev))sel.value=prev;
 const draw=()=>listTable(tbl,bs.length?M.cor[key][sel.value]:null,cur(),f=>{pick(f);draw()});sel.onchange=draw;draw()}
function renderGenes(){
 const m=st.marker,R=M.cor,bs=viewBoxes(),rows=bs.filter(b=>R.hm_r[b]!=null&&mdet(b)>=THR());
 const key=rows.length?R.hm_key[rows[0]]:'overall',list=R.lists[key]||[],rr=rows.filter(b=>R.hm_key[b]===key);
 $('gTitle').textContent=`Genes co-expressed with ${m}`;
 $('gSub').textContent=(key==='overall'?`Rows: the 25 genes most correlated with ${m} across all B cells in this compartment.`:`Rows: the 25 genes most correlated with ${m} in ${st.grp} (subtype level).`)+' Colour: r within each column group. Click a row to plot that gene below.';
 if(!st.gene||!hasBox(st.gene))st.gene=list.find(hasBox)||null;
 if(rr.length){const Z=list.map((g,i)=>rr.map(b=>R.hm_r[b][i])),Q=list.map((g,i)=>rr.map(b=>R.hm_q[b][i]));
  const hov=list.map((g,i)=>rr.map(b=>`${m} vs ${g}<br>${blabel(b)}<br>r = ${R.hm_r[b][i]} (${fq(R.hm_q[b][i])})<br>n = ${R.n[b]}`));
  heat($('gHeat'),list,rr.map(blabel),Z,Q,hov,Math.max(420,140+list.length*20),p=>{st.gene=p.y;renderGeneBox();renderGeneTable()})}
 else{Plotly.purge($('gHeat'));$('gHeat').innerHTML=`<p class="note">No group in this view has enough samples with ${m} detected (≥ ${THR()}% of cells). Co-expression of an undetected gene is driven by a few cells and is not shown.</p>`}
 renderGeneTable();renderGeneBox()}
function renderGeneTable(){tableSection($('gTableCard'),$('gBox'),$('gTable'),'own_g',()=>st.gene,f=>{st.gene=f;renderGeneBox()})}
function renderGeneBox(){featBox(st.gene,$('gBoxPlot'),$('gbTitle'),$('gbSub'))}
function renderTF(){
 const m=st.marker,R=M.cor,c=C(),bs=viewBoxes(),rows=bs.filter(b=>R.tf_r[b]!=null&&mdet(b)>=THR());
 const key=rows.length?R.hm_key[rows[0]]:'overall',tl=R.tlists[key]||[],rr=rows.filter(b=>R.hm_key[b]===key);
 const names=tl.concat(c.pw_names),lab=tl.map(t=>t+' (TF)').concat(c.pw_names.map(p=>p+' (pathway)'));
 $('tTitle').textContent=`TF and pathway activity associated with ${m}`;
 $('tSub').textContent=`decoupler ULM scores (CollecTRI TFs; PROGENy pathways) averaged per sample. Rows: the 15 TFs most correlated (|r|) with ${m} `+(key==='overall'?'across all B cells in this compartment':`in ${st.grp}`)+', then the 14 PROGENy pathways. Click a row to plot it.';
 if(!st.tf||!hasBox(st.tf))st.tf=names.find(hasBox)||null;
 if(rr.length){const Z=names.map((g,i)=>rr.map(b=>i<tl.length?R.tf_r[b][i]:R.pw_r[b][i-tl.length])),Q=names.map((g,i)=>rr.map(b=>i<tl.length?R.tf_q[b][i]:R.pw_q[b][i-tl.length]));
  const hov=lab.map((g,i)=>rr.map((b,j)=>`${m} vs ${g}<br>${blabel(b)}<br>r = ${Z[i][j]} (${fq(Q[i][j])})<br>n = ${R.n[b]}`));
  heat($('tHeat'),lab,rr.map(blabel),Z,Q,hov,Math.max(460,140+lab.length*20),p=>{st.tf=p.y.replace(/ \((TF|pathway)\)$/,'');renderTFBox();renderTFTable()})}
 else{Plotly.purge($('tHeat'));$('tHeat').innerHTML=`<p class="note">No group in this view has enough samples with ${m} detected (≥ ${THR()}% of cells), so TF/pathway associations are not shown.</p>`}
 renderTFTable();renderTFBox()}
function renderTFTable(){tableSection($('tTableCard'),$('tBox'),$('tTable'),'own_tf',()=>st.tf,f=>{st.tf=f;renderTFBox()})}
function renderTFBox(){featBox(st.tf,$('tBoxPlot'),$('tbTitle'),$('tbSub'))}
function banner(){const c=C(),m=st.marker,bs=viewBoxes(),t=THR();
 if(st.tab==='methods'||st.tab==='refs'){$('detBanner').classList.add('hide');return}$('detBanner').classList.remove('hide');
 const all=mdet(c.views['overall|none'][0]),items=bs.map(b=>{const v=mdet(b);return v==null?`<span style="white-space:nowrap;color:var(--muted)">${blabel(b)}: <b>not measured</b></span>`:`<span style="white-space:nowrap;${v<t?'color:var(--muted)':''}">${blabel(b)}: <b>${pc(v)}</b>${v<t?' (n.d.)':''}</span>`}).join(' · ');
 $('detBanner').innerHTML=`<b>${m} detection in ${CP[st.comp]}</b>: ${pc(all)} of all B cells express it`+(all<t?` — <b style="color:var(--bad)">below the ${t}% detection threshold; differences and correlations for ${m} here rest on very few cells</b>`:'')+`<br><span class="note">% of cells expressing, by group in this view (pooled over samples):</span> ${items}`}

// ================= Disease & Breg markers page =================
let DIDX=[],DIS={},page='ex';window.BREG_DIS_INDEX=d=>{DIDX=d};window.BREG_DIS=(id,d)=>{DIS[id]=d};
const ds={id:null,level:'l2',cmp:'dis',sel:null};
async function getDis(id){if(!DIS[id])await loadScript('data/dis_'+id+'.js');return DIS[id]}
const seqScale=()=>[[0,css('--sel')],[1,css('--accent')]];
function condLab(X,c){if(c==='ref')return X.meta.kind==='cancer'?'':(X.meta.comp==='ileum'?'Uninvolved':X.meta.comp==='lymph_node'?'SLN-negative':'Healthy');if(c==='dis')return X.meta.kind==='cancer'?'All cancers':'All disease';return c.replace(/^Crohns_ileum_/,'').replace(/^Melanoma_SLN_/,'SLN-').replace(/^COVID_/,'COVID ')}
function dControls(X){
 const groups={};DIDX.forEach(d=>{(groups[d.comp]=groups[d.comp]||[]).push(d)});
 const sel=$('dDis');sel.innerHTML=Object.keys(groups).map(c=>`<optgroup label="${CP[c]||c}">`+groups[c].map(d=>`<option value="${d.id}">${d.label.replace(/ — .*/,'')}${d.kind==='cancer'?'':' · '+dsn(d.datasets[0])}</option>`).join('')+'</optgroup>').join('');
 if(!DIDX.some(d=>d.id===ds.id))ds.id=DIDX[0].id;sel.value=ds.id;
 if(X){const lv=Object.keys(X.levels);ds.level=opt($('dLevel'),lv.map(l=>[l,LV[l]]),ds.level);
  const hasRef=X.meta.n_ref>0;$('dCmp').disabled=!hasRef;if(!hasRef)ds.cmp='sub';$('dCmp').value=ds.cmp}}
function dSummary(X){const m=X.meta,L=X.levels[ds.level];
 const subs=m.conds.filter(c=>c!=='ref'&&c!=='dis');
 $('dSummary').innerHTML=`<b>${m.label}</b> · ${m.n_dis} disease samples`+(m.n_ref?` vs ${m.n_ref} ${m.ref_label} samples`+(m.n_ref<5?` <b style="color:var(--bad)">(small reference: n = ${m.n_ref})</b>`:''):` · <b>no healthy reference in this tissue</b>: cancer types are compared with each other`)+
 `<br><span class="note">Disease subtypes with ≥5 samples: ${subs.length?subs.map(c=>condLab(X,c)).join(', '):'none'} · Dataset${m.datasets.length>1?'s':''}: ${m.datasets.map(dsn).join(', ')} · Level: ${LV[ds.level]} (${L.groups.length} subtypes)</span>`}
// cell = marker j, group gi, cond c -> stats
const dStat=(L,gi,j,ci)=>L.box[gi][j][ci],dPct=(L,gi,j,ci)=>L.pct[gi][j][ci];
function dCols(X){const L=X.levels[ds.level],C=L.conds,out=[];
 L.groups.forEach((g,gi)=>{if(X.meta.n_ref&&ds.cmp==='dis')out.push({gi,c:'dis',lab:g});else C.filter(c=>c!=='ref'&&c!=='dis').forEach(c=>{if(L.n[gi][C.indexOf(c)])out.push({gi,c,lab:g+' · '+condLab(X,c)})})});
 if(!out.length&&!X.meta.n_ref)L.groups.forEach((g,gi)=>out.push({gi,c:'dis',lab:g}));return out}
function dTest(L,gi,j,c){const t=L.test[gi][j];if(!t)return null;if(c==='dis')return t.dis||null;return t.sub&&t.sub[c]||null}
function dHeat(X){const L=X.levels[ds.level],C=L.conds,cols=dCols(X),mk=META.markers,ri=C.indexOf('ref'),hasRef=ri>=0;
 if(hasRef){
  $('dHeatTitle').textContent='Marker screen: change vs '+X.meta.ref_label;
  $('dHeatSub').textContent=`Colour = Cliff's δ of ${ds.cmp==='dis'?'all disease samples':'each disease subtype'} vs the reference, within each subtype (red = higher in disease). Blank = below detection in both groups, not measured, or too few samples. Click a cell for details.`;
  const Z=mk.map((m,j)=>cols.map(o=>{const t=dTest(L,o.gi,j,o.c),ci=C.indexOf(o.c),pd=dPct(L,o.gi,j,ci),pr=dPct(L,o.gi,j,ri);if(!t||t[0]==null)return null;if(Math.max(pd??-1,pr??-1)<THR())return null;return t[0]}));
  const Q=mk.map((m,j)=>cols.map(o=>{const t=dTest(L,o.gi,j,o.c);return t&&t[0]!=null&&Math.abs(t[0])>=EFF()?t[1]:null}));
  const hov=mk.map((m,j)=>cols.map((o,k)=>{const t=dTest(L,o.gi,j,o.c),ci=C.indexOf(o.c),a=dStat(L,o.gi,j,ci),b=dStat(L,o.gi,j,ri);
   return `<b>${m}</b> · ${o.lab}<br>% cells: ${pc(dPct(L,o.gi,j,ci))} disease vs ${pc(dPct(L,o.gi,j,ri))} ref<br>median: ${a?a[1]:'n/a'} vs ${b?b[1]:'n/a'}<br>`+(t?`Cliff's δ ${t[0]} · ${fq(t[1])}`:'no test')+(Z[j][k]==null&&t?'<br>(hidden: below detection)':'')}));
  heat($('dHeat'),mk,cols.map(o=>o.lab),Z,Q,hov,Math.max(520,140+mk.length*22),pt=>{const k=cols.findIndex(o=>o.lab===pt.x);ds.sel={j:mk.indexOf(pt.y),gi:cols[k].gi};dDetail(X)},"Cliff's δ");
  $('dHeatNote').textContent=`Stars: BH FDR within this disease (* <0.05, ** <0.01, *** <0.001), shown only when |δ| ≥ ${EFF()}. Detection threshold ${THR()}% of cells.`}
 else{
  $('dHeatTitle').textContent='Marker screen: % of cells expressing across cancer types';
  $('dHeatSub').textContent='Colour = % of cells expressing (pooled over samples) for each subtype × cancer type. No healthy reference exists in this tissue. Hover for the Kruskal–Wallis test across cancer types.';
  const Z=mk.map((m,j)=>cols.map(o=>dPct(L,o.gi,j,C.indexOf(o.c))));const flat=Z.flat().filter(v=>v!=null).sort((a,b)=>a-b),zmax=flat.length?flat[Math.floor(flat.length*0.95)]||1:1;
  const hov=mk.map((m,j)=>cols.map(o=>{const t=L.test[o.gi][j]||{},a=dStat(L,o.gi,j,C.indexOf(o.c));return `<b>${m}</b> · ${o.lab}<br>% cells: ${pc(dPct(L,o.gi,j,C.indexOf(o.c)))} · median ${a?a[1]:'n/a'}<br>across cancer types (KW): ${fq(t.kw)}`}));
  const el=$('dHeat');el.innerHTML='';Plotly.newPlot(el,[{type:'heatmap',x:cols.map(o=>o.lab),y:mk,z:Z,zmin:0,zmax,colorscale:seqScale(),customdata:hov,hovertemplate:'%{customdata}<extra></extra>',colorbar:{title:{text:'% cells'},thickness:12},xgap:1,ygap:1,hoverongaps:false}],
   layout({height:Math.max(520,140+mk.length*22),margin:{l:10,r:10,t:10,b:10},yaxis:{autorange:'reversed',automargin:true,type:'category'},xaxis:{side:'top',automargin:true,type:'category',tickangle:-45}}),cfg);
  el.on('plotly_click',e=>{const k=cols.findIndex(o=>o.lab===e.points[0].x);ds.sel={j:mk.indexOf(e.points[0].y),gi:cols[k].gi};dDetail(X)});
  $('dHeatNote').textContent=''}}
function dRank(X){const L=X.levels[ds.level],C=L.conds,mk=META.markers,ri=C.indexOf('ref'),di=C.indexOf('dis'),subs=C.filter(c=>c!=='ref'&&c!=='dis'),rows=[];
 L.groups.forEach((g,gi)=>mk.forEach((m,j)=>{const t=L.test[gi][j]||{},pd=dPct(L,gi,j,di),pr=ri>=0?dPct(L,gi,j,ri):null,det=Math.max(pd??-1,pr??-1)>=THR();
  const st=subs.filter(s=>t.sub&&t.sub[s]&&t.sub[s][0]!=null),agree=t.dis&&t.dis[0]!=null?st.filter(s=>Math.sign(t.sub[s][0])===Math.sign(t.dis[0])&&Math.abs(t.sub[s][0])>=EFF()).length:null;
  const sp=t.spec||[null,null];
  if(ri>=0){const d=t.dis?t.dis[0]:null,q=t.dis?t.dis[1]:null,pass=det&&d!=null&&q>=1.30103&&Math.abs(d)>=EFF();
   rows.push({m,g,gi,j,pass,score:pass?Math.abs(d):-1,d,q,pd,pr,agree,nsub:st.length,sp,det})}
  else{const pass=det&&t.kw>=1.30103;const ps=subs.map(s=>dPct(L,gi,j,C.indexOf(s))).filter(v=>v!=null);
   rows.push({m,g,gi,j,pass,score:pass?(sp[0]!=null?Math.abs(sp[0]):0)+t.kw/100:-1,kw:t.kw,pmin:Math.min(...ps),pmax:Math.max(...ps),pd,sp,det})}}));
 let R=rows.filter(r=>!$('dOnlyPass').checked||r.pass);R.sort((a,b)=>b.score-a.score||(b.agree||0)-(a.agree||0)||Math.abs(b.sp[0]||0)-Math.abs(a.sp[0]||0));
 const spc=sp=>sp[0]==null?'':`${sp[0]>0?'+':''}${sp[0]}${sp[1]>=1.30103&&Math.abs(sp[0])>=EFF()?' '+star(sp[1]):''}`;
 if(ri>=0){$('dRankSub').textContent=`Marker × subtype pairs that differ between disease and ${X.meta.ref_label}, ranked by effect size. Agreement = disease subtypes whose own δ has the same direction (|δ| ≥ ${EFF()}). Specificity = δ of this subtype vs the other subtypes within the disease (+ = higher in this subtype).`;
  $('dRank').innerHTML=R.length?'<table><tr><th>Marker</th><th>Subtype</th><th>Direction</th><th class="num">% cells disease / ref</th><th class="num">Cliff\'s δ</th><th class="num">FDR</th><th class="num">Agreement</th><th class="num">Specificity</th></tr>'+R.slice(0,200).map((r,i)=>`<tr class="click" data-i="${i}"><td><b>${r.m}</b></td><td>${r.g}</td><td class="${r.d>0?'up':'down'}">${r.d>0?'↑ higher in disease':'↓ lower in disease'}</td><td class="num">${pc(r.pd)} / ${pc(r.pr)}</td><td class="num">${r.d}</td><td class="num">${fq(r.q).replace('FDR ','')} ${star(r.q)}</td><td class="num">${r.nsub?r.agree+'/'+r.nsub:'–'}</td><td class="num">${spc(r.sp)}</td></tr>`).join('')+'</table>':'<p class="note">No marker × subtype pair passes the gates. Untick the box, or lower the thresholds.</p>'}
 else{$('dRankSub').textContent='No reference in this tissue. Marker × subtype pairs whose expression differs across cancer types (Kruskal–Wallis FDR < 0.05, detected), ranked by specificity to the subtype.';
  $('dRank').innerHTML=R.length?'<table><tr><th>Marker</th><th>Subtype</th><th class="num">% cells (all)</th><th class="num">range across cancer types</th><th class="num">KW FDR</th><th class="num">Specificity</th></tr>'+R.slice(0,200).map((r,i)=>`<tr class="click" data-i="${i}"><td><b>${r.m}</b></td><td>${r.g}</td><td class="num">${pc(r.pd)}</td><td class="num">${isFinite(r.pmin)?pc(r.pmin)+' – '+pc(r.pmax):''}</td><td class="num">${fq(r.kw).replace('FDR ','')} ${star(r.kw)}</td><td class="num">${spc(r.sp)}</td></tr>`).join('')+'</table>':'<p class="note">No marker × subtype pair passes the gates.</p>'}
 $('dRank').querySelectorAll('tr.click').forEach(tr=>tr.onclick=()=>{const r=R[+tr.dataset.i];ds.sel={j:r.j,gi:r.gi};dDetail(X);$('dBox').scrollIntoView({behavior:'smooth',block:'center'})})}
function dDot(X){const L=X.levels[ds.level],C=L.conds,mk=META.markers,cs=C.filter(c=>X.meta.n_ref?(c==='ref'||(c!=='dis'||C.length===2)):c!=='dis');
 const cols=[];L.groups.forEach((g,gi)=>cs.forEach(c=>{if(L.n[gi][C.indexOf(c)])cols.push({gi,c,lab:g+' · '+(condLab(X,c)||c)})}));
 const x=[],y=[],sz=[],col=[],txt=[],cd=[];
 mk.forEach((m,j)=>cols.forEach(o=>{const ci=C.indexOf(o.c),p=dPct(L,o.gi,j,ci),b=dStat(L,o.gi,j,ci);if(p==null)return;x.push(o.lab);y.push(m);sz.push(p);col.push(b?b[5]:0);
  txt.push(`<b>${m}</b> · ${o.lab}<br>% cells: ${pc(p)}<br>mean expression: ${b?b[5]:'n/a'}<br>${L.n[o.gi][ci]} samples`);cd.push([j,o.gi])}));
 const mx=Math.max(...sz,1),el=$('dDot');el.innerHTML='';
 Plotly.newPlot(el,[{type:'scatter',mode:'markers',x,y,customdata:cd,text:txt,hovertemplate:'%{text}<extra></extra>',
  marker:{size:sz.map(v=>4+22*Math.sqrt(v/mx)),color:col,colorscale:seqScale(),colorbar:{title:{text:'mean expr'},thickness:12},line:{width:0.5,color:css('--line')}}}],
  layout({height:Math.max(560,140+mk.length*22),margin:{l:10,r:10,t:10,b:10},yaxis:{autorange:'reversed',automargin:true,type:'category',gridcolor:css('--line')},xaxis:{side:'top',automargin:true,type:'category',tickangle:-45,categoryorder:'array',categoryarray:cols.map(o=>o.lab),gridcolor:css('--line')}}),cfg);
 el.on('plotly_click',e=>{const [j,gi]=e.points[0].customdata;ds.sel={j,gi};dDetail(X)})}
function dDetail(X){const L=X.levels[ds.level];if(!ds.sel||ds.sel.gi>=L.groups.length){ds.sel=null;$('dBoxTitle').textContent='Details';$('dBoxSub').textContent='Click a heatmap cell, a table row or a dot.';Plotly.purge($('dBox'));$('dBox').innerHTML='';$('dCo').innerHTML='';$('dCoSub').textContent='';$('dCoTitle').textContent='Within-disease co-expression';return}
 const {j,gi}=ds.sel,m=META.markers[j],g=L.groups[gi],C=L.conds,ri=C.indexOf('ref'),t=L.test[gi][j]||{};
 const cs=C.filter((c,ci)=>L.n[gi][ci]&&dStat(L,gi,j,ci)),lab=cs.map(c=>condLab(X,c)||c),el=$('dBox');
 $('dBoxTitle').textContent=`${m} in ${g}`;$('dBoxSub').textContent=`${X.meta.label} · ${LV[ds.level]}`+(t.kw!=null?` · Kruskal–Wallis across disease subtypes ${fq(t.kw)}`:'')+(t.spec&&t.spec[0]!=null?` · specificity vs other subtypes δ ${t.spec[0]} (${fq(t.spec[1])})`:'');
 const colr=c=>c==='ref'?css('--ref'):c==='dis'?css('--dis'):css('--accent');
 const traces=cs.map((c,i)=>{const ci=C.indexOf(c),b=dStat(L,gi,j,ci),k=colr(c);return{type:'box',x:[lab[i]],q1:[b[0]],median:[b[1]],q3:[b[2]],lowerfence:[b[3]],upperfence:[b[4]],marker:{color:k},line:{color:k,width:1.5},fillcolor:k+'33',showlegend:false,name:'',hoverinfo:'skip'}});
 traces.push({type:'scatter',mode:'markers',x:lab,y:cs.map(c=>dStat(L,gi,j,C.indexOf(c))[1]),marker:{size:22,opacity:0},showlegend:false,hovertemplate:'%{customdata}<extra></extra>',
  customdata:cs.map((c,i)=>{const ci=C.indexOf(c),b=dStat(L,gi,j,ci);return `<b>${lab[i]}</b><br>median ${b[1]} · IQR ${b[0]}–${b[2]}<br>${L.n[gi][ci]} samples · ${pc(dPct(L,gi,j,ci))} of cells`})});
 const tops=cs.map(c=>dStat(L,gi,j,C.indexOf(c))[4]),bots=cs.map(c=>dStat(L,gi,j,C.indexOf(c))[3]),top=Math.max(...tops),bot=Math.min(...bots),pad=(top-bot)*0.07||0.01;
 const shapes=[],ann=[];let lvl=0;
 if(ri>=0)cs.forEach((c,i)=>{if(c==='ref')return;const tt=c==='dis'?t.dis:(t.sub||{})[c];if(!tt||tt[0]==null)return;
  const det=Math.max(dPct(L,gi,j,C.indexOf(c))??-1,dPct(L,gi,j,ri)??-1)>=THR();if(!(tt[1]>=1.30103&&Math.abs(tt[0])>=EFF()&&det))return;
  const a=cs.indexOf('ref'),y=top+pad*(1.4+lvl*1.25);lvl++;
  shapes.push({type:'path',path:`M ${a} ${y-pad*0.35} L ${a} ${y} L ${i} ${y} L ${i} ${y-pad*0.35}`,xref:'x',yref:'y',line:{color:css('--ink2'),width:1}});
  ann.push({x:(a+i)/2,y,xref:'x',yref:'y',text:star(tt[1]),showarrow:false,yshift:7,font:{size:12,color:css('--ink')},hovertext:`${lab[i]} vs ${lab[a]}<br>${fq(tt[1])} · Cliff's δ ${tt[0]}`})});
 el.innerHTML='';Plotly.newPlot(el,traces,layout({height:420+lvl*14,shapes,annotations:ann,yaxis:{title:{text:'mean log-normalised expression'},range:[bot-pad,top+pad*(2.2+lvl*1.25)],gridcolor:css('--line'),zeroline:false,automargin:true},xaxis:{type:'category',categoryorder:'array',categoryarray:lab,tickangle:-30,automargin:true}}),cfg);
 const co=L.coexp[gi]&&L.coexp[gi][j];$('dCoTitle').textContent=`Co-expressed with ${m} in ${g} (disease samples)`;
 if(!co){$('dCoSub').textContent='Fewer than '+META.meta.min_cor+' disease samples in this subtype: no correlations.';$('dCo').innerHTML='';return}
 $('dCoSub').textContent=`Spearman r across ${co.n} disease samples. Top 10 genes, top 8 TFs (by |r|) and the PROGENy pathways.`;
 const tb=(rows,h)=>'<table><tr><th>'+h+'</th><th class="num">r</th><th class="num">FDR</th></tr>'+rows.map(x=>`<tr><td>${x[0]}</td><td class="num">${x[1]}</td><td class="num">${x[2]==null?'':fq(x[2]).replace('FDR ','')} ${star(x[2])}</td></tr>`).join('')+'</table>';
 $('dCo').innerHTML='<div class="row"><div style="flex:1 1 200px">'+tb(co.g,'Gene')+'</div><div style="flex:1 1 200px">'+tb(co.t,'TF')+'</div><div style="flex:1 1 200px">'+tb(co.p.map((x,i)=>[META.comps[X.meta.comp].pw_names[i],x[0],x[1]]).sort((a,b)=>Math.abs(b[1]||0)-Math.abs(a[1]||0)),'Pathway')+'</div></div>'}
let dbusy=0;
async function renderDis(){const my=++dbusy;
 try{$('err').classList.add('hide');dControls(null);const X=await getDis(ds.id);if(my!==dbusy)return;dControls(X);dSummary(X);dHeat(X);dRank(X);dDot(X);dDetail(X)}catch(e){showErr(e)}}
function setPage(p){if(p==='refs'){st.tab='refs';p='ex'}else if(p==='ex'&&st.tab==='refs'&&page==='ex'&&document.querySelector('#pages button.on')?.dataset.p==='refs')st.tab='cor';page=p;document.querySelectorAll('#pages button').forEach(b=>b.classList.toggle('on',b.dataset.p===(p==='ex'&&st.tab==='refs'?'refs':p)));
 $('exSel').classList.toggle('hide',p!=='ex');$('tabs').classList.toggle('hide',p!=='ex');$('pgEx').classList.toggle('hide',p!=='ex');
 $('disSel').classList.toggle('hide',p!=='dis');$('pgDis').classList.toggle('hide',p!=='dis');return p==='ex'?render():renderDis()}
let busy=0;
async function render(){const my=++busy;
 try{controls();$('err').classList.add('hide');
  document.querySelectorAll('section').forEach(s=>s.classList.toggle('hide',s.dataset.tab!==st.tab));
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===st.tab));
  const d=await getData(st.comp,st.marker);if(my!==busy)return;M=d;banner();
  ({cor:renderCor,expr:renderExpr,genes:renderGenes,tf:renderTF,methods:()=>{},refs:()=>{}})[st.tab]()}catch(e){showErr(e)}}
async function init(){
 await loadScript('data/meta.js');
 $('tabs').innerHTML=TABS.map(([t,l])=>`<button data-t="${t}">${l}</button>`).join('');
 $('tabs').onclick=e=>{const t=e.target.closest('button');if(!t)return;if(t.dataset.t==='refs')setPage('refs');else{st.tab=t.dataset.t;setPage('ex')}};
 ['marker','comp','level','split','grp'].forEach(k=>$(k).addEventListener('change',()=>{st[k]=$(k).value;if(k==='marker'||k==='comp'||k==='level'){st.gene=null;st.tf=null}render()}));
 ['thr','eff'].forEach(k=>$(k).addEventListener('change',()=>page==='ex'?render():renderDis()));
 await loadScript('data/dis_index.js');
 $('pages').onclick=e=>{const b=e.target.closest('button');if(b)setPage(b.dataset.p)};
 $('dDis').addEventListener('change',()=>{ds.id=$('dDis').value;ds.sel=null;renderDis()});
 $('dLevel').addEventListener('change',()=>{ds.level=$('dLevel').value;ds.sel=null;renderDis()});
 $('dCmp').addEventListener('change',()=>{ds.cmp=$('dCmp').value;renderDis()});
 $('dOnlyPass').addEventListener('change',()=>renderDis());$('metric').addEventListener('change',()=>{try{renderExpr()}catch(e){showErr(e)}});
 $('loading').classList.add('hide');$('main').classList.remove('hide');await render()}
init().catch(e=>{$('loading').innerHTML='<b>Could not load the data.</b> '+(e&&e.message||e)});
</script></body></html>"""
html = (HTML.replace("__NCELLS__", f"{meta['n_cells']:,}").replace("__MINC__", str(meta["min_cells"]))
        .replace("__MINB__", str(meta["min_box"])).replace("__MINR__", str(meta["min_cor"]))
        .replace("__NTF__", str(meta["n_tfs"])).replace("__DATE__", meta["date"]))
open(f"{OUT}/index.html", "w").write(html)
z = f"{B}/Breg_marker_explorer.zip"
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for root, _, files in os.walk(OUT):
        for f in files:
            p = os.path.join(root, f); zf.write(p, os.path.relpath(p, B))
tot = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
print(f"folder {tot / 1e6:.1f} MB, {len(os.listdir(f'{OUT}/data'))} data files, zip {os.path.getsize(z) / 1e6:.1f} MB")
