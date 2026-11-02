"""game.py"""
import json
import random
import ui
 
MISS_IS_GAMEOVER = True    # False にすると間違えても先に進む

BOSS_HP   = 3               # BOSS の正解数。3問正解でクリア
PLAYER_HP = 3               # プレイヤーの正解数。3問間違えるとゲームオーバー


DIFFICULTY_COUNTS = [
    {"id": "やさしい", "count": 2},
    {"id": "一般",     "count": 2},
    {"id": "専門",     "count": 3},
    {"id": "BOSS", "count": BOSS_HP + PLAYER_HP - 1}
]  
NORMAL_COUNT = sum(s["count"] for s in DIFFICULTY_COUNTS if s["id"] != "BOSS")

SUSPENSE_DUR  = 3.0        # 締め切ってから次に進むまでの「溜め」（秒）
FEEDBACK_OK   = 1.5        # 正解の表示時間（秒）
FEEDBACK_DOWN = 2.6        # ボス戦で撃破したときの表示時間（秒）
FEEDBACK_LOSE = 2.2        # ボス戦で負けたときの暗転時間（秒）
FEEDBACK_NG   = 2.0        # 不正解の表示時間（今は使われない。不正解は即 result）
MOVING_DUR    = 1.5        # 場面転換の長さ
FALL_DUR      = 4.0        # 滝を落ちる演出の長さ
FALL_RATE     = 0.075      # 正解したとき滝ルートになる確率。1プレイに3回抽選するので
                           # 0.125 でだいたい3プレイに1回になる
FALL_ONCE     = True       # 1プレイに1回までにする
MAX_PEOPLE    = 5          #1度にプレイできる人数
TIE_MARGIN    = 0.20
RESULT_CLEAR  = 1.5        # CLEAR の登場アニメの長さ
RESULT_OVER   = 3.2        # GAME OVER の演出の長さ（突進→衝突→沈没→答え合わせ）
TITLE_ZOOM    = 10.0       # タイトル背景がズームしきるまでの秒数

TIME_LIMIT    = 7          # デバッグするときは時間指定、プレイ時はNone 

CHECK_HOLD    = 0.8        # 左右それぞれ、この秒数分連続で見えたら合格
CHECK_DECAY   = 0.12       # 途切れたらこの秒数で減衰する
CHECK_READY   = 3.0        # チェック完了後のゲーム開始までのカウントダウン(秒)

VOTE_WINDOW   = 1       # 時間切れ前の何秒間の投票を集計するか
                           # （1フレームだけ見るとカメラの揺らぎで結果が変わる）
 
CLEAR_BG      = "clear.png"
DEADEND_BG    = "deadend.png"
GOAL_LABEL    = "宝の神殿"
 
GENRES = [
    {"id": "all",                   "label": "1. すべて"}, 
    {"id": "こども（ひらがな）",      "label": "2. こども（ひらがな）",
     "only": "こども"},
    {"id": "いきもの",               "label": "3. いきもの"},
    {"id": "ゲーム",                 "label": "4. ゲーム"},
    {"id": "アニメ・マンガ",          "label": "5. アニメ・マンガ"},
    {"id": "たべもの",               "label": "6. たべもの"},
    {"id": "音楽",                   "label": "7. 音楽"},
    {"id": "雑学",                   "label": "8. 雑学"}, 
    {"id": "漢字",                   "label": "9. 漢字"},
    {"id": "歴史",                   "label": "0. 歴史"},
]
 
_questions = []
_filtered  = []
_nodes     = {}
_start     = None
_max_depth = 0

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
    if left + right <= 0:
        return "none"
    if abs(left - right) / (left + right) < TIE_MARGIN:
        return "none"
    return "left" if left > right else "right"
 
 
def _node():
    return _nodes[_state["node"]]


def _is_boss():
    return bool(_state.get("node")) and _node().get("boss", False)
 
 
def _question():
    i = min(_state["depth"], len(_filtered) - 1)
    return _filtered[i]


def _time_limit():
    return TIME_LIMIT if TIME_LIMIT else _question().get("time_limit", 10.0)
 
 
