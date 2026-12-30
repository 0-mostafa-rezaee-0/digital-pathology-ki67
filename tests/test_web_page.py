"""Cheap checks that the page is wired up. scripts/browser_check.mjs opens a real browser."""

import json
import re
import shutil
import subprocess

import pytest
from _common import ROOT

from dpscore.fields import global_index, hotspot_index

WEB = ROOT / "web"
HTML = (WEB / "index.html").read_text()
SCRIPTS = (WEB / "app.mjs").read_text() + (WEB / "fields.mjs").read_text()
STUDY = json.loads((WEB / "study.json").read_text())


def test_every_element_the_script_uses_exists():
    wanted = set(re.findall(r'\$\("([\w-]+)"\)', SCRIPTS))
    wanted |= {"row-v1", "row-v2", "row-truth", "cutoff1", "cutoff2"}
    assert len(wanted) > 15
    assert wanted <= set(re.findall(r'id="([\w-]+)"', HTML))


def test_linked_files_exist():
    for name in re.findall(r'(?:src|href)="(?!https:)([^"#]+)"', HTML):
        assert (WEB / name).is_file(), name
    for sample in json.loads((WEB / "samples" / "index.json").read_text()):
        assert (WEB / "samples" / f"{sample['name']}.png").is_file()


def test_nothing_the_security_policy_would_block():
    headers = json.loads((WEB / "vercel.json").read_text())["headers"][0]["headers"]
    policy = next(h["value"] for h in headers if h["key"] == "Content-Security-Policy")
    assert "unsafe" not in policy
    assert not re.search(r"<script(?![^>]*\bsrc=)", HTML)  # no inline scripts
    assert "style=" not in HTML and not re.search(r"\son\w+=", HTML)
    assert "not a diagnostic tool" in HTML


def test_quoted_accuracy_matches_the_results():
    metrics = json.loads((ROOT / "results" / "v2" / "metrics.json").read_text())
    assert len(STUDY["accuracy"]["rows"]) == len(metrics) == 3
    for row, block in zip(STUDY["accuracy"]["rows"], metrics.values(), strict=True):
        for method in ("v1", "net"):
            assert row[method]["mae"] == block[method]["tile"]["mae"]
            assert row[method]["interval"] == block[method]["tile"]["mae_interval"]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
@pytest.mark.parametrize("tissue", ["Bladder", "Lung"])
def test_page_and_python_agree_on_whole_area_and_hotspot(tissue):
    saved = json.loads((ROOT / "results" / "v2" / "fields.json").read_text())[tissue]
    for source in ("truth", "v1", "net"):
        pairs = [f[source] for f in STUDY["fields"][tissue]["fields"]]
        code = (f"import {{ scoreFields }} from '{(WEB / 'fields.mjs').as_uri()}';"
                f"const f = {json.dumps(pairs)}.map(([pos, n]) => ({{ pos, n }}));"
                "console.log(JSON.stringify(scoreFields(f)));")
        js = json.loads(subprocess.run(["node", "--input-type=module", "-e", code],
                                       capture_output=True, text=True, check=True).stdout)
        pos, n = zip(*pairs, strict=True)
        assert js["global"] == pytest.approx(global_index(pos, n)) == \
            pytest.approx(saved[source]["global"])
        assert js["hotspot"] == pytest.approx(hotspot_index(pos, n)[0]) == \
            pytest.approx(saved[source]["hotspot"])
