*This project has been created as part of the 42 curriculum by dqureshi.*

# Fly-in
Drone navigation and scheduling project from 42.



## Description
Fly-in routes a fleet of drones from a start hub to an end hub through a network of connected hubs, in as few
turns as possible. The network is read from a map file, which defines:
- the number of drones,
- the hubs (zones), each with coordinates, a colour, a zone type and a maximum number of drones,
- the connections between hubs, each with a maximum number of drones that can use it at the same time.

Zones can be `normal` (1 turn to enter), `restricted` (2 turns to enter), `priority` (preferred when routing)
or `blocked` (cannot be entered). The start and end hubs can hold any number of drones.

The program works in four steps:
1. **Parsing**: reads and validates the map file, reporting the line of any error.
2. **Pathfinding**: finds every path from the start hub to the end hub and ranks them.
3. **Scheduling**: gives each drone a path and the turn on which each of its flights departs, without breaking
   any hub or connection capacity limits.
4. **Rendering**: prints the drones' movements turn by turn in colour, followed by optional statistics.



## Instructions

### Setting up
- Create and activate a virtual env. It must be called `.venv`, since `make install` checks for it:
    - Mac/Linux: `python3 -m venv .venv && source .venv/bin/activate`
    - Windows: `python -m venv .venv && .venv\Scripts\activate`
- Run `make install` to install the dependencies (pydantic, flake8 and mypy).

You'll now be ready to run the program!

### Running the program
- `make run` runs the default map (`maps/easy/01_linear_path.txt`) with `--show-stats` arg.
- `make run MAP=maps/hard/02_capacity_hell.txt ARGS="--tranquil"` runs another map with other arg options.
- `make runall` runs all maps at once.
- Or run it directly: `python3 fly_in.py --map <map_file> [--show-stats] [--tranquil]`

| Option | Description |
|---|---|
| `--map <file>` | The map file to simulate (required). |
| `--show-stats` | Prints the number of drones, the number of turns, the average arrival turn and the total cost once every drone has arrived. |
| `--tranquil` | Only displays the drone movements, without the number of drones in each hub and connection. |

### Other commands
- `make lint`: runs flake8 and mypy.
- `make lint-strict`: runs flake8 and mypy in strict mode.
- `make debug`: runs the program with the Python debugger (pdb).
- `make clean`: removes caches and the virtual env.



## Algorithm and implementation

### Pathfinding
The `Pathfinder` uses a depth-first search to find every path from the start hub to the end hub. A path never
visits the same hub twice and never enters a blocked hub. For each path it records:
- its turn cost (1 turn per hub, 2 for a restricted hub),
- the number of priority hubs it goes through,
- its parallelism: the smallest hub or connection capacity along it, i.e. how many drones can fly it side by side.

The paths are then sorted cheapest first. Between paths of the same cost, the one with more priority hubs comes
first, and any remaining ties are broken by turn cost and then by parallelism.

### Scheduling
The `BacktrackingScheduler` plans the drones one at a time, in order. It keeps two reservation tables: how many
drones are in each hub at the end of each turn, and how many drones depart along each restricted connection on each turn.
Each drone is planned against what earlier drones have reserved, so it can never break a capacity limit.

From its current hub, on its current turn, a drone tries in order:
1. **Fly**: take the next link of the best path that matches the hubs it has visited so far, if the connection
   and the destination hub have room. Paths that cost more than the cheapest matching path are not tried, so a
   drone waits rather than take a slower route.
2. **Wait**: stay in its current hub for one turn, if the hub has capacity.
3. **Backtrack**: if neither works, go back and change an earlier decision (e.g. wait one turn earlier, or take
   another branch at a junction).

Nothing is reserved until the drone's whole plan reaches the end hub, so a failed attempt never has to be undone.
To keep the search fast, every state that has failed is remembered and never tried again,
and a drone gives up on a branch once it passes a maximum turn (the last reserved turn plus the longest path).
The links a drone can take from each position on each path are cached with `functools.lru_cache`, since they never
change and are looked up every time a state is tried. This significantly speeds up the scheduler for bigger maps.
Since a drone can always wait in the start hub until everything is free, a valid plan always exists.

### Simulation
The `Renderer` replays the schedules turn by turn, printing each drone that moves and keeping count of the drones
in each hub and connection.

### Design decisions
- **Connection capacity** (`max_link_capacity`) is counted on the turn a drone departs along a connection.
  A drone flying into a restricted hub is in transit on its first turn and enters the hub on its second,
  so another drone may start along the same connection on that second turn. The subject does not clearly say
  whether the arrival turn still counts as being on the connection. Counting only the departure turn
  matches how hub capacity is counted (drones in a hub at the end of each turn) and lets a restricted
  connection start a new drone every turn instead of every other turn.
