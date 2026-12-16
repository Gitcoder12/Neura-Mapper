# Neura-Mapper
3D grid-based spatial pathfinding simulation prototype for research exploration. 


---

## AI-mai## Safety and validation status — 2026-12-16

- This repository is a grid/pathfinding prototype, not clinical software or a medical device.
- It has not been clinically validated, tested with patients, or validated on physical surgical/robotic systems.
- Both public pathfinding wrappers delegate to the shared `GridRouter3D` core; regression tests cover coordinate bounds, classification values, blocked voxels, warning costs, and optimal path cost.
- The current automated coverage is simulation-level only. Use only synthetic test grids; do not use it for diagnosis, surgical planning, or patient-care decisions.

es Used
- Finding a low-cost path through a 3D anatomical grid
- Routing around regions marked as obstacles
- Comparing alternative paths in a simulated surgical-planning environment

---

## Repository navigation

[Alphabetical file index](FILE_INDEX.md)
