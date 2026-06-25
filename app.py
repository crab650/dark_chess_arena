from flask import Flask, jsonify, render_template, request

try:
    from .database import db
    from .services import (
        GameError,
        capture_piece,
        create_game,
        create_user,
        get_game_state,
        join_game,
        move_piece,
        reveal_piece,
    )
except ImportError:
    from database import db
    from services import (
        GameError,
        capture_piece,
        create_game,
        create_user,
        get_game_state,
        join_game,
        move_piece,
        reveal_piece,
    )


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///dark_chess.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    with app.app_context():
        try:
            from .models import Game, GamePlayer, Move, Piece, User  # noqa: F401
        except ImportError:
            from models import Game, GamePlayer, Move, Piece, User  # noqa: F401

        db.create_all()

    @app.errorhandler(GameError)
    def handle_game_error(error):
        return jsonify({"error": error.code, "message": str(error)}), error.status_code

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"error": "not_found", "message": "找不到指定資源"}), 404

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/game/<int:game_id>")
    def game_page(game_id):
        return render_template("game.html", game_id=game_id)

    @app.post("/api/users")
    def api_create_user():
        data = request.get_json(silent=True) or {}
        user = create_user(data.get("username", ""))
        return jsonify({"user_id": user.id, "username": user.username})

    @app.post("/api/games")
    def api_create_game():
        data = request.get_json(silent=True) or {}
        game, player = create_game(data.get("user_id"))
        return jsonify(
            {
                "game_id": game.id,
                "room_code": game.room_code,
                "status": game.status,
                "color": player.color,
            }
        )

    @app.post("/api/games/<room_code>/join")
    def api_join_game(room_code):
        data = request.get_json(silent=True) or {}
        game, player = join_game(room_code, data.get("user_id"))
        return jsonify(
            {
                "game_id": game.id,
                "room_code": game.room_code,
                "status": game.status,
                "color": player.color,
            }
        )

    @app.get("/api/games/<int:game_id>")
    def api_get_game(game_id):
        user_id = request.args.get("user_id", type=int)
        return jsonify(get_game_state(game_id, user_id))

    @app.post("/api/games/<int:game_id>/reveal")
    def api_reveal_piece(game_id):
        data = request.get_json(silent=True) or {}
        return jsonify(reveal_piece(game_id, data.get("user_id"), data.get("piece_id")))

    @app.post("/api/games/<int:game_id>/move")
    def api_move_piece(game_id):
        data = request.get_json(silent=True) or {}
        return jsonify(
            move_piece(
                game_id,
                data.get("user_id"),
                data.get("piece_id"),
                data.get("to_x"),
                data.get("to_y"),
            )
        )

    @app.post("/api/games/<int:game_id>/capture")
    def api_capture_piece(game_id):
        data = request.get_json(silent=True) or {}
        return jsonify(
            capture_piece(
                game_id,
                data.get("user_id"),
                data.get("piece_id"),
                data.get("target_piece_id"),
            )
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
