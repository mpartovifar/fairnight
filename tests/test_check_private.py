from scripts import check_private as cp


def test_finds_machine_paths_on_linux_mac_and_windows():
    text = "fine line\nsee /home/someone/project\nand /Users/Someone/code\nor C:\\Users\\someone\\x\nhttp://example.com/home"
    found = cp.find_machine_paths(text)
    assert len(found) == 3 and not any("example.com" in line for line in found)


def test_clean_text_has_no_findings():
    assert cp.find_machine_paths("models/final-model.pkl\ndata/raw is gitignored\n") == []


def test_private_folders_are_flagged_but_placeholders_are_not():
    tracked = ["README.md", "data/raw/.gitkeep", "data/raw/listings.csv.gz", "data/processed/table.csv", "src/x.py"]
    assert cp.tracked_private_files(tracked) == ["data/raw/listings.csv.gz", "data/processed/table.csv"]


def test_local_reference_books_must_never_be_tracked():
    tracked = ["README.md", "academic/rules_of_ml.pdf", "docs/qa-en.md"]
    assert cp.tracked_private_files(tracked) == ["academic/rules_of_ml.pdf"]