def _apply_filter():
    """選ばれたジャンル（と難易度）で問題を絞る。0件なら全問に戻す"""
    global _filtered
    _filtered = []
    genre = _state.get("genre")

    # 1. ジャンルで一次絞り込み（all の場合は全問）
    genre_pool = [q for q in _questions if (genre == "all" or q.get("genre") == genre)]
    if not genre_pool:
        genre_pool = list(_questions)

        # こども枠。難易度の段階を作らず、やさしい問題だけで最後まで行く
    only = next((g.get("only") for g in GENRES if g["id"] == genre), None)
    if only:
        pool = [q for q in genre_pool if q.get("difficulty") == only] or genre_pool
        need = sum(s["count"] for s in DIFFICULTY_COUNTS)
        _filtered = (random.sample(pool, need) if len(pool) >= need
                     else [random.choice(pool) for _ in range(need)])
        return

    # 2. 難易度ごとに指定数をランダム抽出
    for step in DIFFICULTY_COUNTS:
        diff_id = step["id"]
        count   = step["count"]

        # 該当する難易度の問題を抽出
        pool = [q for q in genre_pool if q.get("difficulty") == diff_id]

        # もし選んだジャンルにその難易度が無ければ、全問題データから該当難易度を探す
        if not pool:
            pool = [q for q in _questions if q.get("difficulty") == diff_id]
        
        # 問題数が足りない場合はジャンルプール全体から補填
        if not pool:
            pool = list(genre_pool)
            
        if len(pool) >= count:
            selected = random.sample(pool, count)
        else:
            selected = [random.choice(pool) for _ in range(count)]
            
        _filtered.extend(selected)

 
def _reset():
    _state.clear()
    _state.update(scene="title", node=None, depth=0, path=[], next_node=None,
                  timer=0.0, time_left=0.0, total_time=0.0,
                  reached=0, asked=0, is_clear=False,
                  judge_result=None, answer_side=None, locked_total=1,
                  final_left=0, final_right=0,
                  chosen_side="none", chosen_text="", at_goal=False,
                  fell=False, genre=None, people=1,boss_turn=False,
                  check_step="left", check_hold=0.0,
                  boss_hp=BOSS_HP, player_hp=PLAYER_HP,
                  pending_se=None, se_timer=0.0)
    _votes.clear()
    _votes.update(left=0, right=0, frames=0)
 
 
def _start_game(votes):
    _apply_filter()
    _state.update(scene="question", node=_start, depth=0,
                  path=[_nodes[_start].get("label", _start)],
                  timer=0.0, total_time=0.0, reached=0, asked=0, is_clear=False,
                  judge_result=None, answer_side=None, at_goal=False,
                  chosen_side="none", chosen_text="", fell=False,
                  boss_hp=BOSS_HP, player_hp=PLAYER_HP,
                  locked_total=max(_state.get("people", 1), 1))
    _state["time_left"] = _time_limit()
    _clear_votes()
    _state["pending_se"] = "shutsudai.mp3"
    _state["se_timer"] = 0.3
 
 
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


def _push_path(label):
    if not _state["path"] or _state["path"][-1] != label:
        _state["path"].append(label)
 
 
def _arrive():
    """移動（または落下）が終わって次の場所に着いたときの処理"""
    s = _state
    if s["next_node"] is None:
        _push_path(GOAL_LABEL)
        s["at_goal"] = True
    else:
        s["node"] = s["next_node"]
        _push_path(_node().get("label", s["node"]))

    s["boss_turn"] = False
    if s["judge_result"] == "correct":
        ui.play_se("seikai.mp3")
    s.update(scene="feedback", timer=0.0)
 
 
def _to_result(is_clear, boss_lose=False):
    _state.update(scene="result", timer=0.0, is_clear=is_clear, boss_lose=boss_lose)