- **Priority hubs** are treated as a preference, not a strict rule. The subject says they "should be prioritized in
  pathfinding", which does not necessarily mean we have to fill priority hubs before using another route. Paths are compared by (cost, number of priority zones): the cheapest path is always picked first, and priority only decides between paths that cost the same, preferring the one with more priority zones. This ensures drones don't take a slower route, since the score is the total number of turns.
- **Drone by drone scheduling** rather than turn by turn: planning one drone at a time against reservation
  tables keeps each decision simple, and backtracking fixes the cases where a greedy choice would get stuck.

### Performance
Every provided map meets its target, and the challenger map beats the 45-turn reference record.

| Map | Drones | Turns | Target |
|---|---|---|---|
| Easy 1: Linear path | 2 | 4 | ≤ 6 |
| Easy 2: Simple fork | 4 | 4 | ≤ 8 |
| Easy 3: Basic capacity | 4 | 4 | ≤ 6 |
| Medium 1: Dead end trap | 5 | 8 | ≤ 12 |
| Medium 2: Circular loop | 6 | 10 | ≤ 15 |
| Medium 3: Priority puzzle | 5 | 8 | ≤ 12 |
| Hard 1: Maze nightmare | 8 | 13 | ≤ 30 |
| Hard 2: Capacity hell | 12 | 16 | ≤ 35 |
| Hard 3: Ultimate challenge | 15 | 26 | ≤ 45 |
| Challenger: The Impossible Dream | 25 | 43 | record: 43 |



## Visual representation
The simulation is shown in the terminal using ANSI colour codes.
- Each movement is printed in the colour of the hub the drone is heading to. This makes it easy to follow a drone through the network and to spot which part of the map is busy.
- `D<id>-<hub>` means drone `<id>` entered `<hub>` this turn.
- `D<id>-<from>-<to>` means the drone is in transit along the connection to a restricted hub, which takes two turns.
- The line under the movements shows how many drones are in each hub and connection (empty ones are hidden), and
  how many drones have arrived so far. This can be hidden with the `--tranquil` argument.
- The `rainbow` colour colours each letter differently. Colours that are not recognised are printed in the
  terminal's default colour.



## Example
Input (`maps/easy/02_simple_fork.txt`):
```
# Easy Level 2: Simple fork with two paths
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

Output of `python3 fly_in.py --map maps/easy/02_simple_fork.txt --show-stats` (shown without colours):
```
Turn 1:
  D1-junction  D2-junction
  start=2  junction=2  |  arrived=0/4

Turn 2:
  D1-path_a  D2-path_b  D3-junction  D4-junction
  junction=2  path_a=1  path_b=1  |  arrived=0/4

Turn 3:
  D1-goal  D2-goal  D3-path_a  D4-path_b
  path_a=1  path_b=1  |  arrived=2/4

Turn 4:
  D3-goal  D4-goal
  |  arrived=4/4

Stats: drones=4 turns=4 average_arrival=3.5 total_cost=12
```

A drone flying to a restricted hub shows the connection while in transit (from the challenger map):
```
Turn 5:
  D1-micro_gate1-overflow_hell1  D2-micro_gate1  D3-maze_trap_a2  D4-maze_trap_a1  D5-gate_hell1
  start=20  gate_hell1=1  maze_trap_a1=1  maze_trap_a2=1  micro_gate1=1  micro_gate1-overflow_hell1=1  |  arrived=0/25
```



## Limitations
- The colour in the map file cannot be a hex string (e.g. #ffffff).
- The scheduler uses a greedy algorithm, which does not always guarantee the quickest simulation.



## Resources
- [D. Silver, Cooperative Pathfinding](https://davidstarsilver.wordpress.com/wp-content/uploads/2025/05/aiide-05.pdf): introduces reservation tables for planning agents one at a
  time.
- **asmolna**: Helped me understand any ambiguities in the subject and gave me some ideas on how to get started with the project (pathfinding -> scheduling -> simulation was super useful!). Merci beaucoup!
- **aachouri**: I evaluated his project, which gave me lots of inspiration, especially in how args were handled and saving me a ton of time with rendering with the terminal instead of using Pygame, Cursor or MiniLibX.




## AI usage
- Used Claude CLI to add important notes and details to the README, so I wouldn't forget as they came up.
- Used Claude CLI to help simplify the backtracking scheduler algorithm.
- Used Claude CLI to fill in the terminal colour codes.
- Used Github Copilot to ensure parsing covers most edge-cases.
- Used Github Copilot to add Docstrings to classes and methods.
