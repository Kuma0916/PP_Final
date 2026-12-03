"""Save a figure and its plotted values, independently of PDF font rendering."""

from pathlib import Path
import json
import math
import numpy as np


def numbers(value):
    """Convert arrays/masked values to portable, finite JSON values."""
    if isinstance(value, (np.ndarray, np.ma.MaskedArray)):
        return numbers(np.ma.asarray(value).filled(np.nan).tolist())
    if isinstance(value, (list, tuple)):
        return [numbers(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    return value


def label(artist):
    value = artist.get_label()
    return None if not value or value.startswith("_") else value


def save_pdf(fig, path):
    """Use the normal PDF writer, then record scientific data and styling."""
    path = Path(path)
    fig.savefig(path)
    axes = []
    for ax in fig.axes:
        collections = []
        for artist in ax.collections:
            item = {"kind": type(artist).__name__, "label": label(artist)}
            if hasattr(artist, "get_segments"):
                item["segments"] = numbers(artist.get_segments())
            elif hasattr(artist, "get_offsets"):
                item["offsets"] = numbers(artist.get_offsets())
            # Includes fill_between polygons, not just line/error-bar series.
            if hasattr(artist, "get_paths"):
                item["paths"] = [numbers(p.vertices) for p in artist.get_paths()]
            collections.append(item)
        axes.append(
            {
                "title": ax.get_title(),
                "xlabel": ax.get_xlabel(),
                "ylabel": ax.get_ylabel(),
                "xscale": ax.get_xscale(),
                "yscale": ax.get_yscale(),
                "lines": [
                    dict(
                        label=label(line),
                        xy=numbers(line.get_xydata()),
                        color=numbers(line.get_color()),
                        marker=line.get_marker(),
                        linestyle=line.get_linestyle(),
                    )
                    for line in ax.lines
                ],
                "collections": collections,
                "patches": [
                    dict(
                        kind=type(p).__name__,
                        label=label(p),
                        vertices=numbers(
                            p.get_patch_transform().transform(p.get_path().vertices)
                        ),
                        facecolor=numbers(p.get_facecolor()),
                        linestyle=p.get_linestyle(),
                    )
                    for p in ax.patches
                ],
                "texts": [text.get_text() for text in ax.texts],
                "legend": ax.get_legend_handles_labels()[1],
            }
        )
    audit = {
        "schema": 1,
        "axes": axes,
        "figure_texts": [text.get_text() for text in fig.texts],
        "figure_legends": [
            [text.get_text() for text in legend.get_texts()] for legend in fig.legends
        ],
    }
    path.with_suffix(".plot.json").write_text(
        json.dumps(audit, allow_nan=False, separators=(",", ":")) + "\n"
    )
