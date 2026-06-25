from datetime import datetime

try:
    from .database import db
except ImportError:
    from database import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class Game(db.Model):
    __tablename__ = "games"

    id = db.Column(db.Integer, primary_key=True)
    room_code = db.Column(db.String(8), nullable=False, unique=True, index=True)
    status = db.Column(db.String(20), nullable=False, default="waiting")
    current_turn_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    red_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    black_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    winner_user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class GamePlayer(db.Model):
    __tablename__ = "game_players"

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey("games.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    color = db.Column(db.String(10), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("game_id", "user_id", name="uq_game_player_user"),
    )


class Piece(db.Model):
    __tablename__ = "pieces"

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey("games.id"), nullable=False)
    color = db.Column(db.String(10), nullable=False)
    name = db.Column(db.String(10), nullable=False)
    rank = db.Column(db.Integer, nullable=False)
    x = db.Column(db.Integer, nullable=False)
    y = db.Column(db.Integer, nullable=False)
    is_revealed = db.Column(db.Boolean, nullable=False, default=False)
    is_captured = db.Column(db.Boolean, nullable=False, default=False)


class Move(db.Model):
    __tablename__ = "moves"

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey("games.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action_type = db.Column(db.String(20), nullable=False)
    piece_id = db.Column(db.Integer, db.ForeignKey("pieces.id"))
    from_x = db.Column(db.Integer)
    from_y = db.Column(db.Integer)
    to_x = db.Column(db.Integer)
    to_y = db.Column(db.Integer)
    captured_piece_id = db.Column(db.Integer, db.ForeignKey("pieces.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