def _next_question():
    s = _state
    s["depth"] += 1
    s.update(scene="question", timer=0.0,
             judge_result=None, answer_side=None,
             chosen_side="none", chosen_text="")
    s["time_left"] = _time_limit()
    _clear_votes()
    ui.play_se("shutsudai.mp3")

 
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
    
    # SEタイマーのカウントダウン処理
    if s.get("pending_se") and s.get("se_timer", 0) > 0:
        s["se_timer"] -= dt
        if s["se_timer"] <= 0:
            ui.play_se(s["pending_se"])
            s["pending_se"] = None
 
    scene = s["scene"]
 
    if scene == "title":
        ui.play_bgm("title.mp3")
        s["timer"] += dt
        if "ENTER" in keys:
            s.update(scene="select_genre", timer=0.0)
            ui.play_se("cleck.mp3")
 
    elif scene == "select_genre":
        s["timer"] += dt
        if "ESC" in keys:
            s.update(scene="title", timer=0.0)
        else:
            for k in keys:
                if not k.isdigit():
                    continue
                i = 10 if k == "0" else int(k)      # 0 は10番目
                if 1 <= i <= len(GENRES):
                    s["genre"] = GENRES[i - 1]["id"]
                    ui.play_se("cleck.mp3")
                    s.update(scene="count", timer=0.0)
                    break

    elif scene == "count":
        s["timer"] += dt
        if "ESC" in keys:
            s.update(scene="select_genre", timer=0.0)
        else:
            for k in keys:
                if k.isdigit() and 1 <= int(k) <= MAX_PEOPLE:
                    s["people"] = int(k)
                    ui.play_se("cleck.mp3")
                    s.update(scene="check", timer=0.0,
                             check_step="left", check_hold=0.0)
                    break
    
    elif scene == "check":
        s["timer"] += dt
        if "ESC" in keys:
            s.update(scene="select_genre", timer=0.0)
        elif "ENTER" in keys:
            _start_game(votes)
        elif s["check_step"] == "ok":
            if s["timer"] >= CHECK_READY:
                _start_game(votes)
        else:
            seen = (votes.get("left", 0) if s["check_step"] == "left"
                    else votes.get("right", 0))
            s["check_seen"] = seen                  # 画面に出すため
            # 宣言した人数が全員そろって、はじめてゲージがたまる
            if seen >= s.get("people", 1):
                s["check_hold"] += dt
            else:
                # 一瞬の検出もれで0に戻すと、人数が多いほど永遠に合格できない。
                # ゆっくり減らして、取りこぼしを許す
                s["check_hold"] = max(0.0, s["check_hold"] - dt * CHECK_DECAY)
            if s["check_hold"] >= CHECK_HOLD:
                nxt = "right" if s["check_step"] == "left" else "ok"
                s.update(check_step=nxt, check_hold=0.0, timer=0.0)
                ui.play_se("seikai.mp3")
 
    elif scene == "question":
        ui.play_bgm("boss.mp3" if _is_boss() else "quiz.mp3")
        s["time_left"]  -= dt
        s["total_time"] += dt
 
        if s["time_left"] <= VOTE_WINDOW:          # 締め切り直前の投票を蓄積
            _votes["left"]  += votes.get("left", 0)
            _votes["right"] += votes.get("right", 0)
            _votes["frames"] += 1
 
        if s["time_left"] <= 0:
            q = _question()
            ans = _decide()
            if ans == "none":
                ans = random.choice(("left", "right"))  # どちらも同数ならランダムに決める
            correct = ((ans == "left"  and q["answer"] == "choice1") or
                       (ans == "right" and q["answer"] == "choice2"))
            s["chosen_side"] = ans                 # "left"/"right"/"none"
            s["chosen_text"] = (q.get("choice1", "") if ans == "left" else
                                q.get("choice2", "") if ans == "right" else "？")
            s["answer_side"]  = "left" if q["answer"] == "choice1" else "right"
            s["judge_result"] = "correct" if correct else "wrong"
            s["asked"] += 1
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
            if _is_boss():
                # ボス戦は移動しない。その場でHPをやり取りする
                if s["judge_result"] == "correct":
                    s["boss_hp"] = max(0, s["boss_hp"] - 1)
                
                else:
                    s["player_hp"] = max(0, s["player_hp"] - 1)
                s["boss_turn"] = True
                s.update(scene="feedback", timer=0.0)
            elif s["judge_result"] != "correct" and MISS_IS_GAMEOVER:
                _to_result(False)
            else:
                nxt  = _node().get("next")
                side = s["chosen_side"]
                if nxt and side in ("left", "right"):
                    s["next_node"] = nxt[side]
                else:
                    s["next_node"] = None
                if (s["next_node"] is not None and not s["fell"]
                        and _node().get("fall", True)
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
        if _is_boss() and s["boss_hp"] <= 0:
            dur = FEEDBACK_DOWN
        elif _is_boss() and s["player_hp"] <= 0:
            dur = FEEDBACK_LOSE
        if s["timer"] >= dur:
            if _is_boss():
                if s["boss_hp"] <= 0:              # 撃破 → 神殿へ
                    _push_path(GOAL_LABEL)
                    s["at_goal"] = True
                    _to_result(True)
                elif s["player_hp"] <= 0:
                    _to_result(False, boss_lose=True)
                else:
                    _next_question()               # まだ決着がつかない
            elif s["judge_result"] != "correct" and MISS_IS_GAMEOVER:
                _to_result(False)
            elif s.get("at_goal"):
                _to_result(True)
            else:
                _next_question()
 
    elif scene == "result":
        if s["is_clear"]:
            ui.play_bgm("result.mp3", loop=0)
        else:
            ui.play_bgm("gameover.mp3", loop=0)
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
 
    if scene in ("title", "select_genre"):
        out["bg"]   = "title.png"
        out["anim"] = min(s["timer"] / TITLE_ZOOM, 1.0)
        out["genres"]         = GENRES
        out["selected_genre"] = s.get("genre")
        return out

    if scene == "count":
        out.update({
            "bg":         _nodes[_start]["bg"],
            "anim":       1.0,
            "max_people": MAX_PEOPLE,
        })
        return out
 
    if scene == "check":
        out.update({
            "bg":         _nodes[_start]["bg"],
            "people":     s.get("people", 1),
            "anim":       1.0,
            "check_step": s["check_step"],
            "check_hold": min(s["check_hold"] / CHECK_HOLD, 1.0),
            "check_seen": s.get("check_seen", 0),
            "countdown":  max(0.0, CHECK_READY - s["timer"]),
        })
        return out
    
    if scene == "suspense":
        out.update({
            "bg":          _node()["bg"],
            "anim":        1.0,
            "chosen_text": s.get("chosen_text", "？"),
            "chosen_side": s.get("chosen_side", "none"),
            "boss":        _is_boss(),             
        })
        return out
 
    if scene in ("question", "feedback"):
        q     = _question()
        limit = _time_limit()
        boss  = _is_boss()
        out.update({
            "bg":        _goal_bg() if (scene == "feedback" and s.get("at_goal"))
                         else _node()["bg"],
            "text":      q.get("text", ""),
            "choice1":   q.get("choice1", ""),
            "choice2":   q.get("choice2", ""),
            "time_left": max(s["time_left"], 0.0),
            "depth":     s["depth"] + 1,
            "max_depth": NORMAL_COUNT,
            "boss":      boss,
        })
        if boss:
            out.update({
                "boss_hp":     s["boss_hp"],
                "boss_hp_max": BOSS_HP,
                "my_hp":       s["player_hp"],
                "my_hp_max":   PLAYER_HP,
                "fb_t":        s["timer"] if scene == "feedback" else 0.0,
                "boss_hit":    s.get("boss_turn", False),
            })
        if scene == "question":
            out["anim"] = min(max(1.0 - s["time_left"] / limit, 0.0), 1.0)
            nxt = _node().get("next")
            if nxt and not boss:
                d1 = _nodes[nxt["left"]].get("label", nxt["left"])
                d2 = _nodes[nxt["right"]].get("label", nxt["right"])
                out["dest1"], out["dest2"] = ("", "") if d1 == d2 else (d1, d2)
            else:
                out["dest1"] = out["dest2"] = ""
        else:
            out["anim"] = 1.0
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
        "question_count": s.get("asked", 0),
        "total_time":     s["total_time"],
        "path":           list(s["path"]),
    })
    if not s["is_clear"]:
        out["crash_bg"]     = _deadend_bg()
        out["correct_text"] = _correct_text()
        out["explain"]      = _explain()
        out["chosen_text"]  = s.get("chosen_text", "")
        out["boss_lose"]    = s.get("boss_lose", False)
    return out
