"""Checks on the project site: the committed pages must be up to date, safe and free of broken links."""
import base64
import hashlib
import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
spec = importlib.util.spec_from_file_location("site_build", SITE / "build.py")  # not "site": that is a stdlib module
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
PAGES = {lang: SITE / build.page_path(lang) for lang in build.LANGS}


def committed(lang) -> str:
    return PAGES[lang].read_text(encoding="utf-8")


@pytest.mark.parametrize("lang", build.LANGS)
def test_the_committed_page_is_what_the_build_produces(lang):
    """Fails when a template, a text file or a Q&A note changed without running `python site/build.py`."""
    assert committed(lang) == build.render_pages()[lang]


def test_the_committed_downloads_are_copies_of_the_current_documents():
    for _, _, files in build.DOWNLOADS:
        for _, path in files:
            assert (SITE / "downloads" / Path(path).name).read_bytes() == (ROOT / path).read_bytes(), path


@pytest.mark.parametrize("lang", build.LANGS)
def test_the_content_security_policy_matches_the_one_inline_script(lang):
    html = committed(lang)
    script = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    assert len(script) == 1  # a second inline script would be blocked by the policy
    digest = base64.b64encode(hashlib.sha256(script[0].encode("utf-8")).digest()).decode()
    policy = re.search(r'Content-Security-Policy" content="([^"]*)"', html).group(1)
    assert f"'sha256-{digest}'" in policy
    assert "default-src 'none'" in policy and "'unsafe-inline'" not in policy.split("style-src")[0]
    assert "connect-src 'none'" in policy and "form-action 'none'" in policy


@pytest.mark.parametrize("lang", build.LANGS)
def test_external_links_open_safely_and_no_placeholder_is_left(lang):
    html = committed(lang)
    assert "{{" not in html and "}}" not in html
    for tag in re.findall(r"<a [^>]*target=\"_blank\"[^>]*>", html):
        assert 'rel="noopener"' in tag, tag
    assert not re.findall(r'(?:src|href)="http://', html)  # no plain-http resources or links


@pytest.mark.parametrize("lang", build.LANGS)
def test_every_download_and_page_link_points_to_a_file_that_exists(lang):
    html = committed(lang)
    here = PAGES[lang].parent
    pages = r"index\.html|es/index\.html|de/index\.html"
    for target in set(re.findall(rf'href="((?:\.\./)?(?:downloads/[^"]+|{pages}))"', html)):
        assert (here / target).resolve().is_file(), target
    for target in set(re.findall(r'(?:src|href)="((?:\.\./)?assets/[^"]+)"', html)):
        assert (here / target).resolve().is_file(), target


def test_numbers_are_formatted_for_each_language():
    assert build.num(33.2, "en") == "33.2" and build.num(33.2, "es") == "33,2"
    assert build.thousands(23109, "en") == "23,109" and build.thousands(23109, "de") == "23.109"


def test_the_funnel_removed_counts_add_up_and_end_at_the_modelling_table():
    steps = list(zip(build.FUNNEL, build.FUNNEL[1:], strict=False))
    assert build.FUNNEL[0] - build.FUNNEL[-1] == sum(before - after for before, after in steps)
    assert build.FUNNEL[-1] == 1209 and len(build.FUNNEL_GROUPS) == len(build.FUNNEL) - 1
