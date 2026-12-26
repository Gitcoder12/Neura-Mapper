"""3D matplotlib visualizer for simulated Neura-Mapper voxel routes."""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from neuro_router import NeuroMapper
from pathfinder import AStarRouter
from routing_core import Coordinate


class _ZoneMap(Protocol):
    @property
    def grid_size(self) -> Coordinate: ...

    @property
    def zones(self) -> Mapping[Coordinate, int]: ...


def plot_3d_path(
    mapper: _ZoneMap,
    path: Sequence[Coordinate] | None,
    start: Coordinate,
    end: Coordinate,
    *,
    show: bool = True,
    save_path: str | Path | None = None,
) -> tuple[Figure, Any]:
    """Plot classified 3D zones and an optional path; simulation visualization only."""
    fig = plt.figure(figsize=(10, 8))
    ax: Any = fig.add_subplot(111, projection="3d")

    # Separate explicitly recorded zones by classification
    safe_zones: list[Coordinate] = []
    warning_zones: list[Coordinate] = []
    critical_zones: list[Coordinate] = []
    for coord, zone in mapper.zones.items():
        if zone == 0:
            safe_zones.append(coord)
        elif zone == 1:
            warning_zones.append(coord)
        elif zone == 2:
            critical_zones.append(coord)

    # Plot zones
    if safe_zones:
        sx, sy, sz = zip(*safe_zones, strict=True)
        ax.scatter(sx, sy, sz, c="green", alpha=0.1, label="Safe Zone")
    if warning_zones:
        wx, wy, wz = zip(*warning_zones, strict=True)
        ax.scatter(
            wx,
            wy,
            wz,
            c="orange",
            marker="^",
            s=80,
            alpha=0.6,
            label="Warning Zone (High Risk)",
        )
    if critical_zones:
        cx, cy, cz = zip(*critical_zones, strict=True)
        ax.scatter(
            cx,
            cy,
            cz,
            c="red",
            marker="s",
            s=100,
            alpha=0.8,
            label="Blocked Zone (No-Go)",
        )

    # Plot start and end markers
    ax.scatter(*start, c="blue", marker="o", s=150, label="Start (Entry)")
    ax.scatter(*end, c="purple", marker="*", s=250, label="End (Target)")

    # Plot path if available
    if path:
        px, py, pz = zip(*path, strict=True)
        ax.plot(px, py, pz, c="black", linewidth=3, label="Optimized Path")
        title = "Neura-Mapper: 3D Voxel Route (Simulation Only)"
    else:
        title = "Neura-Mapper: No Valid Route Found (Simulation Only)"

    gx, gy, gz = mapper.grid_size
    ax.set_xlim(-0.5, 0.5) if gx == 1 else ax.set_xlim(0, gx - 1)
    ax.set_ylim(-0.5, 0.5) if gy == 1 else ax.set_ylim(0, gy - 1)
    ax.set_zlim(-0.5, 0.5) if gz == 1 else ax.set_zlim(0, gz - 1)

    ax.set_xlabel("X Axis")
    ax.set_ylabel("Y Axis")
    ax.set_zlabel("Z Axis")
    ax.set_title(title)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0))
    fig.subplots_adjust(right=0.75)

    if save_path is not None:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    return fig, ax


def _build_demo_map(algorithm: str) -> tuple[NeuroMapper | AStarRouter, Coordinate, Coordinate]:
    router: NeuroMapper | AStarRouter = (
        AStarRouter(grid_size=(10, 10, 10))
        if algorithm == "astar"
        else NeuroMapper(grid_size=(10, 10, 10))
    )

    # Synthetic 3D obstacle cube (blocked zone = 2)
    for x in range(4, 7):
        for y in range(4, 7):
            for z in range(4, 7):
                router.classify_region((x, y, z), 2)

    # Synthetic high-cost buffer plane below the obstacle (warning zone = 1)
    for x in range(3, 8):
        for y in range(3, 8):
            router.classify_region((x, y, 3), 1)

    return router, (0, 0, 0), (9, 9, 9)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Visualize a simulated 3D voxel route (non-clinical)."
    )
    parser.add_argument(
        "--algorithm",
        choices=("dijkstra", "astar"),
        default="dijkstra",
        help="Routing algorithm to run on the synthetic demo grid.",
    )
    parser.add_argument(
        "--save",
        type=Path,
        default=None,
        help="Optional output image path (e.g. route.png).",
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Do not open an interactive matplotlib window (useful headless).",
    )
    args = parser.parse_args(argv)

    router, start, end = _build_demo_map(args.algorithm)
    path = (
        router.find_path(start, end)
        if isinstance(router, AStarRouter)
        else router.find_safest_path(start, end)
    )

    if path:
        moves = len(path) - 1
        print(
            f"Route found: {moves} moves ({len(path)} waypoints), "
            f"cost={router.last_search_stats['path_cost']}, "
            f"expanded={router.last_search_stats['expanded']}"
        )
    else:
        print("No valid route found for this simulated map.")
    print("Simulation only; not validated for clinical or physical use.")

    fig, _ = plot_3d_path(
        router,
        path,
        start,
        end,
        show=not args.no_show,
        save_path=args.save,
    )
    if args.no_show:
        plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
