from graph import Graph
from pathfinder import Pathfinder
from drone import Drone
from models import Connection, ZoneType

class Simulation:
    def __init__(self, graph: Graph, pathfinder: Pathfinder,
                 nb_drones: int) -> None:
    
        self.graph = graph
        self.pathfinder = pathfinder
        self.nb_drones = nb_drones
        self.path = pathfinder.find_paths(nb_drones)
        self.drones: list[Drone] = []  # The list will have the drone with its id and path
        self.zone_occupancy: dict[str, int] = {}  # zone name and nb of drones there
        self.to_reserved: dict[str, int] = {}  # 
        self.link_usage: dict[str, int] = {} # connection name and nb of drones using it in this turn
        for zone_name in graph.zones:
            self.zone_occupancy[zone_name] = 0
            self.to_reserved[zone_name] = 0
        self.zone_occupancy[graph.start_hub] = nb_drones

    def find_connection(self, zone_a: str, zone_b: str) ->Connection:
        for neighbor, connection in self.graph.neighbors[zone_a]:
            if neighbor == zone_b:
                return connection
        raise ValueError(f"no connection between '{zone_a}' and '{zone_b}'")

    def connection_name(self, connection: Connection) -> str:
        return connection.path_a + "-" + connection.path_b

        