
"""game.py"""
import json
import random
 
MISS_IS_GAMEOVER = True    # False にすると間違えても先に進む
USE_DIFFICULTY   = False   # True に戻すと難易度選択画面が復活する
 
SUSPENSE_DUR  = 2.0        # 締め切ってから次に進むまでの「溜め」（秒）
FEEDBACK_OK   = 1.5        # 正解の表示時間（秒）
FEEDBACK_NG   = 2.0        # 不正解の表示時間（今は使われない。不正解は即 result）
MOVING_DUR    = 1.5        # 場面転換の長さ
FALL_DUR      = 2.0        # 滝を落ちる演出の長さ
FALL_RATE     = 0.125      # 正解したとき滝ルートになる確率。1プレイに3回抽選するので
                           # 0.125 でだいたい3プレイに1回になる
FALL_ONCE     = True       # 1プレイに1回までにする
RESULT_CLEAR  = 1.5        # CLEAR の登場アニメの長さ
RESULT_OVER   = 3.2        # GAME OVER の演出の長さ（突進→衝突→沈没→答え合わせ）
TITLE_ZOOM    = 10.0       # タイトル背景がズームしきるまでの秒数
 
VOTE_WINDOW   = 1.0        # 時間切れ前の何秒間の投票を集計するか
                           # （1フレームだけ見るとカメラの揺らぎで結果が変わる）
 
CLEAR_BG      = "clear.png"
DEADEND_BG    = "deadend.png"
GOAL_LABEL    = "宝の神殿"
 
GENRES = [
    {"id": "all",       "label": "1. すべて"},
    {"id": "生き物",    "label": "2. 生き物"},
    {"id": "地理",      "label": "3. 地理"},
    {"id": "音楽",      "label": "4. 音楽"},
    {"id": "情報",      "label": "5. 情報"},
    {"id": "アニメ",    "label": "6. アニメ"},
    {"id": "ポケモン",  "label": "7. ポケモン"},
    {"id": "ONE PIECE", "label": "8. ONE PIECE"},
]
 
DIFFICULTIES = [
    {"id": "子供向け", "label": "1. こども向け"},
    {"id": "一般",     "label": "2. 一般"},
    {"id": "専門",     "label": "3. 専門"},
]
 
_questions = []
_filtered  = []            # ジャンル・難易度で絞ったあとの問題
_nodes     = {}
_start     = None
_max_depth = 0
_order     = []            # 各深さに割り当てる問題のインデックス
 
_state = {}
_votes = {}                # 投票の蓄積
 
 
def load_questions(path):
    global _questions
    with open(path, encoding="utf-8") as f:
        _questions = json.load(f)
 
 
def load_routes(path):
    global _nodes, _start, _max_depth
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    _nodes = data["nodes"]
    _start = data["start"]
    _max_depth = _depth_of(_start)
    _validate()
 
 
def _depth_of(name):
    nxt = _nodes[name].get("next")
    if not nxt:
        return 1
    return 1 + max(_depth_of(nxt["left"]), _depth_of(nxt["right"]))
 
 
def _validate():
    """routes.json の参照切れを起動時に見つける"""
    for name, nd in _nodes.items():
        nxt = nd.get("next")
        if not nxt:
            continue
        for side in ("left", "right"):
            if nxt[side] not in _nodes:
                raise ValueError(f"routes.json: ノード '{name}' の {side} が指す "
                                 f"'{nxt[side]}' が存在しません")
    if _start not in _nodes:
        raise ValueError(f"routes.json: start '{_start}' が存在しません")
 
 
def judge(left, right, total):
    if total <= 0:
        return "none"
    if left > total / 2:
        return "left"
    if right > total / 2:
        return "right"
    return "none"
 
 
def _node():
    return _nodes[_state["node"]]
 
 
def _question():
    return _filtered[_order[_state["depth"]]]
 
 
def _apply_filter():
    """選ばれたジャンル（と難易度）で問題を絞る。0件なら全問に戻す"""
    global _filtered
    genre, diff = _state.get("genre"), _state.get("difficulty")
    _filtered = [q for q in _questions
                 if (genre == "all" or q.get("genre") == genre)
                 and (not USE_DIFFICULTY or q.get("difficulty") == diff)]
    if not _filtered:
        _filtered = list(_questions)
 
 
def _reset():
    _state.clear()
    _state.update(scene="title", node=None, depth=0, path=[], next_node=None,
                  timer=0.0, time_left=0.0, total_time=0.0,
                  reached=0, is_clear=False,
                  judge_result=None, answer_side=None, locked_total=1,
                  final_left=0, final_right=0,
                  chosen_side="none", chosen_text="", at_goal=False,
                  fell=False, genre=None, difficulty=None)
    _votes.clear()
    _votes.update(left=0, right=0, frames=0)
 
 
