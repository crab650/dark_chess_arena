# 暗棋對戰平台系統規格書

## 1. 專案目標

建立一個可部署在 PythonAnywhere 的網頁版暗棋對戰平台。

系統支援：

* 建立房間
* 玩家加入房間
* 兩位玩家對戰
* 系統隨機洗棋並蓋住
* 玩家輪流翻棋、移動、吃棋
* 每次操作寫入資料庫
* 前端每 2～3 秒自動更新棋盤

---

## 2. 技術架構

### 後端

* Python
* Flask
* SQLite
* SQLAlchemy

### 前端

* HTML
* CSS
* JavaScript
* Fetch API

### 部署環境

* PythonAnywhere

---

## 3. 遊戲規則範圍

本系統先實作「基本暗棋規則」。

### 棋盤

暗棋棋盤為：

```text
4 行 x 8 列 = 32 格
```

### 棋子

紅方：

* 帥 x 1
* 仕 x 2
* 相 x 2
* 俥 x 2
* 傌 x 2
* 炮 x 2
* 兵 x 5

黑方：

* 將 x 1
* 士 x 2
* 象 x 2
* 車 x 2
* 馬 x 2
* 包 x 2
* 卒 x 5

---

## 4. 遊戲流程

```text
1. 建立房間
2. 玩家 A 進入
3. 玩家 B 進入
4. 系統隨機洗棋並全部蓋住
5. 玩家輪流操作
6. 可執行翻棋、移動、吃棋
7. 每次操作寫入資料庫
8. 前端每 2～3 秒呼叫 API 更新棋盤
9. 一方無棋或無法繼續時判定勝負
```

---

## 5. 資料庫設計

### 5.1 users

儲存玩家資料。

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 5.2 games

儲存房間與遊戲狀態。

```sql
CREATE TABLE games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_code TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'waiting',
    current_turn_user_id INTEGER,
    red_user_id INTEGER,
    black_user_id INTEGER,
    winner_user_id INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

status 可用值：

```text
waiting   等待玩家
playing   遊戲中
finished  已結束
```

### 5.3 game_players

儲存玩家與房間關係。

```sql
CREATE TABLE game_players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    color TEXT,
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

color 可用值：

```text
red
black
```

### 5.4 pieces

儲存每顆棋子的狀態。

```sql
CREATE TABLE pieces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL,
    color TEXT NOT NULL,
    name TEXT NOT NULL,
    rank INTEGER NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    is_revealed INTEGER NOT NULL DEFAULT 0,
    is_captured INTEGER NOT NULL DEFAULT 0
);
```

rank 建議：

```text
將/帥 = 7
士/仕 = 6
象/相 = 5
車/俥 = 4
馬/傌 = 3
包/炮 = 2
卒/兵 = 1
```

### 5.5 moves

儲存每一步操作紀錄。

