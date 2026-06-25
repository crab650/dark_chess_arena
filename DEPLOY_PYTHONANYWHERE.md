# PythonAnywhere 部署步驟

以下假設你的 PythonAnywhere 帳號是 `yourusername`，專案放在：

```text
/home/yourusername/dark_chess_arena
```

請把 `yourusername` 換成你的帳號。

## 1. 上傳專案

做法擇一：

### 方法 A：用 PythonAnywhere Files 頁面上傳

把整個專案資料夾上傳到：

```text
/home/yourusername/dark_chess_arena
```

### 方法 B：用 git

如果你有放到 GitHub，可以在 PythonAnywhere Bash console 執行：

```bash
cd ~
git clone 你的-git-repo-url dark_chess_arena
```

## 2. 建立 virtualenv

在 PythonAnywhere 開 Bash console：

```bash
mkvirtualenv --python=/usr/bin/python3.13 dark-chess-env
cd ~/dark_chess_arena
pip install -r requirements.txt
```

之後如果要重新進入這個環境：

```bash
workon dark-chess-env
```

## 3. 建立 Web App

1. 到 PythonAnywhere 的 `Web` 頁面
2. 按 `Add a new web app`
3. 選 `Manual configuration`
4. Python 版本選跟 virtualenv 一樣的版本，例如 `Python 3.13`
5. 建立完成後，在 `Virtualenv` 欄位填：

```text
/home/yourusername/.virtualenvs/dark-chess-env
```

## 4. 設定 WSGI

在 `Web` 頁面點 WSGI configuration file，清掉 Flask 範例區塊，改成：

```python
import sys

path = "/home/yourusername/dark_chess_arena"
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
```

注意：

* `yourusername` 要換成你的 PythonAnywhere 帳號
* 不要在 WSGI 裡呼叫 `app.run()`
* 本專案的 `app.run()` 已經放在 `if __name__ == "__main__"` 裡，PythonAnywhere 匯入時不會執行它

## 5. 設定 Static Files

在 `Web` 頁面的 `Static files` 加一筆：

```text
URL:       /static/
Directory: /home/yourusername/dark_chess_arena/static
```

## 6. Reload

回到 `Web` 頁面，按 `Reload`。

打開：

```text
https://yourusername.pythonanywhere.com/
```

## 7. 更新程式

之後每次更新程式後：

```bash
cd ~/dark_chess_arena
git pull
workon dark-chess-env
pip install -r requirements.txt
```

然後回 `Web` 頁面按 `Reload`。

## SQLite 位置

本專案使用 SQLite。部署後資料庫會由 Flask 建立在專案的 `instance/dark_chess.db`。如果你刪掉這個檔案，遊戲資料也會一起消失。
