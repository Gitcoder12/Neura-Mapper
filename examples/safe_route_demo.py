"""Runnable use case: risk-aware route through a simulated 3D grid."""
from neuro_router import NeuroMapper

def main():
    mapper = NeuroMapper((12, 10, 6), warning_cost=8)
    for y in range(10):
        if y != 7:
            mapper.classify_region((5, y, 2), 2)
    for x in range(2, 5):
        mapper.classify_region((x, 4, 2), 1)
    start, goal = (0, 0, 2), (11, 9, 2)
    path = mapper.find_safest_path(start, goal)
    if path is None:
        print("No safe route exists for this simulated map.")
        return
    print(f"Route found: {len(path) - 1} moves")
    print(f"Path: {path}")
    print(f"Search statistics: {mapper.last_search_stats}")
    print("Simulation only; not validated for clinical or physical use.")

if __name__ == "__main__":
    main()