def _start_game(votes):
    global _order
    _apply_filter()
    n = len(_filtered)
    if n >= _max_depth:
        _order = random.sample(range(n), _max_depth)
    else:                                   # 問題が足りないときは重複を許す
        _order = [random.randrange(n) for _ in range(_max_depth)]
    _state.update(scene="question", node=_start, depth=0,
                  path=[_nodes[_start].get("label", _start)],
                  timer=0.0, total_time=0.0, reached=0, is_clear=False,
                  judge_result=None, answer_side=None, at_goal=False,
                  chosen_side="none", chosen_text="", fell=False,
                  locked_total=max(votes.get("total", 0), 1))
    _state["time_left"] = _question().get("time_limit", 10.0)
    _clear_votes()
 
 
def _clear_votes():
    _votes.update(left=0, right=0, frames=0)
 
 
def _decide():
    """蓄積した投票から左右を決める"""
    if _votes["frames"] > 0:
        return judge(_votes["left"], _votes["right"],
                     _state["locked_total"] * _votes["frames"])
    return "none"
 
 
def _goal_bg():
    return _node().get("clear_bg", CLEAR_BG)
 
 
def _deadend_bg():
    return _node().get("deadend_bg", DEADEND_BG)
 
 
def _correct_text():
    q = _question()
    return q.get("choice1", "") if q.get("answer") == "choice1" else q.get("choice2", "")
 
 
def _explain():
    return _question().get("explain", "")
 
 
def _arrive():
    """移動（または落下）が終わって次の場所に着いたときの処理"""
    s = _state
    if s["next_node"] is None:
        s["path"].append(GOAL_LABEL)
        s["at_goal"] = True
    else:
        s["node"] = s["next_node"]
        s["path"].append(_node().get("label", s["node"]))
    # 着いてから正誤を見せる（depth はまだ進めない）
    s.update(scene="feedback", timer=0.0)
 
 
def _to_result(is_clear):
    _state.update(scene="result", timer=0.0, is_clear=is_clear)
 
 
def update(votes, keys, dt):
    if not _nodes:
        raise RuntimeError(
            "routes.json が読み込まれていません。"
            "main.py で game.load_routes('routes.json') を呼んでください")
    if not _questions:
        raise RuntimeError(
            "questions.json が読み込まれていません。"
            "main.py で game.load_questions('questions.json') を呼んでください")
 
    s = _state
    if not s:
        _reset()
 
    scene = s["scene"]
 
    if scene == "title":
        s["timer"] += dt
        if "ENTER" in keys:
            s.update(scene="select_genre", timer=0.0)
 
    elif scene == "select_genre":
        s["timer"] += dt
        if "ESC" in keys:
            s.update(scene="title", timer=0.0)
        else:
            for k in keys:
                if k.isdigit() and 1 <= int(k) <= len(GENRES):
                    s["genre"] = GENRES[int(k) - 1]["id"]
                    if USE_DIFFICULTY:
                        s.update(scene="select_difficulty", timer=0.0)
                    else:
                        _start_game(votes)
                    break
 
    elif scene == "select_difficulty":
        s["timer"] += dt
        if "ESC" in keys:
            s.update(scene="select_genre", timer=0.0)
        else:
            for k in keys:
                if k.isdigit() and 1 <= int(k) <= len(DIFFICULTIES):
                    s["difficulty"] = DIFFICULTIES[int(k) - 1]["id"]
                    _start_game(votes)
                    break
 
    elif scene == "question":
        s["time_left"]  -= dt
        s["total_time"] += dt
 
        if s["time_left"] <= VOTE_WINDOW:          # 締め切り直前の投票を蓄積
            _votes["left"]  += votes.get("left", 0)
            _votes["right"] += votes.get("right", 0)
            _votes["frames"] += 1
 
        if s["time_left"] <= 0:
            q = _question()
            ans = _decide()
            correct = ((ans == "left"  and q["answer"] == "choice1") or
                       (ans == "right" and q["answer"] == "choice2"))
            s["chosen_side"] = ans                 # "left"/"right"/"none"
            s["chosen_text"] = (q.get("choice1", "") if ans == "left" else
                                q.get("choice2", "") if ans == "right" else "？")
            s["answer_side"]  = "left" if q["answer"] == "choice1" else "right"
            s["judge_result"] = "correct" if correct else "wrong"
            if correct:
                s["reached"] += 1
            # 締め切り後もカメラは動くので、この時点の票数を固定する
            n = max(_votes["frames"], 1)
            s["final_left"]  = round(_votes["left"]  / n)
            s["final_right"] = round(_votes["right"] / n)
            s.update(scene="suspense", timer=0.0)
 
        if "ESC" in keys:
            _reset()
 
    elif scene == "suspense":
        s["timer"] += dt
        if s["timer"] >= SUSPENSE_DUR:
            if s["judge_result"] != "correct" and MISS_IS_GAMEOVER:
                _to_result(False)                  # 不正解 → 進まずそのまま壁へ
            else:
                nxt  = _node().get("next")
                side = s["chosen_side"]
                if nxt and side in ("left", "right"):
                    s["next_node"] = nxt[side]
                else:
                    s["next_node"] = None          # 葉で正解 → ゴールへ
                # 正解なのに滝から落ちる。ゴール前では出さない
                if (s["next_node"] is not None and not s["fell"]
                        and _node().get("fall", True)   # 海など滝が不自然な場所を除く
                        and random.random() < FALL_RATE):
                    if FALL_ONCE:
                        s["fell"] = True
                    s.update(scene="falling", timer=0.0)
                else:
                    s.update(scene="moving", timer=0.0)
 
    elif scene == "moving":
        s["timer"] += dt
        if s["timer"] >= MOVING_DUR:
            _arrive()
 
    elif scene == "falling":
        s["timer"] += dt
        if s["timer"] >= FALL_DUR:
            _arrive()
 
    elif scene == "feedback":
        s["timer"] += dt
        dur = FEEDBACK_OK if s["judge_result"] == "correct" else FEEDBACK_NG
        if s["timer"] >= dur:
            if s["judge_result"] != "correct" and MISS_IS_GAMEOVER:
                _to_result(False)
            elif s.get("at_goal"):
                _to_result(True)
            else:
                s["depth"] += 1                    # ここで次の問題へ
                s.update(scene="question", timer=0.0,
                         judge_result=None, answer_side=None,
                         chosen_side="none", chosen_text="")
                s["time_left"] = _question().get("time_limit", 10.0)
                _clear_votes()
 
    elif scene == "result":
        s["timer"] += dt
        dur = RESULT_CLEAR if s["is_clear"] else RESULT_OVER
        if s["timer"] >= dur and ("ENTER" in keys or "ESC" in keys):
            _reset()
 
    return _build(votes)
 
 
