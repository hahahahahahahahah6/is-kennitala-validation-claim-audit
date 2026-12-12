# Icelandic identifier claim audit

This tool compares selected documentation statements about Icelandic identifiers with static Python call evidence. It does not execute the inspected project or establish whether an identifier belongs to a real person. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m is_kennitala_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.is_.kennitala` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate kennitala number
no kennitala validation
documented-is-kennitala-validation-claim-false
documented-no-is-kennitala-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, a kennitala has ten digits: a DDMMYY birth date, or registration date with 4 added to the first digit for organisations, followed by two random digits, one check digit and a century digit (9 for the 1900s, 0 for the 2000s). The display form is DDMMYY-XXXX. After compaction, checks run in order: FORMAT, COMPONENT, CHECKSUM. The format pattern is `^[0-7]\d[01]\d\d\d\d\d\d[09]$`; there is no separate length check. The date must be real, subtracting 40 from the day for organisations when it is at least 40. The weighted sum uses weights 3, 2, 7, 6, 5, 4, 3, 2, 1, 0 and must be divisible by 11; `checksum` returns its remainder as an integer. Compaction removes hyphens anywhere, uppercases and strips the ends, but retains interior spaces. Formatting groups digits 6-4 with a hyphen without judging validity. The module provides `validate`, `is_valid`, `compact`, `clean`, `checksum` and `format`, but no `calc_check_digit`. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
