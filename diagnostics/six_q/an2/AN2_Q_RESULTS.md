# AN-2 Part Q: quarterly re-scan, set up (not scheduled)

`SHADOW_ONLY`. Plan: `AN2_PLAN.md` Part Q (frozen at eaa64b3).

## What was built

| File | What it is | Check |
|---|---|---|
| `an1/an1_am1.py` | The AN1-AM-1 post-processing that produced `an1_output.json` from `an1_output_v1.json` | Reproduces `an1_output.json` **byte for byte** |
| `an1/rescan.py` | Refresh, scan, and dated record (usage in its docstring) | See below |
| `an1/snapshots/flags_2026-11-11.json` | First snapshot: today's `an1_output.json` plus its dates | `seed` refuses to run twice: snapshots are append-only |

## How `rescan.py` works

1. **Refresh.**
   - Fetches each company's SEC submissions and companyfacts files into `data/six_q/raw/sec/rescan/<date>/`. The original files are never overwritten.
   - Requests are recorded in the manifest under `sec-rescan-<date>`, with a cap of 1,000 per date, separate from the project's SEC cap.
   - 834 companies need 1,668 files, so a full refresh takes two runs with the same `--date`. No snapshot is written until every file has been attempted.
2. **Scan.**
   - Runs `an1.scan()` unchanged, then AN1-AM-1.
   - A company whose refresh failed is scanned on its older file and marked `stale_source`.
3. **Record.**
   - Writes `snapshots/flags_<date>.json`, refusing to overwrite.
   - Writes `changes_<date>.md`, listing new, gone and continuing flags against the previous snapshot, plus the companies scanned on older files.

**One implementation choice to note (mine, not in the frozen plan).** The date windows roll with the scan date and keep AN-1's lengths:
- event filings: the scan date minus 194 days, up to the scan date;
- numeric flags current: the period ends no earlier than the scan date minus 225 days;
- goodwill-impairment period: ends no earlier than the scan date minus 345 days.

On 2026-11-11 these equal AN-1's frozen dates exactly. Without rolling windows, a re-scan would keep looking at May–November 2026.

## Tests run

| Test | Result |
|---|---|
| `rescan.py scan --date 2026-11-11 --no-refresh` against `an1_output.json` | **834 of 834 records identical** |
| Live refresh of one company (Adobe; 2 SEC requests under `sec-rescan-2026-11-11`), then scan through the dated folder | Both files HTTP 200. Adobe's record is identical to the stored one, and it was not marked stale |
| `seed` run a second time | Refused |

**Not tested:** a full 1,668-file refresh, and the `changes_<date>.md` output against a real second snapshot. The first real second snapshot will exercise both.

## Not set up

Running this on a schedule (an unattended job that fetches about 1,700 SEC files a quarter and commits the results) needs the owner's separate yes, as the plan says.
