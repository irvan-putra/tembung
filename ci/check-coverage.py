#!/usr/bin/env python3
"""Fail unless every Go file's statements are 100 covered.

Go's cover tool reports one measure - statements, from the profile
`go test -coverprofile` writes - so that is what this gates, for every file and
for the total. A failure names the file and the count.

Every file in the profile is gated, including the ones no test touches: a
package with no test is in the profile at 0, which is the gap the gate exists to
show rather than to skip.

A report that is missing, empty or unreadable is a failed gate, not a pass.

Exit codes: 0 every figure at 100, 1 a figure is short, 2 no usable report.
"""

import argparse
import os
import sys

DEFAULT_REPORT = "coverage.out"


def load(path):
    entries = {}
    with open(path, encoding="utf-8") as handle:
        header = handle.readline().strip()
        if not header.startswith("mode:"):
            raise ValueError("no mode: header; this is not a Go coverage profile")
        for line in handle:
            line = line.strip()
            if not line:
                continue
            location, statements, count = line.rsplit(" ", 2)
            name = location.rsplit(":", 1)[0]
            total = int(statements)
            covered = total if int(count) > 0 else 0
            entry = entries.setdefault(name, [0, 0])
            entry[0] += covered
            entry[1] += total
    return entries


def percent(covered, total):
    if total == 0:
        return "   -  "
    return "%6.2f%%" % (100.0 * covered / total)


def gate(report_path, max_short):
    if not os.path.exists(report_path):
        print("coverage gate: no profile at %s" % report_path, file=sys.stderr)
        print(
            "coverage gate: the tests did not run, so nothing was measured. A "
            "missing profile is a failed gate, not a pass.",
            file=sys.stderr,
        )
        return 2

    try:
        entries = load(report_path)
    except (ValueError, OSError) as error:
        print(
            "coverage gate: %s is not a readable Go coverage profile: %s"
            % (report_path, error),
            file=sys.stderr,
        )
        return 2

    if not entries:
        print("coverage gate: %s holds no files" % report_path, file=sys.stderr)
        print(
            "coverage gate: an empty profile is a failed gate, not a pass.",
            file=sys.stderr,
        )
        return 1

    short = []
    covered_total = 0
    statements_total = 0
    for name in sorted(entries):
        covered, total = entries[name]
        covered_total += covered
        statements_total += total
        if total and covered < total:
            short.append((name, covered, total))

    print("coverage gate: statements at 100")
    print("  (Go's cover tool reports statements only; there is no second figure to gate)\n")
    print("measured files (%d)" % len(entries))
    print(
        "  %-11s %9d/%-9d %s"
        % ("statements", covered_total, statements_total, percent(covered_total, statements_total))
    )
    print()

    if not short:
        print("coverage gate: PASSED - every file is at 100")
        return 0

    print(
        "short: %d file%s"
        % (len(short), "" if len(short) == 1 else "s")
    )
    for name, covered, total in short[:max_short]:
        print("  statements  %d of %d   %s" % (covered, total, name))
    if len(short) > max_short:
        print("  ... and %d more" % (len(short) - max_short))
    print()
    print(
        "coverage gate: FAILED - %d file%s short; every one of them has to reach "
        "100 before this gate is green" % (len(short), "" if len(short) == 1 else "s")
    )
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--report",
        default=DEFAULT_REPORT,
        help="path to the Go coverage profile (default: %s)" % DEFAULT_REPORT,
    )
    parser.add_argument(
        "--max-short",
        type=int,
        default=60,
        help="how many short files to list (default: 60)",
    )
    args = parser.parse_args(argv)
    return gate(args.report, args.max_short)


if __name__ == "__main__":
    sys.exit(main())
