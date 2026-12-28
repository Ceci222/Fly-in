from graph import Graph
from pathfinder import Pathfinder
from drone import Drone
from models import Connection, ZoneType, Colors

# Terminal codes (ANSI) for each map color: the text after the code
# is printed in that color
COLOR_CODES: dict[Colors, str] = {
    Colors.BLACK: "\033[38;5;240m",  # dark gray, so it shows on black
    Colors.BLUE: "\033[38;5;33m",
    Colors.BROWN: "\033[38;5;130m",
    Colors.CRIMSON: "\033[38;5;161m",
    Colors.CYAN: "\033[38;5;51m",
    Colors.DARKRED: "\033[38;5;124m",
    Colors.GOLD: "\033[38;5;220m",
    Colors.GREEN: "\033[38;5;34m",
    Colors.LIME: "\033[38;5;118m",
    Colors.MAGENTA: "\033[38;5;201m",
    Colors.MAROON: "\033[38;5;125m",
    Colors.ORANGE: "\033[38;5;208m",
    Colors.PURPLE: "\033[38;5;93m",
    Colors.RAINBOW: "\033[38;5;213m",  # pink, one color for the rainbow
    Colors.RED: "\033[38;5;196m",
    Colors.VIOLET: "\033[38;5;177m",
    Colors.YELLOW: "\033[38;5;226m",
    Colors.GRAY: "\033[38;5;250m",
}
RESET_COLOR = "\033[0m"  # back to the normal terminal color

