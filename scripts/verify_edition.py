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


def field(mapping, key, context):
    require(isinstance(mapping, dict), f"{context} must be an object")
    require(key in mapping, f"{context} is missing required field {key!r}")
    return mapping[key]


def check_pair(pair, commit, html_digest):
    require(isinstance(pair, dict), "link report must be an object")
    require(pair.get("mode") == "paired", "require both source and publication checks")
    entries = {}
    for side, pages in (("tracked", GUIDES), ("staged", {"index.html"})):
        entry = field(pair, side, "link report")
        require(isinstance(entry, dict), f"{side} link report must be an object")
        mode = field(entry, "mode", f"{side} link report")
        entry_commit = field(entry, "commit", f"{side} link report")
        require(mode == side and entry_commit == commit, "mixed sources")
        missing = field(entry, "missing", f"{side} link report")
        disallowed = field(entry, "disallowed", f"{side} link report")
        require(missing == [] and disallowed == [], f"{side} link failure")
        reported_pages = field(entry, "pages", f"{side} link report")
        require(
            isinstance(reported_pages, list)
            and all(isinstance(page, str) for page in reported_pages)
            and pages <= set(reported_pages),
            f"incomplete {side} scope",
        )
        entries[side] = entry
    checked = field(entries["tracked"], "checked", "tracked link report")
    require(type(checked) is int and checked > 0, "no guide links checked")
    staged_checked = field(entries["staged"], "checked", "staged link report")
    require(
        type(staged_checked) is int and staged_checked >= 0,
        "invalid staged link count",
    )
    hashes = field(entries["staged"], "sha256", "staged link report")
    require(isinstance(hashes, dict), "staged link report sha256 must be an object")
    require(
        field(hashes, "index.html", "staged link report sha256") == html_digest,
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


def verify(edition, pair, *, git_reader=None, commit=None):
    edition = Path(edition)
    reader = git if git_reader is None else git_reader
    if commit is None:
        commit = reader("rev-parse", "HEAD").decode().strip()
    require(isinstance(commit, str) and commit, "commit must be a nonempty string")
    manifest = json.loads((edition / "manifest.json").read_bytes())
    require(isinstance(manifest, dict), "edition manifest must be an object")
    require(
        field(manifest, "format", "manifest") == "illustrated-research-paper-v1",
        "unexpected renderer",
    )
    outputs = field(manifest, "outputs", "manifest")
    require(isinstance(outputs, dict), "manifest outputs must be an object")
    require(set(outputs) == {"index.html", "paper.pdf"}, "missing edition output")
    report = {}
    for name, digest in outputs.items():
        require(
            isinstance(name, str) and isinstance(digest, str), "invalid output entry"
        )
        path = edition / name
        require(path.is_file(), f"missing output {name}")
        report[name] = path.read_bytes()
        require(
            hashlib.sha256(report[name]).hexdigest() == digest, f"stale output {name}"
        )
    check_pair(pair, commit, outputs["index.html"])
    declared_inputs = field(manifest, "inputs", "manifest")
    require(isinstance(declared_inputs, dict), "manifest inputs must be an object")
    inputs = {}
    for name, digest in declared_inputs.items():
        require(
            isinstance(name, str) and isinstance(digest, str), "invalid input entry"
        )
        data = reader("cat-file", "blob", f"{commit}:{name}")
        require(isinstance(data, (bytes, bytearray)), f"invalid Git input {name}")
        inputs[name] = bytes(data)
        require(
            hashlib.sha256(inputs[name]).hexdigest() == digest,
            f"input differs from Git {name}",
        )
    front = field(manifest, "front_matter", "manifest")
    require(isinstance(front, list), "manifest front_matter must be an array")
    require(len(front) == 5, "expected a cover and four graphical abstracts")
    front_images = []
    for index, row in enumerate(front):
        image = field(row, "image", f"front_matter[{index}]")
        require(
            isinstance(image, str) and image,
            f"front_matter[{index}].image must be a nonempty string",
        )
        front_images.append(image)
    sections = field(manifest, "sections", "manifest")
    require(
        isinstance(sections, list) and all(isinstance(item, str) for item in sections),
        "manifest sections must be an array of strings",
    )
    # The manifest sorts filenames. Read placement from the paper's inline image lines.
    body = []
    for section in sections:
        name = "docs/manuscript/" + section
        require(name in inputs, f"missing declared section input {name}")
        try:
            text = inputs[name].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"section {section} is not UTF-8") from exc
        body.extend(
            re.findall(r"^!\[.*?\]\((figures/[^()]+\.svg)\)", text, re.MULTILINE)
        )
    figures = field(manifest, "figures", "manifest")
    require(
        isinstance(figures, list) and all(isinstance(item, str) for item in figures),
        "manifest figures must be an array of strings",
    )
    require(body and sorted(body) == sorted(figures), "body figure list changed")
    images = front_images + body
    expected = []
    for name in images:
        key = "docs/manuscript/" + name
        require(key in inputs, f"missing declared image input {key}")
        expected.append(inputs[key])
    references = check_html(report["index.html"], expected)
    return {
        "commit": commit,
        "guide_references": field(
            field(pair, "tracked", "link report"), "checked", "tracked link report"
        ),
        "rendered_local_paths": field(
            field(pair, "staged", "link report"), "checked", "staged link report"
        ),
        "inputs": len(inputs),
        "fragments": references,
        "images": len(images),
        "outputs": outputs,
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
