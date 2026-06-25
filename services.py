import random
import string

try:
    from .database import db
    from .models import Game, GamePlayer, Move, Piece, User
except ImportError:
    from database import db
    from models import Game, GamePlayer, Move, Piece, User


BOARD_ROWS = 4
BOARD_COLS = 8
RED_PIECES = [
    ("帥", 7, 1),
    ("仕", 6, 2),
    ("相", 5, 2),
    ("俥", 4, 2),
    ("傌", 3, 2),
    ("炮", 2, 2),
    ("兵", 1, 5),
]
BLACK_PIECES = [
    ("將", 7, 1),
    ("士", 6, 2),
    ("象", 5, 2),
    ("車", 4, 2),
    ("馬", 3, 2),
    ("包", 2, 2),
    ("卒", 1, 5),
]
CANNON_NAMES = {"炮", "包"}
SOLDIER_NAMES = {"兵", "卒"}
GENERAL_NAMES = {"帥", "將"}


class GameError(Exception):
    def __init__(self, code, message, status_code=400):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def create_user(username):
    username = (username or "").strip()
    if not username:
        raise GameError("invalid_username", "請輸入玩家名稱")
    user = User(username=username[:80])
    db.session.add(user)
    db.session.commit()
    return user


def create_game(user_id):
    user = _get_user(user_id)
    room_code = _generate_room_code()
    game = Game(room_code=room_code, status="waiting", red_user_id=user.id)
    db.session.add(game)
    db.session.flush()
    player = GamePlayer(game_id=game.id, user_id=user.id, color="red")
    db.session.add(player)
    db.session.commit()
    return game, player


def join_game(room_code, user_id):
    user = _get_user(user_id)
    game = Game.query.filter_by(room_code=(room_code or "").strip().upper()).first()
    if not game:
        raise GameError("game_not_found", "找不到此房間", 404)
    if game.status == "finished":
        raise GameError("game_finished", "遊戲已結束")

    existing = GamePlayer.query.filter_by(game_id=game.id, user_id=user.id).first()
    if existing:
        return game, existing

    player_count = GamePlayer.query.filter_by(game_id=game.id).count()
    if player_count >= 2:
        raise GameError("room_full", "房間已滿")

    player = GamePlayer(game_id=game.id, user_id=user.id, color="black")
    game.black_user_id = user.id
    game.status = "playing"
    game.current_turn_user_id = random.choice([game.red_user_id, game.black_user_id])
    db.session.add(player)
    initialize_pieces(game.id, commit=False)
    db.session.commit()
    return game, player


def initialize_pieces(game_id, commit=True):
    if Piece.query.filter_by(game_id=game_id).first():
        return

    positions = [(x, y) for y in range(BOARD_ROWS) for x in range(BOARD_COLS)]
    random.shuffle(positions)
    pieces = []
    for color, specs in (("red", RED_PIECES), ("black", BLACK_PIECES)):
        for name, rank, count in specs:
            for _ in range(count):
                x, y = positions.pop()
                pieces.append(
                    Piece(
                        game_id=game_id,
                        color=color,
                        name=name,
                        rank=rank,
                        x=x,
                        y=y,
                    )
                )
    db.session.add_all(pieces)
    if commit:
        db.session.commit()


def get_game_state(game_id, user_id=None):
    game = _get_game(game_id)
    player = None
    if user_id:
        player = GamePlayer.query.filter_by(game_id=game.id, user_id=user_id).first()

    pieces = Piece.query.filter_by(game_id=game.id, is_captured=False).all()
    board = []
    piece_by_pos = {(piece.x, piece.y): piece for piece in pieces}
    for y in range(BOARD_ROWS):
        for x in range(BOARD_COLS):
            piece = piece_by_pos.get((x, y))
            if not piece:
                board.append({"x": x, "y": y, "piece_id": None, "is_empty": True})
            elif piece.is_revealed:
                board.append(
                    {
                        "x": x,
                        "y": y,
                        "piece_id": piece.id,
                        "is_empty": False,
                        "is_revealed": True,
                        "color": piece.color,
                        "name": piece.name,
                        "rank": piece.rank,
                    }
                )
            else:
                board.append(
                    {
                        "x": x,
                        "y": y,
                        "piece_id": piece.id,
                        "is_empty": False,
                        "is_revealed": False,
                        "color": None,
                        "name": None,
                        "rank": None,
                    }
                )

    moves = (
        Move.query.filter_by(game_id=game.id)
        .order_by(Move.created_at.desc(), Move.id.desc())
        .limit(20)
        .all()
    )
    return {
        "game_id": game.id,
        "room_code": game.room_code,
        "status": game.status,
        "current_turn_user_id": game.current_turn_user_id,
        "winner_user_id": game.winner_user_id,
        "red_user_id": game.red_user_id,
        "black_user_id": game.black_user_id,
        "your_color": player.color if player else None,
        "board": board,
        "moves": [_serialize_move(move) for move in reversed(moves)],
    }


