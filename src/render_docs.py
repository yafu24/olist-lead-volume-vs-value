"""Fill the write-ups with numbers from results/metrics.json.

Every file in templates/ is a Markdown file with {{placeholders}} (keys of
metrics.json -> "display"). It is rendered to the same relative path in the
repo root (templates/README.md -> README.md). An unknown key stops the build,
so a write-up can never contain a number that is not in metrics.json.

private/templates/ (personal notes, not in the public repo) is rendered the
same way into private/ when it exists.
"""
import json
import re

from config import RESULTS, ROOT

TEMPLATE_ROOTS = [(ROOT / "templates", ROOT), (ROOT / "private" / "templates", ROOT / "private")]
PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def main() -> None:
    display = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))["display"]
    for templates, target in TEMPLATE_ROOTS:
        for tmpl in sorted(templates.rglob("*.md")):
            text = tmpl.read_text(encoding="utf-8")
            missing = sorted({k for k in PATTERN.findall(text) if k not in display})
            if missing:
                raise KeyError(f"{tmpl.name}: unknown metric keys {missing}")
            out = target / tmpl.relative_to(templates)
            out.parent.mkdir(parents=True, exist_ok=True)
            rendered = PATTERN.sub(lambda m: display[m.group(1)], text)
            header = "<!-- Generated from templates/ by src/render_docs.py. Edit the template, not this file. -->\n"
            out.write_text(header + rendered, encoding="utf-8")
            print(f"  rendered {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
