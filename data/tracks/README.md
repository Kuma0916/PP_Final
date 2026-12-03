# Public track data

Unmodified CSV files from TUMFTM/global_racetrajectory_optimization. The pinned
commit, URLs, retrieval date, and SHA-256 hashes are in `manifest.json`.
`LICENSE` is reproduced from that repository (LGPL-3.0). The project uses the
track data, not TUM's optimizer or parallel routines.

Columns: `x_m,y_m,w_tr_right_m,w_tr_left_m`. Our normal points left; positive
lateral offsets use the fourth column's width, negative offsets the third.
The importer builds a periodic cubic Hermite centerline parameterized by raw
cumulative chord length. Samples are uniform in that parameter, not guaranteed
to be exactly uniform in the interpolated curve's arc length. Widths are linearly
interpolated in the same parameter. Raw input files are not modified.

`half_width` in the legacy C++ structure is now the maximum of the two widths:
it scales chromosome offsets. Feasibility uses each side's actual width and
the 0.35 m margin separately, not this scale. The admissible corridor is the
interpolated reference-normal model; dense checks do not prove exact containment
inside every original track-boundary segment.

The current paper uses `--smooth-track`: fixed 5 m knots in the same raw
station parameter, C2 quintic centerline/offset-scale interpolation, and
the unchanged original left/right width interpolation. Thus `half_width`
is a smooth positive coordinate scale in this mode, rather than a pointwise
maximum of the limits. The legacy mode remains available for reproducing
earlier evidence. Its offset-path tangent jumps and raw curvature noise were
exposed by finer-grid tests and are explicitly diagnosed in the new report.

## Included data and recovery

All three CSVs, their upstream license and `manifest.json` are committed to
GitHub. A normal clone requires no separate dataset download. From the project
root, verify the local files offline with:

```bash
python3 scripts/fetch_tracks.py --verify
```

To recover missing or modified data from the exact pinned upstream commit:

```bash
python3 scripts/fetch_tracks.py
```

The script uses only the Python standard library and checks SHA-256 hashes
against the committed manifest before writing the downloaded files.