def reveal_piece(game_id, user_id, piece_id):
    game = _require_active_turn(game_id, user_id)
    piece = _get_piece(game.id, piece_id)
    if piece.is_captured:
        raise GameError("piece_captured", "棋子已被吃掉")
    if piece.is_revealed:
        raise GameError("already_revealed", "棋子已經翻開")

    piece.is_revealed = True
    _record_move(game.id, user_id, "reveal", piece, piece.x, piece.y, piece.x, piece.y)
    switch_turn(game)
    check_winner(game)
    db.session.commit()
    return {"ok": True, "game": get_game_state(game.id, user_id)}


def move_piece(game_id, user_id, piece_id, to_x, to_y):
    game = _require_active_turn(game_id, user_id)
    player = _get_player(game.id, user_id)
    piece = _get_piece(game.id, piece_id)
    to_x, to_y = _validate_position(to_x, to_y)
    _require_own_revealed_piece(piece, player)
    if _piece_at(game.id, to_x, to_y):
        raise GameError("target_not_empty", "目標格不是空格")
    if not _is_adjacent(piece.x, piece.y, to_x, to_y):
        raise GameError("invalid_move", "一般移動只能上下左右一格")

    from_x, from_y = piece.x, piece.y
    piece.x = to_x
    piece.y = to_y
    _record_move(game.id, user_id, "move", piece, from_x, from_y, to_x, to_y)
    switch_turn(game)
    check_winner(game)
    db.session.commit()
    return {"ok": True, "game": get_game_state(game.id, user_id)}


def capture_piece(game_id, user_id, piece_id, target_piece_id):
    game = _require_active_turn(game_id, user_id)
    player = _get_player(game.id, user_id)
    attacker = _get_piece(game.id, piece_id)
    target = _get_piece(game.id, target_piece_id)
    _require_own_revealed_piece(attacker, player)
    if target.is_captured or not target.is_revealed:
        raise GameError("invalid_target", "目標棋子必須存在且已翻開")
    if attacker.color == target.color:
        raise GameError("same_side", "不能吃自己的棋子")
    if not _can_capture(game.id, attacker, target):
        raise GameError("cannot_capture", "此棋子不能吃目標棋子")

    from_x, from_y = attacker.x, attacker.y
    target.is_captured = True
    attacker.x = target.x
    attacker.y = target.y
    _record_move(
        game.id,
        user_id,
        "capture",
        attacker,
        from_x,
        from_y,
        attacker.x,
        attacker.y,
        target.id,
    )
    switch_turn(game)
    check_winner(game)
    db.session.commit()
    return {"ok": True, "game": get_game_state(game.id, user_id)}


def switch_turn(game_or_id):
    game = game_or_id if isinstance(game_or_id, Game) else _get_game(game_or_id)
    if game.current_turn_user_id == game.red_user_id:
        game.current_turn_user_id = game.black_user_id
    else:
        game.current_turn_user_id = game.red_user_id
    return game.current_turn_user_id


def check_winner(game_or_id):
    game = game_or_id if isinstance(game_or_id, Game) else _get_game(game_or_id)
    red_left = Piece.query.filter_by(
        game_id=game.id, color="red", is_captured=False
    ).count()
    black_left = Piece.query.filter_by(
        game_id=game.id, color="black", is_captured=False
    ).count()
    if red_left == 0:
        game.status = "finished"
        game.winner_user_id = game.black_user_id
    elif black_left == 0:
        game.status = "finished"
        game.winner_user_id = game.red_user_id
    return game.winner_user_id


def _get_user(user_id):
    user = db.session.get(User, _coerce_int(user_id, "user_id"))
    if not user:
        raise GameError("user_not_found", "找不到玩家", 404)
    return user


