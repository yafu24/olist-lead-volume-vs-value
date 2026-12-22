"""Check that every number in the write-ups comes from results/metrics.json.

Scans the rendered Markdown deliverables for "headline-style" numbers —
percentages (13.0%), money (R$67.71), multiples (4.5×) and thousands (5,998) —
and fails if one is neither a metrics.json display value nor a documented
parameter (thresholds/assumptions listed in ALLOWED).
"""
import json
import re
import sys

from config import RESULTS, ROOT

FILES = ["README.md", "EXECUTIVE_SUMMARY.md", "docs/methodology_and_limitations.md", "powerbi/BUILD_GUIDE.md"]
# personal notes rendered from private/templates/ (not in the public repo); checked when present
FILES += [str(p.relative_to(ROOT)).replace("\\", "/") for p in sorted((ROOT / "private").rglob("*.md"))
          if "templates" not in p.parts and (ROOT / "private" / "templates" / p.relative_to(ROOT / "private")).exists()]
TOKEN = re.compile(r"-?R\$\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d{1,3}(?:,\d{3})*(?:\.\d+)?\s?%|\d+(?:\.\d+)?×|\b\d{1,3}(?:,\d{3})+\b")

# Parameters and fixed design choices (not results) that may appear in text.
ALLOWED = {
    "10%", "20%", "30%", "50%", "±50%", "100%", "95%", "99%", "0%", "5%", "15%", "25%",   # take-rate range, CPL ±50%, CI level, P99, shift shares
    "2,000", "5,000", "1,000", "1,000,000", "8,000", "100,000", "1.0×", "0.5×", "1.5×", "2×",
    "R$1", "R$1,000", "R$1,000,000", "R$0", "R$15", "R$35", "R$40", "R$45", "R$60", "R$80", "R$100",               # assumed CPLs from assumptions.csv
}


def normalise(t: str) -> str:
    return t.replace(" ", "")


def main() -> int:
    display = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))["display"]
    known = {normalise(str(v)) for v in display.values()}
    # also accept values reported at lower precision, e.g. 51% for 51.4%
    for v in list(known):
        m = re.fullmatch(r"(\d+)\.\d%", v)
        if m:
            known.add(f"{round(float(v[:-1]))}%")
    bad = []
    for f in FILES:
        p = ROOT / f
        if not p.exists():
            bad.append((f, "<missing file>", ""))
            continue
        text = p.read_text(encoding="utf-8")
        text = re.sub(r"```.*?```", "", text, flags=re.S)          # skip code blocks (DAX/SQL)
        for m in TOKEN.finditer(text):
            tok = normalise(m.group(0))
            if tok in known or tok in ALLOWED:
                continue
            ctx = text[max(0, m.start() - 50): m.end() + 30].replace("\n", " ")
            bad.append((f, tok, ctx))
    if bad:
        print(f"{len(bad)} number(s) not traceable to metrics.json:")
        for f, tok, ctx in bad:
            print(f"  {f}: {tok}   …{ctx}…")
        return 1
    print(f"OK - every headline number in {len(FILES)} files is in metrics.json or a documented parameter")
    return 0


if __name__ == "__main__":
    sys.exit(main())
