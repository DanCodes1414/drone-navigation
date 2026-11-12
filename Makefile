NAME = fly_in.py
MAP ?= maps/easy/01_linear_path.txt
ARGS ?= --show-stats
VENV_FOLDER = .venv


install: check-venv check-pip
	python3 -m pip install -U flake8 mypy && \
	python3 -m pip install -r requirements.txt

check-venv:
	@command -v python3 >/dev/null || { echo "Error: Python 3 is not installed."; exit 1; }
	@ [ -d "$(VENV_FOLDER)" ] || { echo "Error: Virtual environment not found."; exit 1; }

check-pip:
	@command -v pip >/dev/null || { echo "Error: pip is not installed."; exit 1; }

run:
	python3 $(NAME) --map=$(MAP) $(ARGS)

debug:
	python3 -m pdb $(NAME) --map=$(MAP) $(ARGS)

runall:
	python3 $(NAME) --map=maps/easy/01_linear_path.txt $(ARGS)
	python3 $(NAME) --map=maps/easy/02_simple_fork.txt $(ARGS)
	python3 $(NAME) --map=maps/easy/03_basic_capacity.txt $(ARGS)
	python3 $(NAME) --map=maps/medium/01_dead_end_trap.txt $(ARGS)
	python3 $(NAME) --map=maps/medium/02_circular_loop.txt $(ARGS)
	python3 $(NAME) --map=maps/medium/03_priority_puzzle.txt $(ARGS)
	python3 $(NAME) --map=maps/hard/01_maze_nightmare.txt $(ARGS)
	python3 $(NAME) --map=maps/hard/02_capacity_hell.txt $(ARGS)
	python3 $(NAME) --map=maps/hard/03_ultimate_challenge.txt $(ARGS)
	python3 $(NAME) --map=maps/challenger/01_the_impossible_dream.txt $(ARGS)

lint:
	flake8
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8
	mypy . --strict

clean:
	rm -rf __pycache__ .mypy_cache venv .venv */__pycache__ */.mypy_cache result_*.txt

.PHONY: install run runall debug lint lint-strict clean check-pip check-venv
