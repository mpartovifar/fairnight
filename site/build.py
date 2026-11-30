"""Build the one-page site: template.html + i18n/<lang>.json -> index.html (English), es/index.html, de/index.html.

Run from anywhere:  python site/build.py
It also copies the files listed under "downloads" from the repository into site/downloads/.
No dependencies beyond the Python standard library.
"""
import html
import json
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
LANGS = ["en", "es", "de"]  # first one is served at the site root
REPO_URL = "https://github.com/mpartovifar/fairnight"
DEMO_URL = "https://fairnight-mmom3wkdvxddsuf2wmmb5h.streamlit.app/"

# numbers shown on the page (same source as the models/ result files and the notebook)
MODELS = [  # name, test MAE (EUR per night), style
    ("XGBoost", 32.673, ""), ("Random Forest", 33.045, ""), ("Gradient Boosting", 33.153, ""),
    ("LightGBM", 33.196, "red"), ("Ridge", 33.953, ""), ("KNN", 35.586, ""), ("__baseline__", 36.223, "ink"),
]
DRIVERS = [  # i18n key, permutation importance (EUR of MAE)
    ("feat_dishwasher", 2.75, "red"), ("feat_elevator", 1.97, "red"), ("feat_min_nights", 1.16, ""),
    ("feat_area_rating", 1.03, ""), ("feat_bedrooms", 0.69, ""),
]
DEMO = [(148, 95, 213), (192, 140, 257)]
AXIS = (80, 270)  # EUR range drawn in the demo plots

DOWNLOADS = [  # i18n key, (source path in the repo, per-language?) -> list of (label, file)
    ("dl_presentation", "dl_presentation_d",
     [("EN", "docs/presentation-en.pptx"), ("ES", "docs/presentation-es.pptx"), ("DE", "docs/presentation-de.pptx")]),
    ("dl_report", "dl_report_d",
     [("EN", "docs/report-en.md"), ("ES", "docs/report-es.md"), ("DE", "docs/report-de.md")]),
    ("dl_qa", "dl_qa_d", [("EN", "docs/qa-en.md"), ("ES", "docs/qa-es.md"), ("DE", "docs/qa-de.md")]),
    ("dl_card", "dl_card_d", [("EN", "MODEL_CARD.md")]),
    ("dl_readme", "dl_readme_d", [("EN", "README.md"), ("ES", "README-es.md"), ("DE", "README-de.md")]),
]


def num(v: float, lang: str, digits: int = 1) -> str:
    s = f"{v:.{digits}f}"
    return s.replace(".", ",") if lang in ("es", "de") else s


def thousands(n: int, lang: str) -> str:
    return f"{n:,}" if lang == "en" else f"{n:,}".replace(",", ".")


def bars(items, lang, t, vmax, digits=1):
    rows = []
    for label, value, style in items:
        label = t["baseline"] if label == "__baseline__" else t.get(label, label)
        rows.append(
            f'        <div class="bar {style}"><span class="bar-label">{label}</span>'
            f'<span class="bar-track"><span class="bar-fill" style="width:{value / vmax * 62:.1f}%"></span>'
            f'<span class="bar-val">{num(value, lang, digits)}</span></span></div>'
        )
    return "\n".join(rows)


def ranges(lang, t):
    lo, hi = AXIS

    def pct(v):
        return (v - lo) / (hi - lo) * 100

    out = []
    for i, (price, a, b) in enumerate(DEMO, start=1):
        cap = t["demo_range"].format(a=a, b=b)
        out.append(
            f'        <div class="range"><span class="range-label">{t[f"demo_row{i}"]}</span>'
            f'<span class="range-plot"><span class="range-line"></span>'
            f'<span class="range-bar" style="left:{pct(a):.1f}%;width:{pct(b) - pct(a):.1f}%"></span>'
            f'<span class="range-dot" style="left:{pct(price):.1f}%"></span>'
            f'<span class="range-price" style="left:{pct(price):.1f}%">{price} EUR</span>'
            f'<span class="range-cap" style="left:{(pct(a) + pct(b)) / 2:.1f}%">{cap}</span></span></div>'
        )
    out.append(
        f'        <div class="range"><span class="range-label">{t["demo_row3"]}</span>'
        f'<span class="range-none">{t["demo_none"]}</span></div>'
    )
    return "\n".join(out)


