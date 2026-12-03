"""Common scientific plotting style; PDF, PNG, and actual-data audit output."""

from dataclasses import dataclass
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .plot_audit import save_pdf


def configure_style():
    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "savefig.bbox": "tight",
        }
    )


@dataclass(frozen=True)
class FigureOutput:
    directory: Path

    def save(self, fig, name):
        self.directory.mkdir(parents=True, exist_ok=True)
        save_pdf(fig, self.directory / (name + ".pdf"))
        fig.savefig(self.directory / (name + ".png"), dpi=180)
        plt.close(fig)
