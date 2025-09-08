from flask import Flask, render_template, request, jsonify
from functools import lru_cache
import random

app = Flask(__name__, template_folder=".")

# --- Game Logic ---------------------------------------------------
WIN_LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # cols
    (0, 4, 8), (2, 4, 6)              # diagonals
)

EMPTY = [" "] * 9

game_state = {
    "board": EMPTY[:],
    "mode": "ai",        # "ai" or "pvp"
    "human": "X",
    "ai": "O",
    "turn": "X",
    "score": {"X": 0, "O": 0, "Draw": 0},
    "difficulty": "medium"   # default difficulty: "easy", "medium", "hard"
}

def other(player): return "O" if player == "X" else "X"

def winner(board):
    for a, b, c in WIN_LINES:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a], (a, b, c)
    return None, None

def is_full(board): return all(c != " " for c in board)

def legal_moves(board): return [i for i, c in enumerate(board) if c == " "]

def place(board, idx, player):
    new = board[:]
    new[idx] = player
    return new

# --- Minimax AI ---------------------------------------------------
@lru_cache(maxsize=None)
def evaluate(board_tuple, player):
    board = list(board_tuple)
    w, _ = winner(board)
    if w == player: return 1
    if w == other(player): return -1
    if is_full(board): return 0

    # Determine whose turn
    x_count, o_count = board.count("X"), board.count("O")
    actor = "X" if x_count == o_count else "O"

    if actor == player:  # maximize
        return max(evaluate(tuple(place(board, m, actor)), player) for m in legal_moves(board))
    else:  # minimize
        return min(evaluate(tuple(place(board, m, actor)), player) for m in legal_moves(board))

def best_move(board, ai, difficulty="hard"):
    moves = legal_moves(board)

    if difficulty == "easy":
        # Always random
        return random.choice(moves)

    if difficulty == "medium":
        # 50% random, 50% optimal
        if random.random() < 0.5:
            return random.choice(moves)

    # hard (perfect play with minimax)
    best_val, best_m = -2, moves[0]
    for m in moves:
        val = evaluate(tuple(place(board, m, ai)), ai)
        if val > best_val:
            best_val, best_m = val, m
    return best_m

# --- Flask Routes -------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/reset", methods=["POST"])
def reset():
    game_state["board"] = EMPTY[:]
    game_state["turn"] = "X"
    return jsonify(board=game_state["board"], winner=None, score=game_state["score"])

@app.route("/set_mode", methods=["POST"])
def set_mode():
    data = request.get_json()
    game_state["mode"] = data.get("mode", "ai")
    game_state["human"] = data.get("human", "X")
    game_state["ai"] = other(game_state["human"])
    game_state["board"] = EMPTY[:]
    game_state["turn"] = "X"
    return jsonify(success=True)

@app.route("/set_difficulty", methods=["POST"])
def set_difficulty():
    data = request.get_json()
    diff = data.get("difficulty", "hard")
    if diff not in ["easy", "medium", "hard"]:
        diff = "hard"
    game_state["difficulty"] = diff
    return jsonify(success=True, difficulty=diff)

@app.route("/move", methods=["POST"])
def move():
    data = request.get_json()
    pos = data["pos"]

    # Prevent overwriting moves
    if game_state["board"][pos] != " ":
        return jsonify(error="Invalid move")

    player = game_state["turn"]
    game_state["board"][pos] = player

    w, win_line = winner(game_state["board"])
    if w or is_full(game_state["board"]):
        if w:
            game_state["score"][w] += 1
        else:
            game_state["score"]["Draw"] += 1
        return jsonify(board=game_state["board"], winner=w, winLine=win_line, score=game_state["score"])

    # Switch turn
    game_state["turn"] = other(player)

    # AI move if mode is "ai" and it's AI's turn
    if game_state["mode"] == "ai" and game_state["turn"] == game_state["ai"]:
        ai_pos = best_move(game_state["board"], game_state["ai"], game_state["difficulty"])
        game_state["board"][ai_pos] = game_state["ai"]
        game_state["turn"] = other(game_state["ai"])

        w, win_line = winner(game_state["board"])
        if w or is_full(game_state["board"]):
            if w:
                game_state["score"][w] += 1
            else:
                game_state["score"]["Draw"] += 1
            return jsonify(board=game_state["board"], winner=w, winLine=win_line, score=game_state["score"])

    return jsonify(board=game_state["board"], winner=None, winLine=None, score=game_state["score"])

if __name__ == "__main__":
    app.run(debug=True)
