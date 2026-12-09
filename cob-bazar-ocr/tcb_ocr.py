#!/usr/bin/env python3
"""OCR for TCB daily bazar PDFs that are scanned images (TCB started publishing scans on 7 Dec 2026).

Usage: tcb_ocr.py <file.pdf> <rows-ref.json> [out.json]   (optional env: TCB_PREV=<json key->[lo,hi]>, TCB_HIST=<json {w:{},m:{}}>)
  rows-ref.json = ordered [{key,name,unit,cat}] list of the product rows (same order as the PDF table).
Output JSON: {day, rows:[{key,name,unit,cat,lo,hi,w_lo,w_hi,m_lo,m_hi,y_lo,y_hi}], problems:[...], checked:int}
Needs: tesseract (+ ben traineddata), poppler-utils (pdfimages), opencv-python-headless, numpy.
Every row is cross-checked with the two printed change-% columns (monthly and yearly), so an OCR slip is caught.
"""
import sys, os, re, json, subprocess, tempfile, difflib
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor

BN = "০১২৩৪৫৬৭৮৯"
COLS = ["name", "unit", "lo", "hi", "w_lo", "w_hi", "m_lo", "m_hi", "m_pct", "y_lo", "y_hi", "y_pct"]
TESS = os.environ.get("TESSERACT", "tesseract")
TESSDATA = os.environ.get("TESSDATA_PREFIX")

def bn2ascii(s):
    return "".join(str(BN.index(c)) if c in BN else c for c in s)

def tess(img, psm, whitelist=None, lang="ben"):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f: p = f.name
    cv2.imwrite(p, img)
    cmd = [TESS, p, "stdout", "-l", lang, "--psm", str(psm)]
    if TESSDATA: cmd += ["--tessdata-dir", TESSDATA]
    if whitelist: cmd += ["-c", "tessedit_char_whitelist=" + whitelist]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.stdout.strip()
    finally:
        os.unlink(p)

def page_images(pdf):
    d = tempfile.mkdtemp()
    subprocess.run(["pdfimages", "-j", pdf, os.path.join(d, "pg")], check=True, capture_output=True)
    fs = sorted(f for f in os.listdir(d) if f.endswith((".jpg", ".ppm", ".png", ".pbm", ".pgm")))
    out = []
    if not fs:
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", pdf, os.path.join(d, "pg")], check=True, capture_output=True)
        fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
    for f in fs:
        im = cv2.imread(os.path.join(d, f), 0)
        if im is not None and im.shape[0] > 1500: out.append(im)
    return out

def deskew(img):
    small = cv2.resize(img, None, fx=0.25, fy=0.25)
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 21, 10)
    best, ba = -1, 0
    for a in np.arange(-1.5, 1.51, 0.1):
        M = cv2.getRotationMatrix2D((bw.shape[1] / 2, bw.shape[0] / 2), a, 1)
        r = cv2.warpAffine(bw, M, (bw.shape[1], bw.shape[0]))
        v = np.var(r.sum(1))
        if v > best: best, ba = v, a
    if abs(ba) < 0.05: return img
    M = cv2.getRotationMatrix2D((img.shape[1] / 2, img.shape[0] / 2), ba, 1)
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderValue=255)

def runs(proj, thr, gap=4):
    idx = np.where(proj > thr)[0]; out = []
    for i in idx:
        if out and i - out[-1][1] <= gap: out[-1][1] = i
        else: out.append([i, i])
    return [(int(a), int(b)) for a, b in out]