def _get_game(game_id):
    game = db.session.get(Game, _coerce_int(game_id, "game_id"))
    if not game:
        raise GameError("game_not_found", "找不到遊戲", 404)
    return game


def _get_player(game_id, user_id):
    user_id = _coerce_int(user_id, "user_id")
    player = GamePlayer.query.filter_by(game_id=game_id, user_id=user_id).first()
    if not player:
        raise GameError("not_in_game", "玩家不在此房間")
    return player


def _get_piece(game_id, piece_id):
    piece_id = _coerce_int(piece_id, "piece_id")
    piece = Piece.query.filter_by(id=piece_id, game_id=game_id).first()
    if not piece:
        raise GameError("piece_not_found", "找不到棋子", 404)
    return piece


def _require_active_turn(game_id, user_id):
    game = _get_game(game_id)
    user_id = _coerce_int(user_id, "user_id")
    if game.status != "playing":
        raise GameError("game_not_playing", "遊戲尚未開始或已結束")
    _get_player(game.id, user_id)
    if game.current_turn_user_id != user_id:
        raise GameError("not_your_turn", "尚未輪到此玩家")
    return game


def _require_own_revealed_piece(piece, player):
    if piece.is_captured:
        raise GameError("piece_captured", "棋子已被吃掉")
    if not piece.is_revealed:
        raise GameError("piece_hidden", "棋子尚未翻開")
    if piece.color != player.color:
        raise GameError("not_your_piece", "這不是你的棋子")


def _validate_position(x, y):
    try:
        x = int(x)
        y = int(y)
    except (TypeError, ValueError):
        raise GameError("invalid_position", "座標格式錯誤")
    if x < 0 or x >= BOARD_COLS or y < 0 or y >= BOARD_ROWS:
        raise GameError("invalid_position", "座標超出棋盤")
    return x, y


def _coerce_int(value, field_name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise GameError("invalid_request", f"{field_name} 格式錯誤")


def _piece_at(game_id, x, y):
    return Piece.query.filter_by(
        game_id=game_id, x=x, y=y, is_captured=False
    ).first()


def _is_adjacent(x1, y1, x2, y2):
    return abs(x1 - x2) + abs(y1 - y2) == 1


def _can_capture(game_id, attacker, target):
    if attacker.name in CANNON_NAMES:
        return _has_exactly_one_screen(game_id, attacker, target)
    if not _is_adjacent(attacker.x, attacker.y, target.x, target.y):
        return False
    if attacker.name in SOLDIER_NAMES and target.name in GENERAL_NAMES:
        return True
    if attacker.name in GENERAL_NAMES and target.name in SOLDIER_NAMES:
        return False
    return attacker.rank >= target.rank


def _has_exactly_one_screen(game_id, attacker, target):
    if attacker.x != target.x and attacker.y != target.y:
        return False
    if attacker.x == target.x:
        low, high = sorted([attacker.y, target.y])
        count = Piece.query.filter(
            Piece.game_id == game_id,
            Piece.is_captured.is_(False),
            Piece.x == attacker.x,
            Piece.y > low,
            Piece.y < high,
        ).count()
    else:
        low, high = sorted([attacker.x, target.x])
        count = Piece.query.filter(
            Piece.game_id == game_id,
            Piece.is_captured.is_(False),
            Piece.y == attacker.y,
            Piece.x > low,
            Piece.x < high,
        ).count()
    return count == 1


def _record_move(
    game_id,
    user_id,
    action_type,
    piece,
    from_x,
    from_y,
    to_x,
    to_y,
    captured_piece_id=None,
):
    db.session.add(
        Move(
            game_id=game_id,
            user_id=user_id,
            action_type=action_type,
            piece_id=piece.id,
            from_x=from_x,
            from_y=from_y,
            to_x=to_x,
            to_y=to_y,
            captured_piece_id=captured_piece_id,
        )
    )


def _serialize_move(move):
    return {
        "id": move.id,
        "user_id": move.user_id,
        "action_type": move.action_type,
        "piece_id": move.piece_id,
        "from_x": move.from_x,
        "from_y": move.from_y,
        "to_x": move.to_x,
        "to_y": move.to_y,
        "captured_piece_id": move.captured_piece_id,
        "created_at": move.created_at.isoformat(),
    }


def _generate_room_code():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        room_code = "".join(random.choice(alphabet) for _ in range(6))
        if not Game.query.filter_by(room_code=room_code).first():
            return room_code
