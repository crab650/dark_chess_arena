# Dark Chess Arena 暗棋對戰平台

本系統是一個利用 Web API 實作的暗棋對戰平台。玩家可以在瀏覽器中建立房間、分享房間代碼給另一位玩家加入，並透過 API 完成翻棋、移動、吃棋與查詢棋局狀態等操作。

專案後端使用 Flask 建立 REST API，資料透過 Flask-SQLAlchemy 儲存在 SQLite，前端則以 HTML、CSS 與 JavaScript 串接 API，提供可直接操作的暗棋棋盤介面。

## 功能特色

- 建立玩家名稱並保存玩家資訊
- 建立暗棋對戰房間，產生 6 碼房間代碼
- 第二位玩家可透過房間代碼加入遊戲
- 自動初始化 4 x 8 暗棋棋盤與雙方棋子
- 支援翻棋、移動、吃棋與回合切換
- 支援炮隔一子吃棋、兵卒與將帥的特殊吃法規則
- 顯示目前玩家顏色、遊戲狀態、目前回合與最近對戰紀錄
- 前端每 3 秒自動更新棋局狀態
- 使用 SQLite 儲存玩家、棋局、棋子與移動紀錄

## 技術架構

- 後端：Python、Flask
- 資料庫：SQLite
- ORM：Flask-SQLAlchemy
- 前端：HTML、CSS、JavaScript
- API 格式：JSON

## 專案結構

```text
.
├── app.py                     # Flask app 與 API 路由
├── database.py                # SQLAlchemy 初始化
├── models.py                  # 資料表模型
├── services.py                # 暗棋遊戲邏輯
├── requirements.txt           # Python 套件需求
├── run.bat                    # Windows 快速啟動腳本
├── DEPLOY_PYTHONANYWHERE.md   # PythonAnywhere 部署說明
├── static/
│   ├── game.js                # 前端棋局互動邏輯
│   └── style.css              # 前端樣式
└── templates/
    ├── index.html             # 首頁、建立與加入房間
    └── game.html              # 對戰棋盤頁面
```

## 安裝與執行

### 1. 安裝套件

```bash
pip install -r requirements.txt
```

### 2. 啟動伺服器

```bash
python app.py
```

啟動後在瀏覽器開啟：

```text
http://127.0.0.1:5000/
```

Windows 使用者也可以直接執行：

```bat
run.bat
```

## 使用方式

1. 第一位玩家在首頁輸入玩家名稱，按下「建立房間」。
2. 系統會建立棋局並顯示房間代碼。
3. 第二位玩家回到首頁，輸入玩家名稱與房間代碼，按下「加入房間」。
4. 兩位玩家進入同一棋局後，系統會隨機決定先手。
5. 玩家輪流翻棋、移動或吃棋。
6. 當其中一方棋子全數被吃掉時，遊戲結束並判定勝方。

## 遊戲規則摘要

- 棋盤大小為 4 列 x 8 行。
- 未翻開的棋子只能執行翻棋。
- 已翻開且屬於自己的棋子可以移動或吃棋。
- 一般棋子每次只能上下左右移動一格。
- 一般吃棋需上下左右相鄰，且攻方階級需大於或等於守方。
- 兵、卒可以吃將、帥。
- 將、帥不能吃兵、卒。
- 炮、包吃棋時需與目標位於同一直線，且中間剛好隔一顆棋子。

## API 說明

### 建立玩家

```http
POST /api/users
Content-Type: application/json

{
  "username": "Player 1"
}
```

回傳：

```json
{
  "user_id": 1,
  "username": "Player 1"
}
```

### 建立房間

```http
POST /api/games
Content-Type: application/json

{
  "user_id": 1
}
```

回傳：

```json
{
  "game_id": 1,
  "room_code": "A8K2QZ",
  "status": "waiting",
  "color": "red"
}
```

### 加入房間

```http
POST /api/games/{room_code}/join
Content-Type: application/json

{
  "user_id": 2
}
```

### 查詢棋局狀態

```http
GET /api/games/{game_id}?user_id={user_id}
```

### 翻棋

```http
POST /api/games/{game_id}/reveal
Content-Type: application/json

{
  "user_id": 1,
  "piece_id": 10
}
```

### 移動棋子

```http
POST /api/games/{game_id}/move
Content-Type: application/json

{
  "user_id": 1,
  "piece_id": 10,
  "to_x": 3,
  "to_y": 2
}
```

### 吃棋

```http
POST /api/games/{game_id}/capture
Content-Type: application/json

{
  "user_id": 1,
  "piece_id": 10,
  "target_piece_id": 18
}
```

## 資料庫

系統使用 SQLite，Flask 啟動時會自動建立資料表。預設資料庫位置為：

```text
instance/dark_chess.db
```

若刪除此檔案，玩家、棋局與對戰紀錄也會一併消失。

## 部署

本專案可部署至 PythonAnywhere。完整部署流程請參考：

```text
DEPLOY_PYTHONANYWHERE.md
```

## 套件需求

```text
Flask
Flask-SQLAlchemy
```