def downloads(lang, t, prefix):
    items = []
    for title, desc, files in DOWNLOADS:
        links = []
        for lab, path in files:
            if (SITE / "downloads" / Path(path).name).exists():
                links.append(f'<a href="{prefix}downloads/{Path(path).name}">{lab}</a>')
        if not links:
            continue
        items.append(
            f'        <li class="dl"><div><h4>{t[title]}</h4><p>{t[desc]}</p></div>'
            f'<div class="dl-links">{"".join(links)}</div></li>'
        )
    items.append(
        f'        <li class="dl"><div><h4>{t["dl_code"]}</h4><p>{t["dl_code_d"]}</p></div>'
        f'<div class="dl-links"><a href="{REPO_URL}" rel="noopener" target="_blank">GitHub</a></div></li>'
    )
    return "\n".join(items)


def inline(text):
    """Escape HTML, then turn **bold** and `code` into tags."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)


def qa_html(lang):
    """Render docs/qa-<lang>.md as grouped <details> items (only the numbered questions)."""
    lines = (ROOT / "docs" / f"qa-{lang}.md").read_text(encoding="utf-8").splitlines()
    groups, current, question = [], None, None
    for line in lines:
        if line.startswith("## "):
            current = {"title": line[3:].strip(), "items": []}
            groups.append(current)
            question = None
        elif current is not None and (m := re.match(r"^\*\*\d+\.\s+(.+?)\*\*\s*$", line)):
            question = {"q": m.group(1), "a": []}
            current["items"].append(question)
        elif question is not None and line.strip():
            question["a"].append(line.strip())
    out = []
    for g in groups:
        if not g["items"]:
            continue  # e.g. the "numbers to know" table: study aid, not shown on the site
        out.append(f'      <h3 class="group">{inline(g["title"])}</h3>')
        for it in g["items"]:
            out.append(
                f'      <details class="qa"><summary>{inline(it["q"])}</summary>'
                f'<p>{inline(" ".join(it["a"]))}</p></details>'
            )
    return "\n".join(out)


def copy_downloads():
    dest = SITE / "downloads"
    dest.mkdir(exist_ok=True)
    for _, _, files in DOWNLOADS:
        for _, path in files:
            src = ROOT / path
            if not src.exists():
                print("missing:", path)
                continue
            try:
                shutil.copyfile(src, dest / src.name)
            except PermissionError:
                print("locked, kept the previous copy:", path)


def page_path(lang):  # where a language's page is written, relative to site/
    return Path("index.html") if lang == LANGS[0] else Path(lang) / "index.html"


def href(from_lang, to_lang):  # relative link between pages, works from file:// too
    depth = "" if from_lang == LANGS[0] else "../"
    return depth + page_path(to_lang).as_posix()


def fill(template, values):
    """Replace every {{name}} in the template with values[name]."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), template)


def build():
    copy_downloads()
    texts = {code: json.loads((SITE / "i18n" / f"{code}.json").read_text(encoding="utf-8")) for code in LANGS}
    template = (SITE / "template.html").read_text(encoding="utf-8")
    for lang in LANGS:
        t = dict(texts[lang])
        base = "" if lang == LANGS[0] else "../"
        ctx = dict(t)
        ctx.update(
            lang=lang, lang_upper=lang.upper(), base=base, demo_url=DEMO_URL,
            alternates="\n  ".join(
                f'<link rel="alternate" hreflang="{code}" href="{href(lang, code)}">' for code in LANGS
            ),
            lang_menu="\n".join(
                f'      <li><a href="{href(lang, code)}" hreflang="{code}" lang="{code}"'
                f'{" aria-current=\"page\"" if code == lang else ""}>{texts[code]["lang_name"]}</a></li>'
                for code in LANGS
            ),
            n_raw=thousands(23109, lang), n_used=thousands(1209, lang), n_features="19",
            big_lgbm=num(33.2, lang), big_base=num(36.2, lang),
            results_bars=bars(MODELS, lang, t, vmax=40), drivers_bars=bars(DRIVERS, lang, t, vmax=3.4),
            demo_ranges=ranges(lang, t), downloads=downloads(lang, t, base), qa_html=qa_html(lang),
        )
        html = fill(template, ctx)
        out = SITE / page_path(lang)
        out.parent.mkdir(exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    build()
