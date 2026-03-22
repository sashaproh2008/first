import tkinter as tk
from tkinter import messagebox
import math

BG       = "#1a1a2e"
X_CLR    = "#ff4757"
X_DARK   = "#7f1e2a"
O_CLR    = "#1e90ff"
O_DARK   = "#0a3a6e"
WIN_CLR  = "#ffd700"
WIN_DARK = "#7a6000"
BASE_TOP = "#1c3a5e"
BASE_SIDE= "#0e1f35"


def _normalize(v):
    l = math.sqrt(sum(x*x for x in v))
    return tuple(x/l for x in v) if l > 1e-9 else v

def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))

def _shade(base, intensity):
    r = min(255, int(int(base[1:3], 16) * intensity))
    g = min(255, int(int(base[3:5], 16) * intensity))
    b = min(255, int(int(base[5:7], 16) * intensity))
    return f"#{r:02x}{g:02x}{b:02x}"

def _lighten(c, a=70):
    r = min(255, int(c[1:3], 16)+a)
    g = min(255, int(c[3:5], 16)+a)
    b = min(255, int(c[5:7], 16)+a)
    return f"#{r:02x}{g:02x}{b:02x}"


LIGHT_DIR = _normalize((-0.4, 1.0, -0.6))

# World units: cells are ~100 px wide, spaced 110 px apart, height 14 px
S  = 50    # cell half-size (x and z)
H  = 14    # cell half-height (y)
SP = 110   # cell center spacing

# Each face: (vertex_indices, world_outward_normal, base_color, face_id)
# Vertices: bottom 0-3, top 4-7
CELL_FACES = [
    ([4, 5, 6, 7], ( 0,  1,  0), BASE_TOP,  'top'),
    ([0, 1, 5, 4], ( 0,  0, -1), BASE_SIDE, 'bk'),
    ([2, 3, 7, 6], ( 0,  0,  1), BASE_SIDE, 'fr'),
    ([1, 2, 6, 5], ( 1,  0,  0), BASE_SIDE, 'ri'),
    ([3, 0, 4, 7], (-1,  0,  0), BASE_SIDE, 'le'),
    ([3, 2, 1, 0], ( 0, -1,  0), "#060f1a", 'bo'),
]


