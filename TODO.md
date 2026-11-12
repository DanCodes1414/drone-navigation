# TODO List

## General
- [x] Flake8 passing?
- [x] `mypy --strict .` passing?
- [x] Runtime errors handled?
- [x] Docstrings included?
- [x] .gitignore included?
- [x] Use venv/pyenv for dependency isolation 
- [x] `fly_in.py` as main project file


## Makefile
- [x] **install**: Install dependencies with pip
- [x] **run**: Execute the main script
- [x] **debug**: Run while debugging
- [x] **clean**: Remove temporary files (__pycache__, .mypy_cache)
- [x] **lint**: `flake8 .` and `mypy . --warn-return-any
--warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs
--check-untyped-defs`
- [x] **lint-strict**: `flake8 .` and `mypy --strict .


## Routing algorithm
- [x] Pathfinder
- [x] Assign a path to each drone
- [x] Schedule each drones path
- [x] Run the simulation with stats counted


## Parsing
- [x] First line is the `nb_drones` value. Must be 1 or greater.
- [x] One start_hub and one end_hub.
- [x] Each zone has a unique name and valid integer coordinates.
- [x] Zone names can have any alphanumeric characters except dashes and spaces.
- [x] Connections must link only previously defined zones.
- [x] No duplicate connections (connections are bi-directional).
- [x] Zone types must be one of: normal, blocked, restricted, priority.
- [x] Capacity values (max_drones for zones, max_link_capacity for connections) must be positive integers.
- [x] max_drones capacity is ignored on the start_hub and end_hub zones.
- [x] Any parsing error must stop the program and return a clear error message indicating the line and cause.


## Visualisation (Terminal)
- [x] Print stats when flag is present
- [x] Print drone movements for each turn
- [x] Print in the correct colour


## README
- [x] Include intra name at the top
- [x] Add Description, Instructions, and Resources
- [x] Detailed description of the algorithm and implementation strategy
- [x] Visual representation features and how they enhance the user experience.
