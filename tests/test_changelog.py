from scripts import make_changelog as mc


def test_parse_subject():
    assert mc.parse_subject("feat: add the app") == ("feat", "add the app")
    assert mc.parse_subject("fix(app): clamp the range") == ("fix", "clamp the range")
    assert mc.parse_subject("feat!: break things") == ("feat", "break things")
    assert mc.parse_subject("Initial commit") == ("other", "Initial commit")
    assert mc.parse_subject("wip: not a known type") == ("other", "wip: not a known type")


def test_group_commits_skips_merges_and_keeps_order():
    groups = mc.group_commits(["feat: b", "Merge branch x", "", "feat: a", "docs: d"])
    assert groups == {"feat": ["b", "a"], "docs": ["d"]}


def test_the_changelog_commit_itself_is_skipped():
    assert mc.group_commits(["docs: generate the changelog", "feat: a"]) == {"feat": ["a"]}


def test_render_orders_sections_and_omits_empty_ones():
    text = mc.render(["docs: d", "feat: f", "fix: x"])
    assert text.index("### Features") < text.index("### Fixes") < text.index("### Documentation")
    assert "### Tests" not in text and "- f" in text and text.endswith("\n")