class TicTacToe3D:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Крестики-Нолики 3D")
        self.window.configure(bg=BG)
        self.window.resizable(False, False)

        self.board          = [""] * 9
        self.current_player = "X"
        self.game_over      = False
        self.winning_set    = set()

        self.azimuth   = math.radians(25)
        self.elevation = math.radians(-30)   # negative = camera above
        self._drag  = None
        self._moved = False

        self._build_ui()
        self._redraw()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        tk.Label(self.window, text="Крестики-Нолики 3D",
                 font=("Arial", 20, "bold"), bg=BG, fg="#ecf0f1", pady=10).pack()
        self.status = tk.Label(self.window, text="Ваш ход (X)",
                               font=("Arial", 13), bg=BG, fg="#bdc3c7")
        self.status.pack(pady=2)
        tk.Label(self.window,
                 text="Перетащите мышью для вращения  |  Клик — ход",
                 font=("Arial", 9), bg=BG, fg="#556688").pack(pady=2)

        self.CW, self.CH = 560, 480
        self.FOV = 420
        self.OCX, self.OCY = self.CW // 2, self.CH // 2 + 20

        self.canvas = tk.Canvas(self.window, width=self.CW, height=self.CH,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(padx=20, pady=4)
        self.canvas.bind("<ButtonPress-1>",   self._press)
        self.canvas.bind("<B1-Motion>",       self._motion)
        self.canvas.bind("<ButtonRelease-1>", self._release)

        tk.Button(self.window, text="Новая игра",
                  font=("Arial", 12), command=self._reset,
                  bg="#2c3e50", fg="white", activebackground="#34495e",
                  relief="flat", padx=20, pady=8, cursor="hand2").pack(pady=10)

    # ── 3-D math ──────────────────────────────────────────────────────────────

    def _rot(self, x, y, z):
        ay, ey = self.azimuth, self.elevation
        cy, sy = math.cos(ay), math.sin(ay)
        x2 = x*cy + z*sy;  z2 = -x*sy + z*cy;  y2 = y
        cx, sx = math.cos(ey), math.sin(ey)
        return x2, y2*cx - z2*sx, y2*sx + z2*cx

    def _proj(self, x, y, z):
        tx, ty, tz = self._rot(x, y, z)
        d = tz + self.FOV
        if d < 1: d = 1
        sc = self.FOV / d
        return self.OCX + tx*sc, self.OCY - ty*sc, tz

    def _proj2(self, x, y, z):
        px, py, _ = self._proj(x, y, z)
        return px, py

    # ── Cell geometry ─────────────────────────────────────────────────────────

    def _verts(self, idx):
        row, col = divmod(idx, 3)
        cx = (col - 1) * SP
        cz = (row - 1) * SP
        return [
            (cx-S, -H, cz-S), (cx+S, -H, cz-S),   # bottom: 0,1,2,3
            (cx+S, -H, cz+S), (cx-S, -H, cz+S),
            (cx-S,  H, cz-S), (cx+S,  H, cz-S),   # top: 4,5,6,7
            (cx+S,  H, cz+S), (cx-S,  H, cz+S),
        ]

    # ── Rendering ─────────────────────────────────────────────────────────────

    def _redraw(self):
        self.canvas.delete("all")
        faces = []

        for idx in range(9):
            wv = self._verts(idx)
            tv = [self._rot(*v)  for v in wv]
            pv = [self._proj(*v) for v in wv]

            for fi, wn, base, face_id in CELL_FACES:
                _, _, nz = self._rot(*wn)
                if nz >= 0:          # back-face: outward normal points away from camera
                    continue

                pts2d = [(pv[i][0], pv[i][1]) for i in fi]
                flat  = [c for p in pts2d for c in p]
                avg_z = sum(tv[i][2] for i in fi) / len(fi)
                diffuse = max(0.15, _dot(wn, LIGHT_DIR))

                if face_id == 'top':
                    color = WIN_CLR if idx in self.winning_set \
                            else _shade(base, min(1.0, diffuse * 1.3))
                else:
                    color = _shade(base, diffuse * 0.75)

                def _draw_face(flat=flat, color=color):
                    self.canvas.create_polygon(flat, fill=color,
                                               outline="#091829", width=1)

                faces.append((avg_z, _draw_face, face_id, idx))

        faces.sort(key=lambda f: -f[0])

        drawn_tops = set()
        for avg_z, draw_fn, face_id, idx in faces:
            draw_fn()
            if face_id == 'top' and idx not in drawn_tops:
                drawn_tops.add(idx)
                if self.board[idx]:
                    self._draw_piece(idx)

    def _draw_piece(self, idx):
        player = self.board[idx]
        hl = idx in self.winning_set
        if hl:              color, dark = WIN_CLR, WIN_DARK
        elif player == "X": color, dark = X_CLR,  X_DARK
        else:               color, dark = O_CLR,  O_DARK

        wv = self._verts(idx)
        cx3 = sum(wv[i][0] for i in [4, 5, 6, 7]) / 4
        cy3 = sum(wv[i][1] for i in [4, 5, 6, 7]) / 4
        cz3 = sum(wv[i][2] for i in [4, 5, 6, 7]) / 4

        v4, v5, v7 = wv[4], wv[5], wv[7]
        a1 = tuple((v5[k] - v4[k]) * 0.42 for k in range(3))
        a2 = tuple((v7[k] - v4[k]) * 0.42 for k in range(3))

        if player == "O":
            N = 32
            outer, inner = [], []
            for k in range(N):
                t = 2*math.pi*k / N
                c, s = math.cos(t), math.sin(t)
                for ratio, lst in [(1.0, outer), (0.68, inner)]:
                    px = cx3 + c*a1[0]*ratio + s*a2[0]*ratio
                    py = cy3 + c*a1[1]*ratio + s*a2[1]*ratio
                    pz = cz3 + c*a1[2]*ratio + s*a2[2]*ratio
                    lst.append(self._proj2(px, py, pz))

            sd = 4
            ring    = outer + list(reversed(inner))
            sh_ring = [(x+sd, y+sd) for x, y in outer] + \
                      [(x+sd, y+sd) for x, y in reversed(inner)]
            self.canvas.create_polygon([c for p in sh_ring for c in p],
                                       fill=dark, outline="")
            self.canvas.create_polygon([c for p in ring   for c in p],
                                       fill=color, outline="")
            shine = []
            for k in range(N // 4 + 1):
                t = 2*math.pi*k / N + math.pi*0.55
                c, s = math.cos(t), math.sin(t)
                for ratio in [1.0, 0.68]:
                    px = cx3 + c*a1[0]*ratio + s*a2[0]*ratio
                    py = cy3 + c*a1[1]*ratio + s*a2[1]*ratio
                    pz = cz3 + c*a1[2]*ratio + s*a2[2]*ratio
                    shine.append(self._proj2(px, py, pz))
            if len(shine) >= 4:
                self.canvas.create_polygon([c for p in shine for c in p],
                                           fill=_lighten(color, 60), outline="")
        else:
            lw, sd = 10, 4
            diags = [
                (tuple(cx3 - a1[k] - a2[k] for k in range(3)),
                 tuple(cx3 + a1[k] + a2[k] for k in range(3))),
                (tuple(cx3 + a1[k] - a2[k] for k in range(3)),
                 tuple(cx3 - a1[k] + a2[k] for k in range(3))),
            ]
            for p1, p2 in diags:
                x1, y1 = self._proj2(*p1)
                x2, y2 = self._proj2(*p2)
                self.canvas.create_line(x1+sd, y1+sd, x2+sd, y2+sd,
                                        width=lw, fill=dark, capstyle="round")
                self.canvas.create_line(x1, y1, x2, y2,
                                        width=lw, fill=color, capstyle="round")
            x1, y1 = self._proj2(*diags[0][0])
            x2, y2 = self._proj2(*diags[0][1])
            self.canvas.create_line(x1-2, y1-3, x2-2, y2-3,
                                    width=3, fill=_lighten(color), capstyle="round")

    # ── Mouse ─────────────────────────────────────────────────────────────────

    def _press(self, event):
        self._drag  = (event.x, event.y)
        self._moved = False

    def _motion(self, event):
        if not self._drag:
            return
        dx = event.x - self._drag[0]
        dy = event.y - self._drag[1]
        if abs(dx) > 2 or abs(dy) > 2:
            self._moved = True
        self.azimuth   += math.radians(dx * 0.45)
        self.elevation += math.radians(dy * 0.45)
        self.elevation  = max(math.radians(-85), min(math.radians(85), self.elevation))
        self._drag = (event.x, event.y)
        self._redraw()

    def _release(self, event):
        if not self._moved:
            self._handle_click(event.x, event.y)
        self._drag  = None
        self._moved = False

    def _handle_click(self, mx, my):
        if self.game_over or self.current_player != "X":
            return
        best_idx, best_z = None, float("inf")
        for idx in range(9):
            if self.board[idx]:
                continue
            wv = self._verts(idx)
            tv = [self._rot(*v)  for v in wv]
            pv = [self._proj(*v) for v in wv]
            top2d = [(pv[i][0], pv[i][1]) for i in [4, 5, 6, 7]]
            if self._in_poly(mx, my, top2d):
                z = sum(tv[i][2] for i in [4, 5, 6, 7]) / 4
                if z < best_z:
                    best_z, best_idx = z, idx
        if best_idx is not None:
            self._make_move(best_idx, "X")
            if not self.game_over and "" in self.board:
                self.current_player = "O"
                self.status.config(text="Компьютер думает...")
                self.window.after(400, self._computer_move)

    def _in_poly(self, x, y, pts):
        n = len(pts); inside = False; j = n - 1
        for i in range(n):
            xi, yi = pts[i]; xj, yj = pts[j]
            if ((yi > y) != (yj > y)) and x < (xj-xi)*(y-yi)/(yj-yi+1e-9)+xi:
                inside = not inside
            j = i
        return inside

    # ── Game logic ────────────────────────────────────────────────────────────

    def _make_move(self, idx, player):
        self.board[idx] = player
        self.current_player = player
        winner = self._check_winner()
        if winner:
            self.game_over   = True
            self.winning_set = self._winning_cells(winner)
        self._redraw()
        if winner:
            label = "Вы победили!" if winner == "X" else "Компьютер победил!"
            self.status.config(text=label)
            self.window.after(300, lambda: messagebox.showinfo("Игра окончена", label))
        elif "" not in self.board:
            self.game_over = True
            self.status.config(text="Ничья!")
            self.window.after(300, lambda: messagebox.showinfo("Игра окончена", "Ничья!"))
        elif player == "O":
            self.current_player = "X"
            self.status.config(text="Ваш ход (X)")

    def _winning_cells(self, winner):
        for a, b, c in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
            if self.board[a] == self.board[b] == self.board[c] == winner:
                return {a, b, c}
        return set()

    def _computer_move(self):
        self._make_move(self._best_move(), "O")

    def _best_move(self):
        best_score, best_idx = -float("inf"), None
        for i in range(9):
            if self.board[i] == "":
                self.board[i] = "O"
                score = self._minimax(0, False)
                self.board[i] = ""
                if score > best_score:
                    best_score, best_idx = score, i
        return best_idx

    def _minimax(self, depth, is_max):
        w = self._check_winner()
        if w == "O": return 10 - depth
        if w == "X": return depth - 10
        if "" not in self.board: return 0
        if is_max:
            best = -float("inf")
            for i in range(9):
                if not self.board[i]:
                    self.board[i] = "O"
                    best = max(best, self._minimax(depth+1, False))
                    self.board[i] = ""
            return best
        else:
            best = float("inf")
            for i in range(9):
                if not self.board[i]:
                    self.board[i] = "X"
                    best = min(best, self._minimax(depth+1, True))
                    self.board[i] = ""
            return best

    def _check_winner(self):
        for a, b, c in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        return None

    def _reset(self):
        self.board          = [""] * 9
        self.current_player = "X"
        self.game_over      = False
        self.winning_set    = set()
        self.status.config(text="Ваш ход (X)")
        self._redraw()

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    TicTacToe3D().run()
