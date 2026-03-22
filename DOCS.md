# Крестики-Нолики 3D — Project Documentation

**Version:** 1.0
**Language:** Python 3.8+
**UI Toolkit:** tkinter (stdlib)
**File:** `tictactoe.py`

---

## Table of Contents

1. [Project Specification](#1-project-specification)
2. [Architecture & Design](#2-architecture--design)
3. [Implementation Plan](#3-implementation-plan)
4. [Test Plan](#4-test-plan)
5. [Known Limitations & Future Work](#5-known-limitations--future-work)

---

## 1. Project Specification

### 1.1 Overview

A single-player Tic-Tac-Toe game rendered in true 3D perspective using only Python's standard library (`tkinter`, `math`). The player competes against a perfect AI opponent. The 3D board can be freely rotated by mouse drag.

### 1.2 Functional Requirements

| ID   | Requirement |
|------|-------------|
| FR-1 | The game board is a 3×3 grid of raised cuboid cells rendered in 3D perspective. |
| FR-2 | The human player is always X and moves first. |
| FR-3 | The AI player is O and plays optimally using the Minimax algorithm. |
| FR-4 | The player makes a move by clicking on a visible empty cell top face. |
| FR-5 | The board can be rotated freely by clicking and dragging the mouse. |
| FR-6 | Elevation is clamped to ±85° to prevent the board from flipping upside-down. |
| FR-7 | After a win, the three winning cells are highlighted in gold. |
| FR-8 | After the game ends (win or draw), a dialog box announces the result. |
| FR-9 | A "New Game" button resets the board state while preserving the current view angle. |
| FR-10 | The status label reflects the current game state at all times. |

### 1.3 Non-Functional Requirements

| ID    | Requirement |
|-------|-------------|
| NFR-1 | No third-party libraries. Only `tkinter` and `math` from the standard library. |
| NFR-2 | Window is fixed-size (non-resizable) for consistent rendering. |
| NFR-3 | The AI must respond within 400 ms on any modern hardware (minimax search space ≤ 9! = 362 880 nodes). |
| NFR-4 | The renderer must not leave visual artifacts between redraws. |
| NFR-5 | Drag and click are distinguishable: a drag of ≤ 2 px in both axes is treated as a click. |

### 1.4 Coordinate System

```
        Y (up)
        │
        │
        └──── X (right)
       /
      Z (toward camera)
```

- The board lies in the **XZ plane** (Y = ±H).
- Camera is at **−FOV** on the Z axis, looking toward +Z.
- World units are pixel-scale: `S = 50` (cell half-size), `SP = 110` (cell spacing).
- Cell index layout (row-major, 0-based):

```
  0 │ 1 │ 2
 ───┼───┼───
  3 │ 4 │ 5
 ───┼───┼───
  6 │ 7 │ 8
```

### 1.5 Rendering Pipeline

```
World space  ──rot_Y(azimuth)──▶  ──rot_X(elevation)──▶  Camera space
     │                                                          │
     └─ outward face normals also rotated for back-face culling ┘
                                                                │
                                              perspective divide (FOV/d)
                                                                │
                                                         Screen space (px)
```

---

## 2. Architecture & Design

### 2.1 Module Structure

```
tictactoe.py
├── Module-level helpers
│   ├── _normalize(v)        – vector normalisation
│   ├── _dot(a, b)           – dot product
│   ├── _shade(base, i)      – scale hex colour by intensity
│   └── _lighten(c, a)       – add brightness to hex colour
│
├── Module-level constants
│   ├── Colour palette       – BG, X_CLR, O_CLR, WIN_CLR, …
│   ├── Geometry             – S, H, SP
│   ├── LIGHT_DIR            – normalised world-space light vector
│   └── CELL_FACES           – face definitions (indices, normal, colour, id)
│
└── class TicTacToe3D
    ├── State
    │   ├── board[9]         – "" | "X" | "O"
    │   ├── current_player   – "X" | "O"
    │   ├── game_over        – bool
    │   ├── winning_set      – set of 3 winning indices
    │   ├── azimuth          – Y-rotation angle (radians)
    │   └── elevation        – X-rotation angle (radians, negative = above)
    │
    ├── UI layer
    │   └── _build_ui()
    │
    ├── 3-D math layer
    │   ├── _rot(x,y,z)      – apply azimuth + elevation rotation
    │   ├── _proj(x,y,z)     – rotate + perspective-project → (px, py, tz)
    │   └── _proj2(x,y,z)    – proj without tz
    │
    ├── Geometry layer
    │   └── _verts(idx)      – return 8 corners of cell cuboid
    │
    ├── Rendering layer
    │   ├── _redraw()        – full repaint: back-face cull, sort, draw
    │   └── _draw_piece(idx) – draw X or O on a cell's top face
    │
    ├── Input layer
    │   ├── _press / _motion / _release  – drag-vs-click detection
    │   ├── _handle_click(x,y)           – hit-test top faces, make move
    │   └── _in_poly(x,y,pts)            – ray-casting point-in-polygon
    │
    └── Game logic layer
        ├── _make_move(idx, player)
        ├── _winning_cells(winner)
        ├── _computer_move / _best_move
        ├── _minimax(depth, is_max)
        ├── _check_winner()
        └── _reset()
```

### 2.2 Key Design Decisions

**Back-face culling via hardcoded outward normals**
Rather than deriving face normals from vertex winding (error-prone with inconsistent winding orders), each face in `CELL_FACES` carries its world-space outward normal explicitly. The normal is rotated with `_rot()` and culled if `nz ≥ 0` (pointing away from camera).

**Painter's algorithm**
All visible faces are collected into a list, sorted by average camera-space Z descending (furthest first), and drawn in that order. Pieces are drawn immediately after their cell's top face to guarantee correct layering without a separate depth pass.

**Perspective-correct pieces**
X and O are constructed in 3D world space using the top face's two axis vectors (`a1`, `a2`). This ensures pieces rotate with the board and foreshorten correctly under perspective.

**Drag vs. click disambiguation**
`_press` records the start point and resets a `_moved` flag. `_motion` sets `_moved = True` once displacement exceeds 2 px. `_release` only calls `_handle_click` when `_moved` is still `False`.

**AI — Minimax with perfect play**
`_minimax` explores the full game tree (max depth 9, worst case 9! nodes but strongly pruned by early terminal checks). Score: `±(10 − depth)` — preferring faster wins. No alpha-beta pruning is needed because the search space is small enough.

---

## 3. Implementation Plan

Phases are ordered by dependency. Each phase produces a testable increment.

### Phase 1 — Project Skeleton ✅

**Goal:** runnable window with no content.

- [ ] 1.1 Create `tictactoe.py` with `TicTacToe3D` class skeleton.
- [ ] 1.2 Implement `_build_ui()`: window, canvas, status label, "New Game" button.
- [ ] 1.3 Verify window opens and closes cleanly.

**Exit criterion:** Window opens; "New Game" button is clickable.

---

### Phase 2 — 3-D Math Layer ✅

**Goal:** correct rotation and perspective projection.

- [ ] 2.1 Implement `_rot(x, y, z)` — Y-then-X Euler rotation.
- [ ] 2.2 Implement `_proj(x, y, z)` — perspective divide with FOV guard (`d ≥ 1`).
- [ ] 2.3 Implement `_verts(idx)` — 8 cuboid corners in world space.
- [ ] 2.4 Unit-test `_rot` at 0°, 90°, 180° for each axis.
- [ ] 2.5 Unit-test `_proj` at z = 0 (identity scale) and z = FOV (half scale).

**Exit criterion:** Projecting the 8 corners of the centre cell produces a sensible quadrilateral on the canvas.

---

### Phase 3 — Board Rendering ✅

**Goal:** 3×3 board of shaded cuboids visible on screen.

- [ ] 3.1 Define `CELL_FACES` with vertex indices, outward normals, base colours, IDs.
- [ ] 3.2 Implement back-face culling (`nz ≥ 0 → skip`).
- [ ] 3.3 Implement diffuse lighting via `_dot(world_normal, LIGHT_DIR)`.
- [ ] 3.4 Implement `_shade()` to scale hex colours.
- [ ] 3.5 Collect faces, sort back-to-front (painter's algorithm), draw with `create_polygon`.
- [ ] 3.6 Verify all 9 cells are visible at default angles; verify shading changes with rotation.

**Exit criterion:** Full 3×3 board renders with visible depth cues at the default azimuth/elevation.

---

### Phase 4 — Mouse Rotation ✅

**Goal:** board rotates smoothly on drag.

- [ ] 4.1 Bind `<ButtonPress-1>`, `<B1-Motion>`, `<ButtonRelease-1>`.
- [ ] 4.2 Implement `_press` / `_motion` — accumulate azimuth and elevation deltas.
- [ ] 4.3 Clamp elevation to `[−85°, +85°]`.
- [ ] 4.4 Call `_redraw()` on each motion event.
- [ ] 4.5 Implement `_release` — call `_handle_click` only when `not _moved`.

**Exit criterion:** Dragging rotates the board; board does not flip past horizontal.

---

### Phase 5 — Hit Testing & Player Moves ✅

**Goal:** clicking an empty cell records the player's move.

- [ ] 5.1 Implement `_in_poly(x, y, pts)` — ray-casting point-in-quadrilateral.
- [ ] 5.2 Implement `_handle_click` — iterate empty cells, test top face polygon, pick nearest (smallest camera Z).
- [ ] 5.3 Implement `_make_move(idx, player)` — update board, trigger redraw.
- [ ] 5.4 Verify clicking works at multiple rotation angles.
- [ ] 5.5 Verify clicking an occupied cell has no effect.

**Exit criterion:** X appears in the clicked cell at any viewing angle.

---

### Phase 6 — Piece Rendering ✅

**Goal:** X and O drawn correctly on the top face.

- [ ] 6.1 Implement `_draw_piece(idx)` — compute face centre and axis vectors `a1`, `a2`.
- [ ] 6.2 Scale: `a1, a2 = (full_edge) × 0.42` so pieces stay within cell bounds.
- [ ] 6.3 X: two projected diagonal lines with drop shadow and highlight stroke.
- [ ] 6.4 O: two 32-gon rings (outer + inner reversed) with shadow and shine crescent.
- [ ] 6.5 Verify pieces fit inside cells at default and rotated views.
- [ ] 6.6 Verify pieces foreshorten correctly under perspective.

**Exit criterion:** X and O are clearly legible, inside cells, at all legal rotation angles.

---

### Phase 7 — Game Logic & AI ✅

**Goal:** complete, playable game with perfect AI.

- [ ] 7.1 Implement `_check_winner()` — test all 8 winning lines.
- [ ] 7.2 Implement `_winning_cells(winner)` — return the set of 3 winning indices.
- [ ] 7.3 Implement `_minimax(depth, is_max)` with terminal scoring `±(10 − depth)`.
- [ ] 7.4 Implement `_best_move()` — iterate empty cells, pick highest minimax score.
- [ ] 7.5 Schedule `_computer_move` 400 ms after the player's move.
- [ ] 7.6 On win: highlight winning cells gold, show dialog.
- [ ] 7.7 On draw: show dialog.
- [ ] 7.8 Implement `_reset()`.

**Exit criterion:** AI never loses; draw is the worst outcome for the player.

---

## 4. Test Plan

### 4.1 Unit Tests

These tests operate on pure logic with no UI. Run them by importing the module and instantiating `TicTacToe3D` with a monkey-patched `tk.Tk` or by extracting the logic functions.

#### 4.1.1 `_check_winner`

| TC   | Board state | Expected |
|------|-------------|----------|
| U-01 | All empty | `None` |
| U-02 | X wins row 0: `["X","X","X","","","","","",""]` | `"X"` |
| U-03 | O wins col 2: `["","","O","","","O","","","O"]` | `"O"` |
| U-04 | X wins diagonal `[0,4,8]` | `"X"` |
| U-05 | X wins diagonal `[2,4,6]` | `"X"` |
| U-06 | Full board, no winner | `None` |
| U-07 | Mixed board, no three in a row | `None` |

#### 4.1.2 `_winning_cells`

| TC   | Input | Expected |
|------|-------|----------|
| U-08 | X wins row 1 (`[3,4,5]`) | `{3, 4, 5}` |
| U-09 | No winner present | `set()` |

#### 4.1.3 `_minimax` / `_best_move`

| TC   | Scenario | Expected |
|------|----------|----------|
| U-10 | O can win immediately | `_best_move()` returns the winning cell |
| U-11 | O must block X's winning move | `_best_move()` returns the blocking cell |
| U-12 | Empty board | Score from minimax is 0 (draw with perfect play) |
| U-13 | Near-draw board, one empty cell | `_best_move()` returns the only available index |

#### 4.1.4 3-D math

| TC   | Input | Expected |
|------|-------|----------|
| U-14 | `_rot(1,0,0)` at azimuth=0, elevation=0 | `(1, 0, 0)` |
| U-15 | `_rot(0,1,0)` at elevation=−90° | `(0, 0, −1)` (approximately) |
| U-16 | `_proj(0,0,0)` | `(OCX, OCY, 0)` |
| U-17 | `_proj(0,0,FOV)` | Scale = 0.5; x offset = 0 |
| U-18 | `_in_poly` — point clearly inside a square | `True` |
| U-19 | `_in_poly` — point clearly outside | `False` |
| U-20 | `_in_poly` — point on a vertex | deterministic (no crash) |
| U-21 | `_normalize((3,4,0))` | `(0.6, 0.8, 0.0)` |
| U-22 | `_shade("#ffffff", 0.5)` | `"#7f7f7f"` |

---

### 4.2 Integration Tests

These require running the full application. Use manual execution or a headless tkinter test harness.

#### 4.2.1 Board Rendering

| TC   | Action | Expected |
|------|--------|----------|
| I-01 | Launch app | 9 cells visible; no console errors |
| I-02 | Drag left/right | Board rotates around Y-axis; shading updates |
| I-03 | Drag up | Board tilts; elevation clamps before board inverts |
| I-04 | Drag down | Board tilts opposite direction |
| I-05 | Rotate 360° | Board returns to equivalent visual state; no rendering artifacts |
| I-06 | Rotate to near-vertical | Side faces appear/disappear correctly (back-face culling) |

#### 4.2.2 Piece Placement

| TC   | Action | Expected |
|------|--------|----------|
| I-07 | Click top-left cell | X appears in top-left cell, inside cell borders |
| I-08 | Click same cell again | No change |
| I-09 | Click cell at ≈90° azimuth rotation | X placed correctly using hit-test depth priority |
| I-10 | After X's move | Status shows "Компьютер думает…", then O appears within 600 ms |
| I-11 | O piece rendered | Blue ring fits within cell at all rotation angles |
| I-12 | X piece rendered | Red diagonals fit within cell at all rotation angles |

#### 4.2.3 Win / Draw Detection

| TC   | Scenario | Expected |
|------|----------|----------|
| I-13 | Player completes a row | Three cells turn gold; dialog "Вы победили!" |
| I-14 | AI completes a row | Three cells turn gold; dialog "Компьютер победил!" |
| I-15 | Board fills with no winner | Dialog "Ничья!" |
| I-16 | Click after game over | No move registered |

#### 4.2.4 New Game

| TC   | Action | Expected |
|------|--------|----------|
| I-17 | Press "Новая игра" during play | Board clears; status resets to "Ваш ход (X)" |
| I-18 | Press "Новая игра" after win | Board clears; gold highlight removed; player can move |
| I-19 | Rotation angle after reset | Preserved from before reset |

---

### 4.3 Regression Checklist

Run before any commit that touches rendering or game logic:

- [ ] Back-face culling: no interior faces visible at any viewing angle
- [ ] Painter's algorithm: no far cell renders on top of a near cell
- [ ] Piece scale: pieces do not visually overflow cell borders
- [ ] AI: AI never loses (play 10 games against it)
- [ ] Drag/click: a slow drag does not accidentally register as a click
- [ ] Elevation clamp: cannot drag past ±85°

---

### 4.4 Edge Cases

| EC   | Scenario | Expected behaviour |
|------|----------|--------------------|
| EC-01 | Click outside all cells | No move registered, no error |
| EC-02 | Very fast mouse drag (many events per frame) | No crash; board stays coherent |
| EC-03 | Elevation near ±85° | Board visible from near-horizontal; no Z-division error |
| EC-04 | Click during AI "thinking" delay | Ignored (`current_player != "X"`) |
| EC-05 | Winning set = set() after reset | Gold highlight fully cleared |

---

## 5. Known Limitations & Future Work

| Item | Description |
|------|-------------|
| L-01 | **No alpha-beta pruning.** Not needed at 3×3, but would be required for a 4×4 or 3D (4×4×4) variant. |
| L-02 | **No animation.** Pieces appear instantly; no drop or fade-in transition. |
| L-03 | **Single difficulty.** The AI is always perfect. A "random" or "easy" mode could be added. |
| L-04 | **No two-player mode.** Currently only human-vs-AI. |
| L-05 | **Shine polygon on O is approximate.** The crescent is a fan polygon, not a true arc segment. |
| L-06 | **No window scaling.** Canvas size is fixed at 560×480; HiDPI displays may see blurry text. |
| L-07 | **Russian UI strings are hardcoded.** No i18n/l10n support. |