class Simulation:
    def __init__(self, graph: Graph, pathfinder: Pathfinder,
                 nb_drones: int, visual: bool) -> None:
    
        self.graph = graph
        self.pathfinder = pathfinder
        self.nb_drones = nb_drones
        self.visual = visual  # True if the user uses flag: --visual
        self.paths = pathfinder.find_paths(nb_drones)
        self.drones: list[Drone] = []  # The list will have the drone with its id and path
        self.zone_occupancy: dict[str, int] = {}  # zone name and nb of drones there
        self.used_zone_capacity: dict[str, int] = {}  # 
        self.link_usage: dict[str, int] = {} # connection name and nb of drones using it in this turn
        for zone_name in graph.zones:
            self.zone_occupancy[zone_name] = 0
            self.used_zone_capacity[zone_name] = 0
        self.zone_occupancy[graph.start_hub] = nb_drones

    def find_connection(self, zone_a: str, zone_b: str) -> Connection:
        for neighbor, connection in self.graph.neighbors[zone_a]:
            if neighbor == zone_b:
                return connection
        raise ValueError(f"no connection between '{zone_a}' and '{zone_b}'")

    def set_connection_name(self, connection: Connection) -> str:
        return connection.path_a + "-" + connection.path_b

    def find_path_narrowest_width(self, path: list[str]) -> int:
        narrowest_width = self.nb_drones
        for zone in path[1:-1]:
            max_drones = self.graph.zones[zone].max_drones
            if max_drones != None and max_drones < narrowest_width:
                narrowest_width = max_drones
        
        for zn_index in range(len(path) - 1):
            current_connection = self.find_connection(path[zn_index] , path[zn_index + 1])
            if current_connection.max_link_capacity < narrowest_width:
                narrowest_width = current_connection.max_link_capacity
        return narrowest_width

    def assign_paths_to_drones(self) -> None:
        turn_cost_per_path: list[int] = []
        narrowest_value_per_path: list[int] = []
        assigned_drones_per_path: list[int] = []
        for path in self.paths:
            turn_cost, _ = self.pathfinder.calculate_path_costs(path)
            turn_cost_per_path.append(turn_cost)  # 
            narrowest_value_per_path.append(self.find_path_narrowest_width(path))
            assigned_drones_per_path.append(0)  # to reserve a spot for each value

        for drone_id in range(1, self.nb_drones + 1):  # for each drone 
            for index in range(len(self.paths)): # check every path, to calculate and then move on
                current_waiting_turns =  (assigned_drones_per_path[index]  # calculate how much to wait based on th nb_drones on this path / the narrowest point
                                  // narrowest_value_per_path[index])
                current_turns_till_arrival = current_waiting_turns + turn_cost_per_path[index]
                if index == 0:
                    fastest_path_index = index
                    arrival_in_x_turns = current_turns_till_arrival
                elif current_turns_till_arrival < arrival_in_x_turns:
                    fastest_path_index = index
                    arrival_in_x_turns = current_turns_till_arrival
            drone = Drone(drone_id, self.paths[fastest_path_index])
            self.drones.append(drone)
            assigned_drones_per_path[fastest_path_index] += 1
                    
    def has_room(self, zone_name: str) -> bool:
        zone_max_capacity = self.graph.zones[zone_name].max_drones
        zone_usage = self.zone_occupancy[zone_name] + self.used_zone_capacity[zone_name]

        if zone_max_capacity == None:
            return True
        elif zone_usage >= zone_max_capacity:
            return False
        else:
            return True
    
    def use_link_count(self, connection_name: str) -> None:
        if connection_name in self.link_usage:
            self.link_usage[connection_name] = self.link_usage[connection_name] + 1
        else:
            self.link_usage[connection_name] = 1
        
    def link_is_free(self, connection_name: str, max_link_capacity: int) -> bool:
        if connection_name in self.link_usage:
            if self.link_usage[connection_name] < max_link_capacity:
                return True
            else:
                return False
        else:
            return True

    def try_move(self, drone: Drone) -> str| None:
        current = Drone.find_current_zone(drone)
        target_zone = Drone.find_next_zone(drone)
        connection = self.find_connection(current, target_zone)
        connection_name = self.set_connection_name(connection)
        capacity = connection.max_link_capacity

        if drone.on_link_to_restricted_zone == True:
            self.use_link_count(connection_name)
            self.used_zone_capacity[target_zone] = self.used_zone_capacity[target_zone] - 1
            self.zone_occupancy[target_zone] = self.zone_occupancy[target_zone] + 1
            Drone.land_on_restricted_zone(drone)
            return f"D{drone.drone_id}-{self.color_zone_name(target_zone)}"
        
        if not self.link_is_free(connection_name, capacity):
            return None
        if not self.has_room(target_zone):
            return None
        
        self.use_link_count(connection_name)
        self.zone_occupancy[current] = self.zone_occupancy[current] - 1  # drone will leave this zone this turn
        zone_type = self.graph.zones[target_zone].zone_type

        if zone_type is ZoneType.RESTRICTED:
            self.used_zone_capacity[target_zone] = self.used_zone_capacity[target_zone] + 1 # As the drone moves, space is no longer empty
            Drone.move_to_restricted_link(drone)
            return f"D{drone.drone_id}-{connection_name}"
        
        self.zone_occupancy[target_zone] = self.zone_occupancy[target_zone] + 1 # As the drone moves, space is no longer empty
        Drone.move_to_next_zone(drone)
        return f"D{drone.drone_id}-{self.color_zone_name(target_zone)}"
    
    def color_zone_name(self, zone_name: str) -> str:
        if self.visual is False:
            return zone_name  # without --visual, no colors
        zone_color = self.graph.zones[zone_name].color
        if zone_color is None:
            return zone_name
        color_code = COLOR_CODES[zone_color]
        return color_code + zone_name + RESET_COLOR
    
    def build_zone_state_line(self) -> str:
        zone_states: list[str] = []
        for zone_name in self.graph.zones:
            drones_in_zone = self.zone_occupancy[zone_name]
            if drones_in_zone > 0:
                max_drones = self.graph.zones[zone_name].max_drones
                painted_name = self.color_zone_name(zone_name)
                if max_drones is None:
                    zone_text = f"{painted_name} {drones_in_zone}"
                else:
                    zone_text = f"{painted_name} {drones_in_zone}/{max_drones}"
                zone_states.append(zone_text)
        return "  ".join(zone_states)
    
    def move_all_drones(self) -> int:  #nbr of turns the simulation took
        self.assign_paths_to_drones()
        turn = 0  # keeps track of turns it takes for the entire float to get to end zone
        while len(self.drones) > 0:
            turn += 1  # 1 turn one move 
            moves: list[str]= []  #  keeps track of the moves the drones make in each turn
            self.link_usage = {}  # keeps track of how many drones use a connection in each turn so link_is_free knows if there are more
            # starts empty in each turn since the capacity of a connection depends of the turn and use_link_count fills it up
            waiting_drones: list[Drone] = []
            for drone in self.drones:
                if drone.on_link_to_restricted_zone == True:
                    moving_drone = self.try_move(drone)
                    if moving_drone is not None:
                        moves.append(moving_drone) 
                else:
                    waiting_drones.append(drone)
            waiting_drones.sort(key=Drone.count_zone_left)  # organizes based on zones left till end, from min to max
            for drone in waiting_drones:
                moving_drone = self.try_move(drone)
                if moving_drone is not None:
                    moves.append(moving_drone) 
            if len(moves) == 0:
                raise ValueError(f"turn {turn}: no drone can move")

            drones_still_flying: list[Drone] = []
            for drone in self.drones:
                if Drone.has_arrived(drone) == False:
                    drones_still_flying.append(drone)

            self.drones = drones_still_flying
            if self.visual is True:
                print(f"turn: {turn}")
            print(" ".join(moves))
            if self.visual is True:
                print(self.build_zone_state_line())
        return turn