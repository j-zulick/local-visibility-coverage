"""Deterministic, local replay for the documented fictional example."""

import argparse
import json
from datetime import date
from pathlib import Path


context_fields = ("query", "device", "engine", "observed_on", "surface")


def classify(row, context, depth):
    if any(row.get(key) != context[key] for key in context_fields):
        return "unknown", "context_mismatch"
    rank = row.get("rank")
    observed_depth = row.get("observed_depth")
    if type(observed_depth) is not int or observed_depth <= 0:
        return "unknown", "missing_or_invalid_depth"
    if rank is not None and (type(rank) is not int or not 1 <= rank <= observed_depth):
        return "unknown", "invalid_rank"
    if rank is not None and rank <= depth:
        return "ranked", "observed_within_requested_depth"
    if observed_depth >= depth and row.get("complete") is True:
        return "verified_absent", "complete_requested_depth"
    return "unknown", "incomplete_requested_depth"


def evaluate(data):
    if not isinstance(data, dict):
        raise ValueError("the fixture must be a JSON object")
    context = data["context"]
    depth = data["requested_depth"]
    if type(depth) is not int or depth <= 0:
        raise ValueError("Requested depth must be a positive integer")
    if not isinstance(context, dict):
        raise ValueError("'context' must be an object")
    for key in context_fields:
        if key not in context:
            raise ValueError(f"missing required field 'context.{key}'")
    if any(not context.get(key) for key in context_fields):
        raise ValueError("A complete comparison context is required")
    date.fromisoformat(context["observed_on"])
    slots = {}
    for row in data["observations"]:
        slots.setdefault(row["cell"], []).append(row)
    outcomes = []
    totals = {"ranked": 0, "verified_absent": 0, "unknown": 0}
    cells = data["cells"]
    if any(not cell for cell in cells) or len(set(cells)) != len(cells):
        raise ValueError("Cells must have unique non-empty IDs")
    for cell in cells:
        rows = slots.pop(cell, [])
        if len(rows) == 1:
            verdict, reason = classify(rows[0], context, depth)
        else:
            verdict, reason = "unknown", "ambiguous_capture" if rows else "missing_capture"
        totals[verdict] += 1
        outcomes.append({"cell": cell, "status": verdict, "reason": reason})
    return {"context": context, "requested_depth": depth, "denominator": len(cells),
            "counts": totals, "cells": outcomes, "out_of_grid": sorted(slots)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    options = parser.parse_args()
    try:
        data = json.loads(options.fixture.read_text(encoding="utf-8"))
        result = evaluate(data)
    except KeyError as error:
        parser.error(f"missing required field '{error.args[0]}'")
    except (AttributeError, OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
