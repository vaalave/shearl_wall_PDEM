import argparse
import csv
import os


def plot_fiber_section(out_png_path, *, WSec, TSec, CSec, WCol, dSR1, dSR2, show=False):
    """
    Standalone section plotter (no OpenSees dependency).
    Section local coordinates: y = width direction, z = thickness direction.
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    pa1 = TSec / 2.0
    pa2 = WSec / 2.0

    def _linspace(a, b, n):
        if n <= 1:
            return [a]
        step = (b - a) / (n - 1)
        return [a + i * step for i in range(n)]

    patches = [
        ("CC-left", (-pa2 + CSec, -pa1 + CSec, -pa2 + WCol, pa1 - CSec), "cc"),
        ("CC-right", (pa2 - WCol, -pa1 + CSec, pa2 - CSec, pa1 - CSec), "cc"),
        ("UC-web", (-pa2 + WCol, -pa1 + CSec, pa2 - WCol, pa1 - CSec), "uc_web"),
        ("UC-bottom", (-pa2, -pa1, pa2, -pa1 + CSec), "uc_cover"),
        ("UC-top", (-pa2, pa1 - CSec, pa2, pa1), "uc_cover"),
        ("UC-left", (-pa2, -pa1 + CSec, -pa2 + CSec, pa1 - CSec), "uc_cover"),
        ("UC-right", (pa2 - CSec, -pa1 + CSec, pa2, pa1 - CSec), "uc_cover"),
    ]

    rebars = [
        ("SR1-left-bot", 4, -pa2 + CSec, -pa1 + CSec, -pa2 + WCol, -pa1 + CSec, dSR1, "sr1"),
        ("SR1-left-top", 4, -pa2 + CSec, pa1 - CSec, -pa2 + WCol, pa1 - CSec, dSR1, "sr1"),
        ("SR1-right-bot", 4, pa2 - WCol, -pa1 + CSec, pa2 - CSec, -pa1 + CSec, dSR1, "sr1"),
        ("SR1-right-top", 4, pa2 - WCol, pa1 - CSec, pa2 - CSec, pa1 - CSec, dSR1, "sr1"),
        ("SR2-web-bot", 6, -pa2 + WCol, -pa1 + CSec, pa2 - WCol, -pa1 + CSec, dSR2, "sr2"),
        ("SR2-web-top", 6, -pa2 + WCol, pa1 - CSec, pa2 - WCol, pa1 - CSec, dSR2, "sr2"),
    ]

    colors = {
        "cc": ("#D55E00", 0.22),
        "uc_web": ("#0072B2", 0.14),
        "uc_cover": ("#56B4E9", 0.10),
        "sr1": "#111111",
        "sr2": "#009E73",
    }

    fig, ax = plt.subplots(figsize=(8.6, 3.2), dpi=140)
    ax.set_aspect("equal", adjustable="box")

    legend_done = set()
    for _name, (yI, zI, yJ, zJ), kind in patches:
        ymin, ymax = (yI, yJ) if yI <= yJ else (yJ, yI)
        zmin, zmax = (zI, zJ) if zI <= zJ else (zJ, zI)
        c, a = colors[kind]
        label = None
        if kind not in legend_done:
            label = {
                "cc": "Confined concrete (edge core)",
                "uc_web": "Unconfined concrete (web core)",
                "uc_cover": "Cover concrete",
            }[kind]
            legend_done.add(kind)
        ax.add_patch(
            Rectangle(
                (ymin, zmin),
                ymax - ymin,
                zmax - zmin,
                facecolor=c,
                edgecolor="none",
                alpha=a,
                label=label,
                zorder=1,
            )
        )

    ax.add_patch(Rectangle((-pa2, -pa1), 2 * pa2, 2 * pa1, fill=False, edgecolor="#444444", linewidth=1.2, zorder=3))
    ax.plot([-pa2 + CSec, pa2 - CSec], [pa1 - CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([-pa2 + CSec, pa2 - CSec], [-pa1 + CSec, -pa1 + CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([-pa2 + CSec, -pa2 + CSec], [-pa1 + CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([pa2 - CSec, pa2 - CSec], [-pa1 + CSec, pa1 - CSec], color="#666666", linewidth=0.8, linestyle="--", zorder=3)
    ax.plot([-pa2 + WCol, -pa2 + WCol], [-pa1 + CSec, pa1 - CSec], color="#D55E00", linewidth=1.0, linestyle=":", zorder=3)
    ax.plot([pa2 - WCol, pa2 - WCol], [-pa1 + CSec, pa1 - CSec], color="#D55E00", linewidth=1.0, linestyle=":", zorder=3)

    for _name, n, yI, zI, yJ, zJ, dia, kind in rebars:
        ys = _linspace(yI, yJ, n)
        zs = _linspace(zI, zJ, n)
        s = (dia * 1.6) ** 2
        label = None
        if kind not in legend_done:
            label = {"sr1": "Longitudinal bars (SR1)", "sr2": "Web bars (SR2)"}[kind]
            legend_done.add(kind)
        ax.scatter(ys, zs, s=s, c=colors[kind], edgecolors="white", linewidths=0.6, zorder=4, label=label)

    ax.set_xlabel("y (mm)")
    ax.set_ylabel("z (mm)")
    ax.set_title(f"Fiber section: W={WSec:.0f}mm, T={TSec:.0f}mm, cover={CSec:.0f}mm, WCol={WCol:.1f}mm")
    ax.grid(True, color="#DDDDDD", linewidth=0.6, alpha=0.7)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=9)

    xm = 0.06 * WSec
    zm = 0.12 * TSec
    ax.set_xlim(-pa2 - xm, pa2 + xm)
    ax.set_ylim(-pa1 - zm, pa1 + zm)

    os.makedirs(os.path.dirname(out_png_path) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_png_path, dpi=220)
    try:
        fig.savefig(os.path.splitext(out_png_path)[0] + ".svg")
    except Exception:
        pass

    if show:
        plt.show()
    else:
        plt.close(fig)


def load_edge_ratio_from_model_parameters(csv_path):
    # ModelParameters.csv is written by run_opensees_shear_wall.py
    with open(csv_path, "r", newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if str(row.get("Parameter", "")).strip() == "EdgeSizeRatio":
                return float(row["Value"])
    raise ValueError(f"EdgeSizeRatio not found in {csv_path}")


def main():
    ap = argparse.ArgumentParser(description="Plot the fiber section layout (patches + rebars).")
    ap.add_argument("--edge-ratio", type=float, default=None, help="EdgeSizeRatio (WCol/WSec).")
    ap.add_argument("--model-params", type=str, default=None, help="Path to Results/*/ModelParameters.csv")
    ap.add_argument("--out", type=str, default="Section.png", help="Output image path (png).")
    ap.add_argument("--show", action="store_true", help="Show interactive window.")
    args = ap.parse_args()

    # Keep constants consistent with run_opensees_shear_wall.py
    WSec = 1600
    TSec = 200
    CSec = 20
    dSR1 = 18
    dSR2 = 10

    if args.edge_ratio is None:
        if not args.model_params:
            ap.error("Need --edge-ratio or --model-params")
        edge_ratio = load_edge_ratio_from_model_parameters(args.model_params)
    else:
        edge_ratio = args.edge_ratio

    WCol = edge_ratio * WSec
    plot_fiber_section(args.out, WSec=WSec, TSec=TSec, CSec=CSec, WCol=WCol, dSR1=dSR1, dSR2=dSR2, show=args.show)
    print(f"[OK] WCol={WCol:.3f} mm  (EdgeSizeRatio={edge_ratio:.6f})")
    print(f"[OK] Saved: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()

