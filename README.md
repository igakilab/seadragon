## セットアップ
### 必要なもの
- Python 3.11（3.11.9で動作確認済み）
  - mediapipe などのライブラリが 3.11 で動くバージョンに固定されているため、3.11 を使ってください。
  - ほかのバージョン（3.15 など）が入っていても、アンインストールする必要はありません。3.11 を追加でインストールしてください。
- Git（または GitHub Desktop）
- Git または GitHub Desktop（なくても、ZIPでダウンロードすれば大丈夫です）
- Windowsで動作確認しています

### 手順
※ 以降の操作はターミナル（PowerShell）で行ってください。

1. Python 3.11 が入っているか確認します。
```
py -3.11 --version
```
`Python 3.11.x` と表示されればOKです。エラーになった場合は、下の「Python 3.11 のインストール」を先に行ってください。

2. ゲームのファイルをダウンロードして、フォルダに移動します。次のどちらかの方法でダウンロードしてください。

**A. Gitを使う場合**
```
git clone https://github.com/igakilab/seadragon.git
cd seadragon
```
※ GitHub Desktop の「File」→「Clone repository」でもダウンロードできます。

**B. Gitを使わない場合（ZIPでダウンロード）**
1. GitHubのリポジトリのページで、緑の「Code」ボタン →「Download ZIP」を押します。
2. ダウンロードしたZIPファイルを右クリック →「すべて展開」で解凍します。
3. 解凍したフォルダの中に移動します。
```
cd <解凍したフォルダの場所>
```
※ フォルダ名は `seadragon-main` のようになります。
※ 解凍すると、フォルダの中にもう1つ同じ名前のフォルダができることがあります。**`main.py` が入っているフォルダ**に移動してください。
※ ZIPのまま（解凍せずに）実行することはできません。

手順3以降は、AとBのどちらでも同じです。

3. Python 3.11 を指定して仮想環境を作ります。
```
py -3.11 -m venv .venv
```

4. 仮想環境に入って、バージョンを確認します。
```
.venv\Scripts\Activate.ps1
python --version
```
**`Python 3.11.x` と表示されることを必ず確認してください。** 行頭に `(.venv)` と表示されていれば、仮想環境に入れています。

5. ライブラリをインストールします。
```
python -m pip install -r requirements.txt
```
※ ライブラリを1つずつ `pip install` しないでください。バージョンがずれて動かなくなることがあります。

6. 実行します。
```
python main.py
```
タイトル画面が表示され、Enterキーでゲームが始まればOKです。

### Python 3.11 のインストール（Windows）
1. [Python 3.11.9 のページ](https://www.python.org/downloads/release/python-3119/) の下部から「Windows installer (64-bit)」をダウンロードします。
2. インストーラの最初の画面で **「Add python.exe to PATH」にチェックを入れてから** 「Install Now」を押します。
3. ターミナルを開き直して、`py -3.11 --version` で確認します。

## 起動のしかた（2回目以降）
```
cd seadragon
.venv\Scripts\Activate.ps1
python main.py
```
※ ターミナルを開き直したときは、毎回 `Activate.ps1` で仮想環境に入ってください。入っていないと、別のバージョンの Python で実行されてしまいます。

## 遊び方
- 選択肢は、**カメラにマーカー画像をかざして**選びます。
- マーカー画像は `assets/marker` フォルダに入っています。
- 画像を印刷するか、スマートフォンなどの画面に表示して、カメラにかざしてください。

## うまく動かない場合
**`python --version` で 3.11 以外が表示される**
- 仮想環境に入れていない可能性があります。`.venv\Scripts\Activate.ps1` を実行してから、もう一度確認してください。
- それでも 3.11 にならない場合は、`.venv` フォルダを削除して、手順3からやり直してください。

**`Activate.ps1` でスクリプト実行のエラーが出る**
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
を実行してから、もう一度実行してください。

**`py -3.11` でエラーになる**
- Python 3.11 が入っていません。「Python 3.11 のインストール」を行ってください。
- 3.11 を入れたのにエラーになる場合は、場所を直接指定して仮想環境を作ってください。


**`pip install` で `Preparing metadata ... error` や `ResolutionImpossible` が出る**
- 3.11 以外の Python でインストールしている可能性が高いです。`python --version` を確認してください。

**フォルダをコピー・移動したら動かなくなった**
- 仮想環境は、作った場所でしか使えません。`.venv` フォルダを削除して、手順3から作り直してください。

**`python` と打つと Microsoft Store が開く**
- 設定 → アプリ → アプリの詳細設定 → アプリ実行エイリアス で、`python.exe` と `python3.exe` をオフにしてください。