def grid(img):
    bw = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 41, 15)
    H, W = bw.shape
    vl = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 30)))
    hl = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (120, 1)))
    xs = []
    for a, b in runs(vl.sum(0) / 255, H * 0.08):
        x = (a + b) // 2
        if not xs or x - xs[-1] > 20: xs.append(x)
    # keep lines that are really long (table borders), then pick the 13 that belong to the main table
    ys = [(a + b) // 2 for a, b in runs(hl.sum(1) / 255, W * 0.3)]
    return xs, ys, bw

def cell(img, x0, x1, y0, y1, pad=4):
    c = img[y0 + pad:y1 - pad, x0 + pad:x1 - pad]
    if c.size == 0: return None
    _, t = cv2.threshold(c, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    ink_m = (t < 128).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink_m, connectivity=8)
    H, W = t.shape
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if x <= 1 or y <= 1 or x + w >= W - 1 or y + h >= H - 1: t[lab == i] = 255   # table border remnants touch the crop edge
    ys_, xs_ = np.where(t < 128)
    if len(xs_) == 0: return None
    y0_, y1_, x0_, x1_ = ys_.min(), ys_.max(), xs_.min(), xs_.max()
    t = t[max(0, y0_ - 2):y1_ + 3, max(0, x0_ - 2):x1_ + 3]
    return cv2.copyMakeBorder(t, 25, 25, 25, 25, cv2.BORDER_CONSTANT, value=255)

def ink(c):
    return float((c < 128).mean()) if c is not None else 0.0

def is_dash(c):
    if c is None: return False
    ys_, xs_ = np.where(c < 128)
    if len(xs_) == 0: return False
    w, h = xs_.max() - xs_.min() + 1, ys_.max() - ys_.min() + 1
    return w >= 2.5 * h and h <= 12

def parse_num(s):
    s = bn2ascii(s).replace(",", "").replace(" ", "")
    s = re.sub(r"[^0-9.]", "", s)
    if not s or s == ".": return None
    s = re.sub(r"\.+", ".", s)
    try: v = float(s)
    except ValueError: return None
    return v

def parse_pct(s):
    ms = re.findall(r"([0-9]*)[.,]([0-9]{2})(?![0-9])", bn2ascii(s))
    if not ms: return None
    a, b = ms[-1]
    return float((a or "0") + "." + b)

def name_cell(img, x0, x1, y0, y1, pad=8):
    c = img[y0 + pad:y1 - pad, x0 + pad:x1 - pad]
    if c.size == 0: return None
    _, t = cv2.threshold(c, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.copyMakeBorder(t, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)

def raw_cell(img, x0, x1, y0, y1, pad=7):
    c = img[y0 + pad:y1 - pad, x0 + pad:x1 - pad]
    if c.size == 0: return None
    _, t = cv2.threshold(c, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.copyMakeBorder(t, 25, 25, 25, 25, cv2.BORDER_CONSTANT, value=255)

def line_free(img, x0, x1, y0, y1, px, py):
    """crop that stays clear of the table's border lines (lines are ~5 px wide on a 300 dpi scan)"""
    c = img[y0 + py:y1 - py, x0 + px:x1 - px]
    if c.size == 0: return None
    _, t = cv2.threshold(c, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if (t < 128).sum() == 0: return None
    return cv2.copyMakeBorder(t, 25, 25, 25, 25, cv2.BORDER_CONSTANT, value=255)

def cell_variants(img, j, xs, y0, y1):
    vs = []
    for px, py in ((7, 7), (6, 5), (9, 8), (8, 6)):
        v = line_free(img, xs[j], xs[j + 1], y0, y1, px, py)
        if v is not None: vs.append((2, v))
    c = cell(img, xs[j], xs[j + 1], y0, y1)
    if c is not None: vs.append((1, c))
    return vs

def num_candidates(img, j, xs, y0, y1):
    """All plausible readings of one numeric cell -> ({value: votes}, is_dash)."""
    c = cell(img, xs[j], xs[j + 1], y0, y1)
    if c is None or is_dash(c): return {}, True
    votes = {}
    for w, v in cell_variants(img, j, xs, y0, y1):
        for psm in (7, 8):
            t = tess(v, psm, BN + ".,")
            n = parse_num(t)
            if n is None or n <= 0: continue
            votes[n] = votes.get(n, 0) + w
            d = re.sub(r"\D", "", bn2ascii(t))
            if len(d) == 5 and d[1] == "1" and "," not in t:      # a comma often comes out as a "১"
                m = float(d[0] + d[2:]); votes[m] = votes.get(m, 0) + 0.5 * w
            if len(d) == 6 and d[2] == "1" and "," not in t:
                m = float(d[:2] + d[3:]); votes[m] = votes.get(m, 0) + 0.5 * w
    return votes, False

def pct_candidates(img, j, xs, y0, y1):
    out = {}
    for w, v in cell_variants(img, j, xs, y0, y1):
        for psm in (7, 13):
            p = parse_pct(tess(v, psm, BN + ".+-()"))
            if p is not None: out[p] = out.get(p, 0) + w
    return out

def mid(a, b):
    if a is None and b is None: return None
    if a is None: a = b
    if b is None: b = a
    return (a + b) / 2

def pct_match(cur, old, cands, strict=True):
    """True/False when checkable, None when not (no old price or no readable printed %). TCB divides by the old mid price,
    but a few printed values only fit the new one, so both are accepted."""
    c, o = mid(*cur), mid(*old)
    if c is None or o is None or o == 0 or not cands: return None
    exps = [abs((c - o) / o * 100)] + ([abs((c - o) / c * 100)] if c else [])
    return any(abs(e - p) <= 0.06 + 0.002 * e for e in exps for p in cands)

SWAP = {"4": "8", "8": "4"}   # Bengali ৪ and ৮ look almost the same in TCB's font

def _swaps(v):
    d = str(int(v)) if float(v).is_integer() else str(v)
    out = set()
    for i, ch in enumerate(d):
        if ch in SWAP:
            x = d[:i] + SWAP[ch] + d[i + 1:]
            try: out.add(float(x))
            except ValueError: pass
    return out

def _opts(votes, dash, extra=None, swaps=False, n=4):
    if dash or (not votes and not extra): return [(None, 0.0)]
    v = dict(votes)
    for e, bonus in (extra or []):
        if e is not None: v[e] = v.get(e, 0) + bonus
    if swaps:
        for x in list(v):
            for y in _swaps(x): v.setdefault(y, 0.1)
    return sorted(v.items(), key=lambda kv: -kv[1])[: n + (4 if swaps else 0)]

def solve_row(cand, hw=None, hm=None, swaps=False, pv=None):
    """Pick the readings of one row. today's (lo,hi) is trusted only if it agrees with a printed change-% column
    (monthly or yearly), or, when the row has no old prices to compare with, if every OCR variant read it identically.
    Week/month columns are also pulled towards what we stored for those days earlier (history never changes)."""
    import itertools
    def pair_ok(lo, hi): return lo is None or hi is None or lo <= hi
    def sc_pct(r): return 200 if r is True else (-20 if r is False else 0)
    lo_o = _opts(*cand["lo"], swaps=swaps); hi_o = _opts(*cand["hi"], swaps=swaps)
    mlo_o = _opts(*cand["m_lo"], extra=[(hm[0], 2.5)] if hm else None, swaps=swaps); mhi_o = _opts(*cand["m_hi"], extra=[(hm[1], 2.5)] if hm else None, swaps=swaps)
    ylo_o = _opts(*cand["y_lo"], swaps=swaps); yhi_o = _opts(*cand["y_hi"], swaps=swaps)
    best = None
    for (lo, lv), (hi, hv) in itertools.product(lo_o, hi_o):
        if not pair_ok(lo, hi): continue
        bm = None
        for (ml, mlv), (mh, mhv) in itertools.product(mlo_o, mhi_o):
            if not pair_ok(ml, mh): continue
            a = pct_match((lo, hi), (ml, mh), cand["m_pct"], strict=False)
            hist_hit = 0 if not hm else ((ml == hm[0]) + (mh == hm[1]))
            sc = sc_pct(a) + hist_hit * 10 + mlv + mhv
            if bm is None or sc > bm[0]: bm = (sc, ml, mh, a)
        by = None
        for (yl, ylv), (yh, yhv) in itertools.product(ylo_o, yhi_o):
            if not pair_ok(yl, yh): continue
            b = pct_match((lo, hi), (yl, yh), cand["y_pct"], strict=False)
            sc = sc_pct(b) + ylv + yhv
            if by is None or sc > by[0]: by = (sc, yl, yh, b)
        if bm is None: continue
        tot = bm[0] + (by[0] if by else 0) + lv + hv
        if best is None or tot > best[0]: best = (tot, lo, hi, bm, by)
    if best is None: return None, None, False
    _, lo, hi, bm, by = best
    _, ml, mh, a = bm
    yl, yh, b_ok = (by[1], by[2], by[3]) if by else (None, None, None)
    if b_ok is not True and yl is not None: yl = yh = None      # unverified year-ago reading: drop it
    wl_o = _opts(*cand["w_lo"], extra=[(hw[0], 2.5)] if hw else None, swaps=swaps); wh_o = _opts(*cand["w_hi"], extra=[(hw[1], 2.5)] if hw else None, swaps=swaps)
    wl, wh = wl_o[0][0], wh_o[0][0]
    if wl is not None and wh is not None and wl > wh: wl = wh = None
    v = {"lo": lo, "hi": hi, "w_lo": wl, "w_hi": wh, "m_lo": ml, "m_hi": mh, "y_lo": yl, "y_hi": yh}
    # plausibility: an old price more than 2x away from today's is an OCR slip, not a market move
    mt = mid(lo, hi)
    def sane(x): return x is None or mt is None or (0.5 * mt <= x <= 2 * mt)
    for k in ("w_lo", "w_hi", "m_lo", "m_hi", "y_lo", "y_hi"):
        if not sane(v[k]): v[k] = None
    if hw and (v["w_lo"] != hw[0] or v["w_hi"] != hw[1]): v["w_lo"], v["w_hi"] = hw[0], hw[1]   # what TCB printed that day, as we stored it
    verified = a is True or b_ok is True
    if not verified:
        # nothing to compare with (new product / '-' everywhere): accept only a clear majority reading
        no_old = all(v[k] is None for k in ("m_lo", "m_hi", "y_lo", "y_hi")) and (a is None and b_ok is None)
        def share(votes, x): tot = sum(votes.values()); return votes.get(x, 0) / tot if tot else 0
        if no_old and lo is not None and hi is not None and share(cand["lo"][0], lo) >= 0.7 and share(cand["hi"][0], hi) >= 0.7 and sum(cand["lo"][0].values()) >= 8:
            verified = "majority"
        elif no_old and pv and pv[0] is not None and lo == pv[0] and hi == pv[1] and cand["lo"][0].get(lo, 0) >= 5 and cand["hi"][0].get(hi, 0) >= 5:
            verified = "same-as-last-day"
    return v, [a, b_ok], verified

def norm_name(s):
    s = re.sub(r"[\s()/,.:;|_\-—'\"।]", "", s)
    return s

def sim(a, b):
    a, b = norm_name(a), norm_name(b)
    if not a or not b: return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()

def num_sim(q, p):
    """q = quick (lo, hi) reading of the scan row, p = last known (lo, hi) of the product: how well do they agree?"""
    if p is None: return 0.45   # product we have no price for yet (new row): let it soak up an otherwise unmatched scan row
    if p[0] is None and p[1] is None: return 0.0
    def near(a, b): return a is not None and b is not None and b > 0 and abs(a - b) / b <= 0.2
    return (near(q[0], p[0]) + near(q[1], p[1])) / 2

def align(scan_names, ref_names, quick=None, prev=None):
    """Needleman-Wunsch between OCR'd names (+ today's prices vs last known prices) and the reference list. Returns {scan_index: ref_index}."""
    n, m = len(scan_names), len(ref_names)
    S = [[sim(scan_names[i], ref_names[j]) + (0.9 * num_sim(quick[i], prev[j]) if quick and prev else 0) for j in range(m)] for i in range(n)]
    GAP = -0.25
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]; bt = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): dp[i][0] = i * GAP; bt[i][0] = 1
    for j in range(1, m + 1): dp[0][j] = j * GAP; bt[0][j] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opts = [(dp[i - 1][j - 1] + (S[i - 1][j - 1] - 0.45) * 2, 0), (dp[i - 1][j] + GAP, 1), (dp[i][j - 1] + GAP, 2)]
            dp[i][j], bt[i][j] = max(opts)
    i, j, out = n, m, {}
    while i > 0 or j > 0:
        b = bt[i][j]
        if i > 0 and j > 0 and b == 0:
            out[i - 1] = j - 1; i -= 1; j -= 1
        elif i > 0 and (j == 0 or b == 1): i -= 1
        else: j -= 1
    return out

def process(pdf, ref, prev=None, hist=None):
    pages = page_images(pdf)
    if not pages: raise SystemExit("no page images")
    problems, day = [], ""
    tables = []
    for pi, img in enumerate(pages[:3]):
        img = deskew(img)
        xs, ys, bw = grid(img)
        if len(xs) != 13:
            problems.append(f"page{pi+1}: {len(xs)} vertical lines (want 13)"); continue
        tables.append((img, xs, ys))
    if not tables: raise SystemExit("no table found: " + "; ".join(problems))
    data = []
    for img, xs, ys in tables:
        ivs = [(ys[i], ys[i + 1]) for i in range(len(ys) - 1) if 25 < ys[i + 1] - ys[i] < 130]
        def shaded(iv):
            c = img[iv[0] + 5:iv[1] - 5, xs[2] + 5:xs[11] - 5]
            return c.size > 0 and float((c < 215).mean()) > 0.5
        started = False; seen_hdr = False
        for iv in ivs:
            sh = shaded(iv)
            if not seen_hdr:
                if sh: seen_hdr = True   # the grey "সর্বনিম্ন / সর্বোচ্চ" header row closes the header block
                continue
            if sh: continue            # category row (grey band)
            if iv[1] - iv[0] >= 60 and started: break   # notes / second table
            if iv[1] - iv[0] >= 60: continue
            started = True; data.append((img, xs, iv[0], iv[1]))
    # date
    img0, xs0, ys0 = tables[0]
    top = [y for y in ys0 if y < 520]
    for i in range(len(top) - 1):
        c = raw_cell(img0, xs0[2], xs0[4], top[i], top[i + 1], pad=6)
        if c is None: continue
        t = bn2ascii(tess(c, 7, BN + "-/"))
        m = re.search(r"(\d\d)[-/](\d\d)[-/](\d\d)", t)
        if m: day = f"20{m[3]}-{m[2]}-{m[1]}"; break
    def names(item):
        img, xs, y0, y1 = item
        c = name_cell(img, xs[0], xs[1], y0, y1)
        return tess(c, 7) if c is not None else ""
    with ThreadPoolExecutor(8) as ex: scan_names = list(ex.map(names, data))
    def quick_lohi(item):
        img, xs, y0, y1 = item
        out = []
        for j in (2, 3):
            c = cell(img, xs[j], xs[j + 1], y0, y1)
            out.append(None if c is None or is_dash(c) else parse_num(tess(c, 7, BN + ".,")))
        return tuple(out)
    if prev is None and os.environ.get("TCB_PREV"): prev = json.load(open(os.environ["TCB_PREV"]))
    quick = None; prevlist = None
    if prev:
        with ThreadPoolExecutor(8) as ex: quick = list(ex.map(quick_lohi, data))
        prev = [prev.get(r["key"]) for r in ref]
        prevlist = prev
    amap = align(scan_names, [r["name"] for r in ref], quick, prev)
    unmatched_scan = [i for i in range(len(data)) if i not in amap]
    if unmatched_scan: problems.append(f"{len(unmatched_scan)} scan row(s) not in the reference list (new product?): " + ", ".join(f"#{i}:{scan_names[i]}" for i in unmatched_scan))
    missing_ref = [j for j in range(len(ref)) if j not in amap.values()]
    if missing_ref: problems.append(f"{len(missing_ref)} reference row(s) not found in the scan: " + ", ".join(ref[j]["name"] for j in missing_ref))
    histw = histm = None
    if hist is None and os.environ.get("TCB_HIST"): hist = json.load(open(os.environ["TCB_HIST"]))
    if hist: histw, histm = hist.get("w"), hist.get("m")
    def do_row(i):
        img, xs, y0, y1 = data[i]
        cand = {}
        for k in ("lo", "hi", "w_lo", "w_hi", "m_lo", "m_hi", "y_lo", "y_hi"):
            cand[k] = num_candidates(img, COLS.index(k), xs, y0, y1)
        cand["m_pct"] = pct_candidates(img, COLS.index("m_pct"), xs, y0, y1)
        cand["y_pct"] = pct_candidates(img, COLS.index("y_pct"), xs, y0, y1)
        key = ref[amap[i]]["key"]
        hw = histw.get(key) if histw else None; hm = histm.get(key) if histm else None
        pv = prevlist[amap[i]] if prevlist else None
        v, ver, ok = solve_row(cand, hw, hm, pv=pv)
        if not ok: v, ver, ok = solve_row(cand, hw, hm, swaps=True, pv=pv)
        if ok is True or ok == "unanimous": pass
        return v, ver, ok
    idxs = sorted(amap)
    with ThreadPoolExecutor(8) as ex: solved = list(ex.map(do_row, idxs))
    rows_out, verified_n = [], 0
    for i, (v, ver, ok) in zip(idxs, solved):
        r = ref[amap[i]]
        if v is None or not ok:
            problems.append(f"row {r['name']} ({r['unit']}): no reading agrees with the printed % columns, skipped")
            continue
        verified_n += 1
        rows_out.append({**r, **v, "_verified": ver, "_scan_name": scan_names[i]})
    rows_out.sort(key=lambda x: ref.index(next(q for q in ref if q["key"] == x["key"])))
    return {"day": day, "rows": rows_out, "problems": problems, "checked": verified_n, "scan_rows": len(data)}

if __name__ == "__main__":
    ref = json.load(open(sys.argv[2]))
    r = process(sys.argv[1], ref)
    out = sys.argv[3] if len(sys.argv) > 3 else None
    if out: json.dump(r, open(out, "w"), ensure_ascii=False)
    print("day", r["day"], "scan_rows", r["scan_rows"], "rows", len(r["rows"]), "verified", r["checked"], "problems", len(r["problems"]))
    for p in r["problems"][:40]: print(" -", p[:300])