```sql
CREATE TABLE moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    action_type TEXT NOT NULL,
    piece_id INTEGER,
    from_x INTEGER,
    from_y INTEGER,
    to_x INTEGER,
    to_y INTEGER,
    captured_piece_id INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

action_type 可用值：

```text
reveal
move
capture
```

---

## 6. API 設計

### 6.1 建立使用者

```http
POST /api/users
```

Request:

```json
{
  "username": "Honda"
}
```

Response:

```json
{
  "user_id": 1,
  "username": "Honda"
}
```

---

### 6.2 建立房間

```http
POST /api/games
```

Request:

```json
{
  "user_id": 1
}
```

Response:

```json
{
  "game_id": 1,
  "room_code": "A8K2QZ",
  "status": "waiting"
}
```

---

### 6.3 加入房間

```http
POST /api/games/{room_code}/join
```

Request:

```json
{
  "user_id": 2
}
```

Response:

```json
{
  "game_id": 1,
  "status": "playing",
  "color": "black"
}
```

當第二位玩家加入後：

* 系統分配紅黑方
* 建立 32 顆棋
* 隨機放置在 4 x 8 棋盤
* 全部棋子 is_revealed = 0
* 設定 current_turn_user_id

---

### 6.4 取得遊戲狀態

```http
GET /api/games/{game_id}
```

Response:

```json
{
  "game_id": 1,
  "status": "playing",
  "current_turn_user_id": 1,
  "winner_user_id": null,
  "board": [
    {
      "x": 0,
      "y": 0,
      "piece_id": 1,
      "is_revealed": false,
      "color": null,
      "name": null
    }
  ]
}
```

未翻開的棋子不可回傳 color、name、rank。

---

### 6.5 翻棋

```http
POST /api/games/{game_id}/reveal
```

Request:

```json
{
  "user_id": 1,
  "piece_id": 5
}
```

規則：

* 必須是目前回合玩家
* 棋子必須存在
* 棋子尚未翻開
* 翻開後切換回合
* 寫入 moves 紀錄

---

### 6.6 移動棋子

```http
POST /api/games/{game_id}/move
```

Request:

```json
{
  "user_id": 1,
  "piece_id": 5,
  "to_x": 1,
  "to_y": 2
}
```

規則：

* 必須是目前回合玩家
* 棋子必須已翻開
* 棋子必須屬於該玩家顏色
* 目標格必須為空
* 一般棋子只能上下左右移動一格
* 移動後切換回合
* 寫入 moves 紀錄

---

### 6.7 吃棋

```http
POST /api/games/{game_id}/capture
```

Request:

```json
{
  "user_id": 1,
  "piece_id": 5,
  "target_piece_id": 9
}
```

規則：

* 必須是目前回合玩家
* 攻擊棋子必須已翻開
* 目標棋子必須已翻開
* 攻擊棋子必須屬於目前玩家
* 目標棋子必須屬於對方
* 一般棋子只能吃上下左右一格的敵方棋子
* rank 大者可吃 rank 小者
* 相同 rank 可互吃
* 兵/卒可吃將/帥
* 將/帥不可吃兵/卒
* 炮/包吃棋時必須隔一顆棋
* 吃棋後將目標棋子 is_captured = 1
* 攻擊棋子移動到目標位置
* 切換回合
* 寫入 moves 紀錄

---

## 7. 前端畫面

### 7.1 首頁

功能：

* 輸入玩家名稱
* 建立房間
* 輸入房間代碼加入房間

### 7.2 遊戲畫面

顯示：

* 房間代碼
* 玩家顏色
* 目前輪到誰
* 4 x 8 棋盤
* 棋子狀態
* 操作提示
* 對戰紀錄

### 7.3 棋盤顯示

未翻開：

```text
?
```

已翻開：

```text
紅帥
黑車
紅兵
```

空格：

```text
空白
```

---

## 8. 前端輪詢更新

前端每 2～3 秒呼叫：

```http
GET /api/games/{game_id}
```

JavaScript 範例邏輯：

```javascript
setInterval(async () => {
  const res = await fetch(`/api/games/${gameId}`);
  const data = await res.json();
  renderBoard(data.board);
}, 3000);
```

---

## 9. 後端核心函式

請實作以下服務函式：

```python
create_user(username)
create_game(user_id)
join_game(room_code, user_id)
initialize_pieces(game_id)
get_game_state(game_id, user_id)
reveal_piece(game_id, user_id, piece_id)
move_piece(game_id, user_id, piece_id, to_x, to_y)
capture_piece(game_id, user_id, piece_id, target_piece_id)
switch_turn(game_id)
check_winner(game_id)
```

---

## 10. 專案目錄建議

```text
dark_chess_arena/
├── app.py
├── models.py
├── services.py
├── database.py
├── requirements.txt
├── static/
│   ├── style.css
│   └── game.js
└── templates/
    ├── index.html
    └── game.html
```

---

## 11. requirements.txt

```txt
Flask
Flask-SQLAlchemy
```

---

## 12. 開發順序

請依照以下順序完成：

```text
1. 建立 Flask 專案
2. 建立 SQLite 資料庫
3. 建立 users / games / game_players / pieces / moves
4. 完成建立使用者
5. 完成建立房間
6. 完成加入房間
7. 完成初始化 32 顆暗棋
8. 完成取得棋盤狀態 API
9. 完成翻棋
10. 完成移動
11. 完成吃棋
12. 完成勝負判斷
13. 完成前端棋盤畫面
14. 完成每 3 秒自動更新
15. 測試部署到 PythonAnywhere
```

---

## 13. MVP 驗收條件

第一版完成後，必須可以做到：

* 玩家 A 建立房間
* 玩家 B 輸入房間代碼加入
* 系統自動洗棋
* 棋盤顯示 32 顆未翻開棋子
* 玩家輪流翻棋
* 玩家可以移動自己的棋子
* 玩家可以吃對方棋子
* 每一步都有紀錄
* 重新整理網頁後遊戲狀態不會消失
* 兩位玩家畫面可透過輪詢同步更新

---

## 14. 注意事項

* 不使用 WebSocket，先用輪詢即可。
* 不需要會員登入系統，第一版只用 username。
* 不要把未翻開棋子的名稱回傳給前端。
* 所有遊戲規則必須由後端判斷，不能只靠前端。
* 每一步操作都要驗證是否輪到該玩家。
* 每一步操作都要寫入 moves。
* 若遊戲 status = finished，禁止再操作。
