import tkinter as tk
from tkinter import messagebox

CELL = 130
GAP = 6
BEVEL = 10
COLS = 3
W = CELL * COLS + GAP * (COLS - 1)
H = CELL * COLS + GAP * (COLS - 1)

BG = "#1a1a2e"
BOARD_BG = "#0d1829"
CELL_FACE = "#16213e"
CELL_LIGHT = "#2d4a7a"
CELL_DARK = "#07101e"
CELL_PRESSED = "#0d1829"

X_COLOR = "#ff4757"
X_SHADOW = "#7f1e2a"
O_COLOR = "#1e90ff"
O_SHADOW = "#0a3a6e"
WIN_COLOR = "#ffd700"
WIN_SHADOW = "#7a6000"


class TicTacToe:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Крестики-Нолики 3D")
        self.window.configure(bg=BG)
        self.window.resizable(False, False)

        self.current_player = "X"
        self.board = [""] * 9
        self.pressed = [False] * 9

        self._build_ui()

    def _build_ui(self):
        tk.Label(
            self.window, text="Крестики-Нолики",
            font=("Arial", 20, "bold"), bg=BG, fg="#ecf0f1", pady=12
        ).pack()

        self.status = tk.Label(
            self.window, text="Ваш ход (X)",
            font=("Arial", 13), bg=BG, fg="#bdc3c7", pady=4
        )
        self.status.pack()

        self.pad = BEVEL + 8
        p = self.pad
        self.canvas = tk.Canvas(
            self.window,
            width=W + p * 2,
            height=H + p * 2,
            bg=BG, highlightthickness=0
        )
        self.canvas.pack(padx=20, pady=10)
        self.canvas.bind("<Button-1>", self._on_click)

        self._draw_board()

        tk.Button(
            self.window, text="Новая игра",
            font=("Arial", 12), command=self._reset,
            bg="#2c3e50", fg="white",
            activebackground="#34495e",
            relief="flat", padx=20, pady=8, cursor="hand2"
        ).pack(pady=12)

    def _cell_rect(self, idx):
        row, col = divmod(idx, 3)
        p = self.pad
        x1 = p + col * (CELL + GAP)
        y1 = p + row * (CELL + GAP)
        return x1, y1, x1 + CELL, y1 + CELL

    def _draw_board(self):
        self.canvas.delete("all")
        p = self.pad
        b = BEVEL

        # Board drop shadow
        self.canvas.create_rectangle(
            p - b + 5, p - b + 5, p + W + b + 5, p + H + b + 5,
            fill="#000000", outline=""
        )
        # Board raised face
        self.canvas.create_polygon(
            p - b, p - b,
            p + W + b, p - b,
            p + W + b - b, p,
            p, p,
            p, p + H,
            p - b, p + H + b,
            fill=CELL_LIGHT, outline=""
        )
        self.canvas.create_polygon(
            p + W + b, p - b,
            p + W + b, p + H + b,
            p - b, p + H + b,
            p, p + H,
            p + W, p + H,
            p + W, p,
            fill=CELL_DARK, outline=""
        )
        self.canvas.create_rectangle(
            p - b + b, p - b + b, p + W, p + H,
            fill=BOARD_BG, outline=""
        )

        for idx in range(9):
            self._draw_cell(idx)
            if self.board[idx]:
                self._draw_piece(idx, self.board[idx])

    def _draw_cell(self, idx, highlight=False):
        x1, y1, x2, y2 = self._cell_rect(idx)
        b = BEVEL
        is_pressed = self.pressed[idx]

        top = CELL_DARK if is_pressed else CELL_LIGHT
        bot = CELL_LIGHT if is_pressed else CELL_DARK
        face = CELL_PRESSED if is_pressed else (WIN_COLOR if highlight else CELL_FACE)

        tag = f"cell_{idx}"
        self.canvas.delete(tag)

        # Top-left bevel
        self.canvas.create_polygon(
            x1, y1,
            x2, y1,
            x2 - b, y1 + b,
            x1 + b, y1 + b,
            x1 + b, y2 - b,
            x1, y2,
            fill=top, outline="", tags=tag
        )
        # Bottom-right bevel
        self.canvas.create_polygon(
            x2, y1,
            x2, y2,
            x1, y2,
            x1 + b, y2 - b,
            x2 - b, y2 - b,
            x2 - b, y1 + b,
            fill=bot, outline="", tags=tag
        )
        # Face
        self.canvas.create_rectangle(
            x1 + b, y1 + b, x2 - b, y2 - b,
            fill=face, outline="", tags=tag
        )

    def _draw_piece(self, idx, player, highlight=False):
        x1, y1, x2, y2 = self._cell_rect(idx)
        b = BEVEL
        pad = 20
        fx1, fy1 = x1 + b + pad, y1 + b + pad
        fx2, fy2 = x2 - b - pad, y2 - b - pad
        lw = 11
        sd = 5  # shadow depth

        if highlight:
            color, sh_color = WIN_COLOR, WIN_SHADOW
        elif player == "X":
            color, sh_color = X_COLOR, X_SHADOW
        else:
            color, sh_color = O_COLOR, O_SHADOW

        tag = f"piece_{idx}"
        self.canvas.delete(tag)

        if player == "X":
            # Shadow
            self.canvas.create_line(
                fx1 + sd, fy1 + sd, fx2 + sd, fy2 + sd,
                width=lw, fill=sh_color, capstyle="round", tags=tag
            )
            self.canvas.create_line(
                fx2 + sd, fy1 + sd, fx1 + sd, fy2 + sd,
                width=lw, fill=sh_color, capstyle="round", tags=tag
            )
            # Main strokes
            self.canvas.create_line(
                fx1, fy1, fx2, fy2,
                width=lw, fill=color, capstyle="round", tags=tag
            )
            self.canvas.create_line(
                fx2, fy1, fx1, fy2,
                width=lw, fill=color, capstyle="round", tags=tag
            )
            # Shine (thin bright line offset up-left)
            self.canvas.create_line(
                fx1 - 2, fy1 - 2, fx2 - 2, fy2 - 2,
                width=3, fill=self._lighten(color), capstyle="round", tags=tag
            )
        else:
            # Shadow
            self.canvas.create_oval(
                fx1 + sd, fy1 + sd, fx2 + sd, fy2 + sd,
                outline=sh_color, width=lw, tags=tag
            )
            # Main ring
            self.canvas.create_oval(
                fx1, fy1, fx2, fy2,
                outline=color, width=lw, tags=tag
            )
            # Shine arc
            self.canvas.create_arc(
                fx1 - 2, fy1 - 2, fx2 - 2, fy2 - 2,
                start=120, extent=60,
                outline=self._lighten(color), width=3, style="arc", tags=tag
            )

    def _lighten(self, hex_color):
        r = min(255, int(hex_color[1:3], 16) + 80)
        g = min(255, int(hex_color[3:5], 16) + 80)
        b = min(255, int(hex_color[5:7], 16) + 80)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _on_click(self, event):
        if self.current_player != "X" or self._check_winner():
            return
        for idx in range(9):
            x1, y1, x2, y2 = self._cell_rect(idx)
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                if self.board[idx] == "":
                    self._make_move(idx, "X")
                    if not self._check_winner() and "" in self.board:
                        self.current_player = "O"
                        self.status.config(text="Компьютер думает...")
                        self.window.after(400, self._computer_move)
                break

    def _make_move(self, idx, player):
        self.board[idx] = player
        self.pressed[idx] = True
        self.current_player = player
        self._draw_cell(idx)
        self._draw_piece(idx, player)

        winner = self._check_winner()
        if winner:
            wins = [
                (0,1,2),(3,4,5),(6,7,8),
                (0,3,6),(1,4,7),(2,5,8),
                (0,4,8),(2,4,6),
            ]
            for a, b, c in wins:
                if self.board[a] == self.board[b] == self.board[c] == winner:
                    for wi in (a, b, c):
                        self._draw_piece(wi, winner, highlight=True)
            label = "Вы победили!" if winner == "X" else "Компьютер победил!"
            self.status.config(text=label)
            self.window.after(300, lambda: messagebox.showinfo("Игра окончена", label))
        elif "" not in self.board:
            self.status.config(text="Ничья!")
            self.window.after(300, lambda: messagebox.showinfo("Игра окончена", "Ничья!"))
        else:
            if player == "O":
                self.current_player = "X"
                self.status.config(text="Ваш ход (X)")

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

    def _minimax(self, depth, is_maximizing):
        winner = self._check_winner()
        if winner == "O": return 10 - depth
        if winner == "X": return depth - 10
        if "" not in self.board: return 0

        if is_maximizing:
            best = -float("inf")
            for i in range(9):
                if self.board[i] == "":
                    self.board[i] = "O"
                    best = max(best, self._minimax(depth + 1, False))
                    self.board[i] = ""
            return best
        else:
            best = float("inf")
            for i in range(9):
                if self.board[i] == "":
                    self.board[i] = "X"
                    best = min(best, self._minimax(depth + 1, True))
                    self.board[i] = ""
            return best

    def _check_winner(self):
        for a, b, c in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
            if self.board[a] and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        return None

    def _reset(self):
        self.current_player = "X"
        self.board = [""] * 9
        self.pressed = [False] * 9
        self.status.config(text="Ваш ход (X)")
        self._draw_board()

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    TicTacToe().run()
