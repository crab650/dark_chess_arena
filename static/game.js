const root = document.querySelector(".game-shell");
const gameId = Number(root.dataset.gameId);
const userId = Number(localStorage.getItem("darkChessUserId"));
const boardEl = document.querySelector("#board");
const messageEl = document.querySelector("#message");
const hintEl = document.querySelector("#hint");
const movesEl = document.querySelector("#moves");
const roomCodeEl = document.querySelector("#room-code");
const yourColorEl = document.querySelector("#your-color");
const turnLabelEl = document.querySelector("#turn-label");
const statusEl = document.querySelector("#game-status");
const apiBase = window.DARK_CHESS_API_BASE || "";

let state = null;
let selectedPiece = null;

if (!userId) {
  messageEl.textContent = "找不到玩家資料，請回首頁重新進入。";
}

async function api(path, options = {}) {
  const res = await fetch(`${apiBase}${path}`, {
    headers: {"Content-Type": "application/json"},
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.message || "操作失敗");
  }
  return data;
}

async function refresh() {
  if (!userId) return;
  try {
    state = await api(`/api/games/${gameId}?user_id=${userId}`);
    render();
  } catch (error) {
    messageEl.textContent = error.message;
  }
}

function render() {
  roomCodeEl.textContent = state.room_code;
  yourColorEl.textContent = colorLabel(state.your_color);
  statusEl.textContent = statusLabel(state.status);
  turnLabelEl.textContent = turnLabel();
  renderBoard();
  renderMoves();
}

function renderBoard() {
  boardEl.innerHTML = "";
  for (const item of state.board) {
    const cell = document.createElement("button");
    cell.type = "button";
    cell.className = "cell";
    cell.dataset.x = item.x;
    cell.dataset.y = item.y;
    if (selectedPiece && selectedPiece.piece_id === item.piece_id) {
      cell.classList.add("selected");
    }

    if (item.is_empty) {
      const label = document.createElement("span");
      label.className = "empty-label";
      label.textContent = "空";
      cell.append(label);
    } else {
      const piece = document.createElement("span");
      piece.className = "piece";
      if (!item.is_revealed) {
        piece.classList.add("hidden");
        piece.textContent = "?";
      } else {
        piece.classList.add(item.color);
        piece.textContent = item.name;
      }
      cell.append(piece);
    }

    cell.addEventListener("click", () => handleCellClick(item));
    boardEl.append(cell);
  }
}

function renderMoves() {
  movesEl.innerHTML = "";
  if (!state.moves.length) {
    const li = document.createElement("li");
    li.textContent = "尚無紀錄";
    movesEl.append(li);
    return;
  }
  for (const move of state.moves) {
    const li = document.createElement("li");
    li.textContent = moveText(move);
    movesEl.append(li);
  }
}

async function handleCellClick(item) {
  messageEl.textContent = "";
  if (!state || state.status !== "playing") return;
  if (state.current_turn_user_id !== userId) {
    messageEl.textContent = "尚未輪到你。";
    return;
  }

  try {
    if (!item.is_empty && !item.is_revealed) {
      await doAction("reveal", {piece_id: item.piece_id});
      selectedPiece = null;
      return;
    }

    if (!selectedPiece) {
      if (canSelect(item)) {
        selectedPiece = item;
        hintEl.textContent = "選擇空格移動，或選擇對方棋子吃棋。";
        renderBoard();
      }
      return;
    }

    if (item.is_empty) {
      await doAction("move", {
        piece_id: selectedPiece.piece_id,
        to_x: item.x,
        to_y: item.y,
      });
      selectedPiece = null;
      return;
    }

    if (item.piece_id === selectedPiece.piece_id) {
      selectedPiece = null;
      hintEl.textContent = "選取棋子後可移動或吃棋；未翻開的棋可直接翻開。";
      renderBoard();
      return;
    }

    if (item.is_revealed && item.color !== selectedPiece.color) {
      await doAction("capture", {
        piece_id: selectedPiece.piece_id,
        target_piece_id: item.piece_id,
      });
      selectedPiece = null;
      return;
    }

    if (canSelect(item)) {
      selectedPiece = item;
      renderBoard();
    }
  } catch (error) {
    messageEl.textContent = error.message;
  }
}

function canSelect(item) {
  return (
    !item.is_empty &&
    item.is_revealed &&
    item.color === state.your_color
  );
}

async function doAction(action, payload) {
  const data = await api(`/api/games/${gameId}/${action}`, {
    method: "POST",
    body: JSON.stringify({user_id: userId, ...payload}),
  });
  state = data.game;
  hintEl.textContent = "選取棋子後可移動或吃棋；未翻開的棋可直接翻開。";
  render();
}

function colorLabel(color) {
  if (color === "red") return "紅方";
  if (color === "black") return "黑方";
  return "觀戰";
}

function statusLabel(status) {
  if (status === "waiting") return "等待玩家";
  if (status === "playing") return "遊戲中";
  if (status === "finished") return "已結束";
  return status || "-";
}

function turnLabel() {
  if (state.status === "waiting") return "等待第二位玩家";
  if (state.status === "finished") {
    if (!state.winner_user_id) return "平手";
    return state.winner_user_id === userId ? "你獲勝" : "對手獲勝";
  }
  if (state.current_turn_user_id === userId) return "輪到你";
  return "輪到對手";
}

function moveText(move) {
  const pos = `(${move.from_x},${move.from_y}) -> (${move.to_x},${move.to_y})`;
  if (move.action_type === "reveal") return `玩家 ${move.user_id} 翻開 ${pos}`;
  if (move.action_type === "move") return `玩家 ${move.user_id} 移動 ${pos}`;
  if (move.action_type === "capture") return `玩家 ${move.user_id} 吃棋 ${pos}`;
  return `玩家 ${move.user_id} ${move.action_type}`;
}

refresh();
setInterval(refresh, 3000);
