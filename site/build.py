"""Build the one-page site: template.html + i18n/<lang>.json -> index.html (English), es/index.html, de/index.html.

Run from anywhere:  python site/build.py
It also copies the files listed under "downloads" from the repository into site/downloads/.
No dependencies beyond the Python standard library.
"""
import base64
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
LANGS = ["en", "es", "de"]  # first one is served at the site root
REPO_URL = "https://github.com/mpartovifar/fairnight"
DEMO_URL = "https://fairnight-6v5dm3nmbp2qjruylb5xrb.streamlit.app/"
DATA_BASE = "https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17"
DATA_BASE_EARLIER = "https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-06-20"
POLICY_URL = "https://insideairbnb.com/data-policies/"
OSM_URL = "https://www.openstreetmap.org/copyright"
# Source files: (name shown, link, i18n key of the description)
DATA_FILES = [
    ("listings.csv.gz", f"{DATA_BASE}/data/listings.csv.gz", "data_file1"),
    ("reviews.csv.gz", f"{DATA_BASE}/data/reviews.csv.gz", "data_file2"),
    ("neighbourhoods.geojson", f"{DATA_BASE}/visualisations/neighbourhoods.geojson", "data_file3"),
    ("calendar.csv.gz", f"{DATA_BASE}/data/calendar.csv.gz", "data_file4"),
    ("listings.csv.gz (2026-06-20)", f"{DATA_BASE_EARLIER}/data/listings.csv.gz", "data_file6"),
]
# Listings left after each filter (printed by src/data_processing.py, notebook 02)
FUNNEL = [23109, 16182, 4716, 3864, 2879, 2674, 2674, 2437, 2368, 1209]
# Kind of each filter, in the order of FUNNEL[1:]: scope (what listing), valid price, quality
FUNNEL_GROUPS = ["scope", "scope", "price", "price", "price", "price", "quality", "quality", "scope"]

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
    ("dl_review", "dl_review_d", [("EN", "docs/ml-test-score.md")]),
    ("dl_readme", "dl_readme_d", [("EN", "readme_detailed.md"), ("ES", "README-es.md"), ("DE", "README-de.md")]),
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


def qa_items(lang):
    """Parse docs/qa-<lang>.md into {"qa_<n>": <details html>} for the numbered questions."""
    lines = (ROOT / "docs" / f"qa-{lang}.md").read_text(encoding="utf-8").splitlines()
    items, number = {}, None
    for line in lines:
        if line.startswith("## "):
            number = None
        elif m := re.match(r"^\*\*(\d+)\.\s+(.+?)\*\*\s*$", line):
            number = int(m.group(1))
            items[number] = {"q": m.group(2), "a": []}
        elif number is not None and line.strip():
            items[number]["a"].append(line.strip())
    return {
        f"qa_{n}": (
            f'<details class="qa"><summary>{inline(it["q"])}</summary><p>{inline(" ".join(it["a"]))}</p></details>'
        )
        for n, it in items.items()
    }


def data_ref(lang, t):
    """The files used and the filter funnel, as two small tables."""
    rows = [
        f'<tr><td><a href="{url}" rel="noopener" target="_blank">{name}</a></td><td>{t[key]}</td></tr>'
        for name, url, key in DATA_FILES
    ]
    rows.append(
        f'<tr><td><a href="{OSM_URL}" rel="noopener" target="_blank">OpenStreetMap</a></td>'
        f'<td>{t["data_file5"]}</td></tr>'
    )
    link = f'<a href="{POLICY_URL}" rel="noopener" target="_blank">{t["data_terms"]}</a>'
    parts = [
        f'<h3 class="group">{t["data_ref_title"]}</h3>',
        f'<p>{t["data_ref_intro"]}</p>',
        f'<table class="ref"><caption>{t["data_files_title"]}</caption><tbody>{"".join(rows)}</tbody></table>',
        f'<p class="note">{link}</p>',
        funnel_html(lang, t),
    ]
    return "\n      ".join(parts)


def funnel_html(lang, t):
    """One row per filter: a bar sized to the listings left, the number removed, and why."""
    rows, removed = [], {"scope": 0, "price": 0, "quality": 0}
    for i, left in enumerate(FUNNEL, start=1):
        width = left / FUNNEL[0] * 100
        if i == 1:
            tail = f'<span class="fn-left">{thousands(left, lang)}</span>'
            group, extra = "start", ""
        else:
            gone = FUNNEL[i - 2] - left
            group = FUNNEL_GROUPS[i - 2]
            removed[group] += gone
            tail = (
                f'<span class="fn-left">{thousands(left, lang)}</span>'
                f'<span class="fn-gone">&minus;{thousands(gone, lang)}</span>'
            )
            extra = f'<span class="fn-why">{t[f"data_r{i}"]}</span>'
        cls = "final" if i == len(FUNNEL) else group
        rows.append(
            f'<div class="fn {cls}"><span class="fn-label">{t[f"data_f{i}"]}</span>'
            f'<span class="fn-bar"><span style="width:{max(width, 1.2):.1f}%"></span></span>'
            f'<span class="fn-nums">{tail}</span>{extra}</div>'
        )
    legend = "".join(
        f'<span class="lg {key}">{t[f"data_g_{key}"]} {thousands(removed[key], lang)}</span>' for key in removed
    )
    total = sum(removed.values())
    return (
        f'<h4 class="funnel-title">{t["data_funnel_title"]}</h4>\n      <p>{t["data_funnel_lead"]}</p>\n'
        f'      <div class="funnel">{"".join(rows)}</div>\n'
        f'      <p class="funnel-sum"><strong>{t["data_funnel_total"]} {thousands(total, lang)}.</strong>'
        f' {legend}</p>\n'
        f'      <p class="note">{t["data_funnel_note"]}</p>'
    )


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


def inline_script_hash(template: str) -> str:
    """SHA-256 (base64) of the one inline script in the template, for the Content-Security-Policy."""
    scripts = re.findall(r"<script>(.*?)</script>", template, flags=re.S)
    assert len(scripts) == 1, "the page must have exactly one inline script"
    return base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode("ascii")


def fill(template, values):
    """Replace every {{name}} in the template with values[name]."""
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m.group(1)]), template)


def render_pages() -> dict:
    """Render every page in memory: {language: html}. build() writes them; a test compares them to the files."""
    texts = {code: json.loads((SITE / "i18n" / f"{code}.json").read_text(encoding="utf-8")) for code in LANGS}
    template = (SITE / "template.html").read_text(encoding="utf-8")
    pages = {}
    for lang in LANGS:
        t = dict(texts[lang])
        base = "" if lang == LANGS[0] else "../"
        ctx = dict(t)
        ctx.update(
            lang=lang, lang_upper=lang.upper(), base=base, demo_url=DEMO_URL,
            csp_script_hash=inline_script_hash(template),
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
            demo_ranges=ranges(lang, t), downloads=downloads(lang, t, base),
            data_ref=data_ref(lang, t), **qa_items(lang),
        )
        pages[lang] = fill(template, ctx)
    return pages


def build():
    copy_downloads()
    for lang, page in render_pages().items():
        out = SITE / page_path(lang)
        out.parent.mkdir(exist_ok=True)
        out.write_text(page, encoding="utf-8")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    build()
