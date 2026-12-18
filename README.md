# Minesweeper AI Lab

An interactive desktop Artificial Intelligence laboratory in Python for simulating, explaining, and fairly comparing seven AI algorithms on **Minesweeper**.

## Screenshots

### Random
![Random solver](images/random.png)

### Depth-First Search
![DFS solver](images/dfs.png)

### Breadth-First Search
![BFS solver](images/bfs.png)

### Resolution
![Resolution solver](images/resolution.png)

### Greedy Best-First
![Greedy solver](images/greedy.png)

### Simulated Annealing
![Simulated Annealing solver](images/annealing.png)

### CSP Backtracking
![CSP solver](images/csp.png)

---

## 1. Installation & Execution

### Prerequisites
- Python 3.10+ (tested on Python 3.14)

### Setup
```bash
cd minesweeper_ai_lab
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### Run the Desktop Application
```bash
python main.py
```

### Run Unit Tests
```bash
pytest -v
```

---

## 2. Project Architecture

```text
minesweeper_ai_lab/
├── main.py                         # Desktop application entry point
├── requirements.txt                # Dependencies (pygame-ce, numpy, matplotlib, pytest)
├── README.md                       # Documentation & academic reference
├── game/
│   ├── cell.py                     # Internal Cell vs sanitized VisibleCell
│   ├── board.py                    # Minesweeper rules, seeding, VisibleBoardState
│   └── game_engine.py              # Step-by-step AI orchestration & telemetry
├── algorithms/
│   ├── base_solver.py              # Common BaseSolver interface & component utilities
│   ├── random_solver.py            # 1. Baseline: Random
│   ├── dfs_solver.py               # 2. Course: Depth-First Search (DFS)
│   ├── bfs_solver.py               # 3. Course: Breadth-First Search (BFS)
│   ├── resolution_solver.py        # 4. Course: Résolution par réfutation (CNF)
│   ├── greedy_solver.py            # 5. Course: Greedy Best-First Search
│   ├── simulated_annealing_solver.py # 6. Course: Simulated Annealing (Recuit simulé)
│   └── csp_solver.py               # 7. External: CSP + Constraint Propagation
├── simulation/
│   ├── metrics.py                  # SingleGameResult & AlgorithmSummary aggregation
│   ├── benchmark.py                # Reproducible multi-board BenchmarkRunner
│   └── results_manager.py          # CSV & JSON export
├── visualization/
│   └── charts.py                   # Matplotlib 2x2 dark-themed comparison charts
├── interface/
│   ├── theme.py                    # Dark research-lab UI palette & helpers
│   ├── board_view.py               # Interactive grid + AI selection highlight
│   ├── algorithm_panel.py          # 7-solver categorized selector
│   ├── statistics_panel.py         # AI Explanation Panel + live metrics + move log
│   ├── benchmark_view.py           # Multi-board experiment runner & chart viewer
│   └── dashboard.py                # Main Pygame window & event loop
└── tests/
    ├── test_board.py
    ├── test_algorithms.py
    └── test_simulation.py
```

**Fairness & Encapsulation Guarantee:**  
`MinesweeperBoard` owns the hidden mine positions, but every solver inherits from `BaseSolver` and receives **only** `VisibleBoardState` (a read-only NumPy `int8` grid of `-1` hidden, `-2` flagged, and `0..8` revealed clues).

---

## 3. Implemented AI Algorithms

| # | Algorithm | Category | Core Mechanism | Certainty |
|---|-----------|----------|----------------|-----------|
| 1 | **Random** | Baseline | Uniform random unrevealed cell | Guess only |
| 2 | **DFS** | Course | LIFO stack over partial frontier assignments with clue-consistency pruning | Certain when exhaustive; else empirical guess |
| 3 | **BFS** | Course | FIFO queue exploring partial assignments level-by-level with pruning | Certain when exhaustive; else empirical guess |
| 4 | **Resolution (Refutation)** | Course | CNF encoding of clues + Resolution by Refutation (`□` derivation) | Certain only when `□` is derived |
| 5 | **Greedy Best-First** | Course | Min-heap priority queue ordered by `h(c) = est_risk - 0.015 * info_gain` | Heuristic guess only |
| 6 | **Simulated Annealing** | Course | Metropolis acceptance `exp(-ΔE/T)` minimizing clue violations `E(s)` | Stochastic estimate only |
| 7 | **CSP (Backtracking)** | External | Unit + subset-difference constraint propagation + MRV backtracking | Certain when deduced; else min-probability guess |

---

## 4. Academic Assignment Alignment (10 Sections)

1. **Formulation du problème**: Agent rationnel partiellement observable; états visibles (`VisibleBoardState`), actions (`REVEAL`, `FLAG`), modèle de transition (révélation en cascade), objectif (révéler toutes les cases sûres).
2. **Description du problème**: Grille $R \times C$ avec $M$ mines cachées, premier coup garanti sûr, difficulté croissante (`9×9/10`, `16×16/40`, `16×30/99`).
3. **Modélisation et représentation**: Graphe biparti contraintes–variables décomposé en composantes connexes (`decompose_components`), arbre de recherche binaire (DFS/BFS/CSP), clauses CNF (Résolution).
4. **Présentation des algorithmes choisis**: Les 5 algorithmes du cours + Random (baseline) + CSP (référence externe).
5. **Architecture globale**: Séparation stricte `game/` ↔ `algorithms/` ↔ `simulation/` ↔ `interface/` ↔ `visualization/`.
6. **Implémentation et simulation**: Mode *Live Solver Lab* (pas-à-pas ou continu) + Mode *Benchmark* multi-grilles à graines reproductibles.
7. **Optimisation et comparaison**: Décomposition en composantes connexes, élagage précoce (`is_partial_consistent`), propagation de sous-ensembles (CSP).
8. **Présentation des résultats**: Tableaux comparatifs, graphiques Matplotlib 2×2, exports CSV/JSON dans `results/`.
9. **Interprétation des résultats**: Compromis exactitude vs temps de calcul (CSP/DFS/BFS/Résolution vs Greedy/Recuit simulé/Random).
10. **Discussion et perspectives**: Limites combinatoires sur grandes composantes frontières (d'où le budget `max_states_per_component`), probabilités exactes globales sur les mines restantes, apprentissage par renforcement.

---

## 5. Known Limitations
- **Large connected frontiers**: On `Hard (16×30, 99 mines)`, a single connected frontier component can occasionally exceed 15–20 variables; DFS/BFS/CSP enforce a per-component state budget (`max_states_per_component`) and fall back to a clearly labeled guess if truncated.
- **Ambiguous configurations (50/50 guesses)**: Minesweeper is NP-complete in general and contains unavoidable guessing situations where no logical algorithm can guarantee a safe move.
