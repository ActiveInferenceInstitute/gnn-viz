"""Produce a self-contained report and independently consumable data tables."""

import argparse
import csv
import hashlib
import html
import io
import json
import sys
import tempfile
from pathlib import Path

from . import __version__
from .beliefs import CONTROLLED, COORDINATED, belief_table, trajectory_tables
from .figures import (
    belief_figure,
    serialize,
    topology_figure,
    trace_figure,
    trajectory_figure,
)
from .records import read_document, topology_tables, trace_tables

# Spreadsheet applications can evaluate string cells that begin with a formula
# marker or an initial control character. Prefix those cells with an apostrophe
# in CSV downloads so the original text remains visible and is treated as text.
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def cell(value):
    if isinstance(value, tuple):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def csv_cell(value):
    if isinstance(value, str) and value.startswith(CSV_FORMULA_PREFIXES):
        return "'" + value
    return cell(value)


def csv_bytes(table):
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(table.columns)
    writer.writerows([csv_cell(value) for value in row] for row in table.rows)
    return out.getvalue().encode()


def html_table(table):
    headings = "".join(
        f'<th scope="col">{html.escape(col)}</th>' for col in table.columns
    )
    rows = "".join(
        "<tr>"
        + "".join(f"<td>{html.escape(cell(item))}</td>" for item in row)
        + "</tr>"
        for row in table.rows
    )
    return f'<section><h2>{table.name.title()}</h2><a href="{table.name}.csv">Download {table.name} CSV</a><div class="scroll" role="region" aria-label="{table.name} table" tabindex="0"><table><caption>{len(table.rows)} {table.name}</caption><thead><tr>{headings}</tr></thead><tbody>{rows}</tbody></table></div></section>'


CSS = """
:root{font-family:system-ui,sans-serif;color:#102d3a;background:#f9faf7}
body{margin:auto;max-width:70rem;padding:clamp(.8rem,3vw,2.4rem)}
h1{font-size:clamp(2rem,5vw,3rem)}h2{margin:.5rem 0}section{margin:2rem 0}
.scroll{overflow:auto;max-width:100%;margin-top:1rem}svg{display:block;min-width:36rem;width:100%}
svg[data-layout="trajectory"]{min-width:var(--trajectory-width)}
svg[style*="--figure-width"]{min-width:var(--figure-width)}
table{border-collapse:collapse;width:100%;font-size:.95rem}th,td{text-align:left;vertical-align:top;padding:.55rem;border-bottom:1px solid #9eafa9}
caption{text-align:left;font-weight:bold;margin:.5rem 0}a{color:#07564c}code{overflow-wrap:anywhere}.scroll:focus{outline:2px solid #106756}
dt{font-weight:bold}dd{margin:0 0 .5rem}a:focus-visible{outline:2px solid #106756;outline-offset:3px}
"""


def render(kind, source, out):
    raw, doc = read_document(source)
    data_hash = hashlib.sha256(raw).hexdigest()
    provenance = ""
    if kind == "topology":
        tables = topology_tables(doc)
        title = "Routing topology"
        figure = topology_figure(tables)
        summary = f"{len(tables[1].rows)} participants and {len(tables[0].rows)} declared routes."
    elif kind == "trace":
        tables = trace_tables(doc)
        title = "Run trace"
        figure = trace_figure(tables)
        summary = f"Run {doc['run_id']} ({doc['state']}). {len(tables[0].rows)} deliveries, {len(tables[1].rows)} calls and {len(tables[2].rows)} journal events."
    elif doc.get("schema") in (COORDINATED, CONTROLLED):
        tables = trajectory_tables(doc)
        title = "Belief trajectory"
        figure = trajectory_figure(tables)
        if doc["schema"] == COORDINATED:
            summary = f"{len(tables[1].rows)} samples from {len(doc['ports'])} disclosed source ports. Each port has its own panel and state coordinates."
            lineage = doc["provenance"]
            provenance = (
                "<section><h2>Run provenance</h2><dl>"
                f"<dt>Run</dt><dd>{html.escape(lineage['run_id'])}</dd>"
                f"<dt>Workflow</dt><dd><code>{lineage['workflow_sha256']}</code></dd>"
                f"<dt>Journal</dt><dd><code>{lineage['journal_sha256']}</code></dd>"
                "</dl></section>"
            )
        else:
            summary = f"{len(tables[1].rows)} native filtering steps. At each step the action index identifies the transition into that step, when applicable."
            catalog = ""
            if "catalog_sha256" in doc:
                catalog = f"<dt>Model catalog</dt><dd><code>{doc['catalog_sha256']}</code></dd>"
            provenance = (
                "<section><h2>Execution provenance</h2><dl>"
                f"<dt>Record</dt><dd><code>{doc['record_sha256']}</code></dd>"
                f"<dt>Output</dt><dd><code>{doc['output_sha256']}</code></dd>"
                f"{catalog}"
                "</dl></section>"
            )
    else:
        table = belief_table(doc)
        tables = (table,)
        title = "Belief trajectory"
        figure = belief_figure(table)
        summary = f"{len({row[0] for row in table.rows})} observations and {len({row[1] for row in table.rows})} state coordinates."
        if doc["schema"] == "gnn-execution-receipt/v1":
            summary += " A single native observation uses zero-based state indices."
    svg = serialize(figure)
    inline = svg.decode().split("?>", 1)[1]
    outputs = {f"{table.name}.csv": csv_bytes(table) for table in tables}
    outputs["figure.svg"] = svg
    outputs["index.html"] = (
        f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
        f"<style>{CSS}</style><main><h1>{title}</h1><p>{html.escape(summary)}</p>"
        f'<div class="scroll" role="region" aria-label="Figure" tabindex="0">{inline}</div><p><a href="figure.svg">Download figure</a></p>'
        + "".join(html_table(table) for table in tables)
        + provenance
        + f'<p>Input SHA-256 <code>{data_hash}</code></p><a href="manifest.json">Artifact manifest</a></main></html>\n'
    ).encode()
    manifest = {
        "schema": "gnn-visual-report/v1",
        "input_schema": doc["schema"],
        "input_sha256": data_hash,
        "generator_version": __version__,
        "rows": {table.name: len(table.rows) for table in tables},
        "files": {
            key: hashlib.sha256(data).hexdigest()
            for key, data in sorted(outputs.items())
        },
    }
    outputs["manifest.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    out = Path(out)
    if out.exists():
        raise ValueError(f"output directory already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as staging:
        prepared = Path(staging) / "report"
        prepared.mkdir()
        for name, data in outputs.items():
            (prepared / name).write_bytes(data)
        prepared.rename(out)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gnn-viz")
    parser.add_argument("--version", action="version", version=__version__)
    subcommands = parser.add_subparsers(dest="kind", required=True)
    for kind in ("topology", "trace", "beliefs"):
        sub = subcommands.add_parser(kind)
        sub.add_argument("source", type=Path)
        sub.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        manifest = render(args.kind, args.source, args.out)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(manifest, sort_keys=True))
    return 0
