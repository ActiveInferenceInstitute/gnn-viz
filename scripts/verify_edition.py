"""Compare a paired link report with Git inputs and both published paper files."""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

GUIDES = {"README.md", "docs/verification.md", "docs/manuscript/README.md"}


def require(value, message):
    if not value:
        raise ValueError(message)


def check_pair(pair, commit, html_digest):
    require(pair.get("mode") == "paired", "require both source and publication checks")
    for side, pages in (("tracked", GUIDES), ("staged", {"index.html"})):
        entry = pair[side]
        require(
            entry.get("mode") == side and entry.get("commit") == commit,
            "mixed sources",
        )
        require(
            entry.get("missing") == [] and entry.get("disallowed") == [],
            f"{side} link failure",
        )
        require(pages <= set(entry.get("pages", ())), f"incomplete {side} scope")
    require(pair["tracked"]["checked"] > 0, "no guide links checked")
    require(
        pair["staged"]["sha256"]["index.html"] == html_digest,
        "HTML changed after link check",
    )


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.fragments = set()
        self.images = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if key := attr.get("id"):
            require(key not in self.anchors, f"duplicate id {key}")
            self.anchors.add(key)
        if tag == "a":
            href = attr.get("href") or ""
            if href.startswith("#"):
                self.fragments.add(unquote(href[1:]))
            elif href:
                require(href.startswith("https://"), "unexpected local article link")
        if tag == "img":
            require((attr.get("alt") or "").strip(), "empty image description")
            prefix, _, encoded = (attr.get("src") or "").partition(",")
            require(prefix == "data:image/svg+xml;base64", "image is not embedded SVG")
            self.images.append(base64.b64decode(encoded, validate=True))


def check_html(raw, expected):
    page = _Page()
    page.feed(raw.decode("utf-8"))
    page.close()
    require(page.fragments <= page.anchors, "missing fragment")
    require(
        expected and page.images == expected, "embedded bytes or figure order changed"
    )
    return len(page.fragments)


def git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args],
        cwd=Path(__file__).resolve().parents[1],
        env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    )


def verify(edition, pair):
    commit = git("rev-parse", "HEAD").decode().strip()
    manifest = json.loads((edition / "manifest.json").read_bytes())
    require(
        manifest["format"] == "illustrated-research-paper-v1", "unexpected renderer"
    )
    require(
        set(manifest["outputs"]) == {"index.html", "paper.pdf"},
        "missing edition output",
    )
    report = {}
    for name, digest in manifest["outputs"].items():
        report[name] = (edition / name).read_bytes()
        require(
            hashlib.sha256(report[name]).hexdigest() == digest, f"stale output {name}"
        )
    check_pair(pair, commit, manifest["outputs"]["index.html"])
    inputs = {}
    for name, digest in manifest["inputs"].items():
        data = git("cat-file", "blob", f"{commit}:{name}")
        require(
            hashlib.sha256(data).hexdigest() == digest, f"input differs from Git {name}"
        )
        inputs[name] = data
    front = manifest["front_matter"]
    require(len(front) == 5, "expected a cover and four graphical abstracts")
    # The manifest sorts filenames. Read placement from the paper's inline image lines.
    body = []
    for section in manifest["sections"]:
        text = inputs["docs/manuscript/" + section].decode()
        body.extend(
            re.findall(r"^!\[.*?\]\((figures/[^()]+\.svg)\)", text, re.MULTILINE)
        )
    require(
        body and sorted(body) == sorted(manifest["figures"]), "body figure list changed"
    )
    images = [row["image"] for row in front] + body
    expected = [inputs["docs/manuscript/" + name] for name in images]
    references = check_html(report["index.html"], expected)
    return {
        "commit": commit,
        "guide_references": pair["tracked"]["checked"],
        "rendered_local_paths": pair["staged"]["checked"],
        "inputs": len(inputs),
        "fragments": references,
        "images": len(images),
        "outputs": manifest["outputs"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    parser.add_argument("link_report", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            verify(args.edition, json.loads(args.link_report.read_bytes())), indent=2
        )
    )