def _build(votes):
    """ui.py に渡す state を組み立てる"""
    s = _state
    scene = s["scene"]
 
    out = {
        "scene": scene,
        "left":  votes.get("left", 0),
        "right": votes.get("right", 0),
        "total": votes.get("total", 0),
    }
 
    if scene in ("title", "select_genre", "select_difficulty"):
        out["bg"]   = "title.png"
        out["anim"] = min(s["timer"] / TITLE_ZOOM, 1.0)
        out["genres"]         = GENRES
        out["difficulties"]   = DIFFICULTIES
        out["selected_genre"] = s.get("genre")
        out["selected_diff"]  = s.get("difficulty")
        return out
 
    if scene == "suspense":
        out.update({
            "bg":          _node()["bg"],
            "anim":        1.0,
            "chosen_text": s.get("chosen_text", "？"),
            "chosen_side": s.get("chosen_side", "none"),
        })
        return out
 
    if scene in ("question", "feedback"):
        q     = _question()
        limit = q.get("time_limit", 10.0)
        out.update({
            "bg":        _goal_bg() if (scene == "feedback" and s.get("at_goal"))
                         else _node()["bg"],
            "text":      q.get("text", ""),
            "choice1":   q.get("choice1", ""),
            "choice2":   q.get("choice2", ""),
            "time_left": max(s["time_left"], 0.0),
            "depth":     s["depth"] + 1,
            "max_depth": _max_depth,
        })
        if scene == "question":
            out["anim"] = min(max(1.0 - s["time_left"] / limit, 0.0), 1.0)
            nxt = _node().get("next")
            if nxt:
                d1 = _nodes[nxt["left"]].get("label", nxt["left"])
                d2 = _nodes[nxt["right"]].get("label", nxt["right"])
                # 分岐しない問題では同じ行き先が2つ並ぶだけなので出さない
                out["dest1"], out["dest2"] = ("", "") if d1 == d2 else (d1, d2)
            else:
                out["dest1"] = out["dest2"] = GOAL_LABEL
        else:
            out["anim"] = 1.0            # 0.0 に戻すと背景のズームが跳ねる
            out["left"]  = s.get("final_left", 0)
            out["right"] = s.get("final_right", 0)
            out["judge_result"] = s["judge_result"]
            out["answer_side"]  = s["answer_side"]
            out["explain"]      = _explain()
        return out
 
    if scene == "falling":
        out.update({
            "bg":         _node()["bg"],
            "next_bg":    _nodes[s["next_node"]]["bg"],
            "next_label": _nodes[s["next_node"]].get("label", s["next_node"]),
            "anim":       min(s["timer"] / FALL_DUR, 1.0),
        })
        return out
 
    if scene == "moving":
        to_goal = s["next_node"] is None
        out.update({
            "bg":         _node()["bg"],
            "next_bg":    _goal_bg() if to_goal else _nodes[s["next_node"]]["bg"],
            "next_label": GOAL_LABEL if to_goal else
                          _nodes[s["next_node"]].get("label", s["next_node"]),
            "anim":       min(s["timer"] / MOVING_DUR, 1.0),
        })
        return out
 
    dur = RESULT_CLEAR if s["is_clear"] else RESULT_OVER
    out.update({
        "bg":             _goal_bg() if s["is_clear"] else _node()["bg"],
        "anim":           min(s["timer"] / dur, 1.0),
        "is_clear":       s["is_clear"],
        "reached":        s["reached"],
        "question_count": _max_depth,
        "total_time":     s["total_time"],
        "path":           list(s["path"]),
    })
    if not s["is_clear"]:
        out["crash_bg"]     = _deadend_bg()
        out["correct_text"] = _correct_text()
        out["explain"]      = _explain()
        out["chosen_text"]  = s.get("chosen_text", "")
    return out
