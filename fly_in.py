import argparse
from typing import Any
from pathfinder import Pathfinder
from backtracking_scheduler import BacktrackingScheduler
from parsing import MapParser
from renderer import Renderer
from parsing_errors import ParsingError
from errors import SchedulingError
from models.map import Map
from models.schedule import DroneSchedule


def parse_args() -> Any:
    parser = argparse.ArgumentParser(description='Drone navigation simulation.')
    parser.add_argument('--map', type=str, required=True, help='map txt file path')
    parser.add_argument('--show-stats', action='store_true', help='display statistics')
    parser.add_argument('--tranquil', action='store_true', help='Only display the drone movements')
    return parser.parse_args()


def main() -> None:
    """Parse the map file and print the result."""
    args = parse_args()
    map: Map
    try:
        map = MapParser().parse(args.map)
    except ParsingError as pe:
        print(f"Error parsing map file: {pe}")
        exit(1)
    except Exception as ex:
        print(f"Unexpected error: {ex}")
        exit(1)

    drone_schedules: list[DroneSchedule]
    try:
        pathfinder = Pathfinder(map)
        paths = pathfinder.find_paths()
        if not paths:
            print("Pathfinding error: No path from the start hub to the end hub could be found.")
            exit(1)

        scheduler = BacktrackingScheduler(map=map, paths=paths)
        drone_schedules = scheduler.assign_drone_schedule()
    except SchedulingError as se:
        print(f"Scheduling error: {se}")
        exit(1)
    except Exception as ex:
        print(f"Unexpected error: {ex}")
        exit(1)

    try:
        renderer = Renderer(map=map, drone_schedules=drone_schedules)
        renderer.display_simulation(tranquil=args.tranquil, show_stats=args.show_stats)
    except Exception as ex:
        print(f"Unexpected error: {ex}")
        exit(1)


if __name__ == "__main__":
    main()
