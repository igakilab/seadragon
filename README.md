## セットアップ
### 必要なもの
- Python 3.11（3.11.9で動作確認済み）
- Git
- Windowsで動作確認しています
- 外部ライブラリは `requirements.txt` でまとめてインストールします

### 手順
※ 以降の操作はターミナル（PowerShell）で行ってください。

1. リポジトリをクローンします。
```
git clone https://github.com/kumashun12/quiz-game.git
cd quiz-game-copy
```

2. Pythonのバージョンを確認します。
```
python --version
```
`Python 3.11.x` と表示されればOKです。

3. 仮想環境を作って有効にします。
```
python -m venv .venv
.venv\Scripts\Activate.ps1
```
行頭に `(.venv)` と表示されれば有効になっています。

4. ライブラリをインストールします。
```
pip install -r requirements.txt
```
※ ライブラリを1つずつ `pip install` しないでください。バージョンがずれて動かなくなることがあります。

5. 実行します。
```
python main.py
```
タイトル画面が表示され、Enterキーでゲームが始まればOKです。

### PythonとGitのインストール（Windows）
1. **Python 3.11**：[https://www.python.org/downloads/release/python-3119/](https://www.python.org/downloads/release/python-3119/)
   - ページ下部の「Windows installer (64-bit)」をダウンロードします。
   - インストーラの最初の画面で **「Add python.exe to PATH」にチェックを入れてから** 「Install Now」を押してください。
   - ※ mediapipeを使うため、Python 3.11で動作確認しています。別のバージョンでは動かない可能性があります。
2. **Git**：[https://git-scm.com/](https://git-scm.com/)

インストールしたら、**ターミナルを開き直してから**、次のコマンドでバージョンが表示されるか確認してください。
```
python --version
git --version
```

※ Gitを使わない場合は、GitHubのページの「Code」→「Download ZIP」でダウンロードし、解凍したフォルダで実行することもできます。

### うまく動かない場合
**`python` と打つと Microsoft Store が開く／`Python` とだけ表示される**
- 設定 → アプリ → アプリの詳細設定 → アプリ実行エイリアス で、`python.exe` と `python3.exe` をオフにしてください。
- それでも動かない場合は、`py` コマンドで仮想環境を作ってください。
```
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

**`Activate.ps1` でスクリプト実行のエラーが出る**
- 次のコマンドを実行してから、もう一度有効化してください。
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**それでもわからない場合**
- [Python公式ドキュメント（仮想環境とパッケージ）](https://docs.python.org/ja/3/tutorial/venv.html) を参考にしてください。



## 起動のしかた（2回目以降）
インストールが終わったら、次の手順でゲームを起動します。

1. ダウンロード（コピー）したフォルダに移動します。
```
cd quiz-game
```
※ 別の場所にいる場合は、フォルダの場所を指定してください（例：`cd C:\Users\<ユーザー名>\Desktop\quiz-game`）。

2. 仮想環境に入ります。
```
.venv\Scripts\Activate.ps1
```
行頭に `(.venv)` と表示されれば入れています。

3. ゲームを起動します。
```
python main.py
```
タイトル画面が表示されたら、Enterキーでゲームが始まります。

## 遊び方
- 選択肢は、**カメラにマーカー画像をかざして**選びます。
- マーカー画像は、ダウンロードしたフォルダの中の `assets/marker` に入っています。
- 画像を印刷するか、スマートフォンなどの画面に表示して、パソコンのカメラにかざしてください。

※ カメラ付きのパソコン（または外付けのWebカメラ）が必要です。