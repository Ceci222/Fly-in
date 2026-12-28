from parser import MapParser
import sys
from graph import Graph
from pathfinder import Pathfinder
from simulation import Simulation


def main() -> None:
    visual = False
    if len(sys.argv) == 3 and sys.argv[2] == "--visual":
        visual = True
    elif len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file> [--visual]")
        sys.exit(1)
    try:
        map = MapParser(sys.argv[1])
        """
        python3 main.py maps/easy/02_simple_fork.txt
        sys.argv = ["main.py", "maps/easy/02_simple_fork.txt"]
                      [0]                [1]
        """
        map.parse()
        graph = Graph(map.zones, map.connections,
                      map.start_hub_name, map.end_hub_name)
        pathfinder = Pathfinder(graph)
        simulation = Simulation(graph, pathfinder, map.nb_drones, visual)
        simulation.move_all_drones()
    except ValueError as e:
        print(f"{e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("Program has been interrupted by user")
        sys.exit(1)
    except BrokenPipeError:
        sys.exit(1)


if __name__ == "__main__":
    main()
