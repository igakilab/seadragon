"""vision.py
"""
import sys
import cv2

USE_CAMERA  = False         # False にするとキーボード（← →）だけで動く
CAMERA_ID   = 1           # 0=内蔵カメラ、1=USBカメラ、2=USBカメラ2台目
FRAME_W     = 960
FRAME_H     = 540

SWAP_LR     = True         # 会場で必ず確認する
MIRROR      = True         # プレビューだけ鏡合わせ。判定には影響しない
DEBUG_DRAW  = True         # 検出枠・中心点・中央線をプレビューに描く
MIN_AREA    = 400          # これより小さいマーカーは無視（誤検出よけ・px^2）

ARUCO_DICT  = cv2.aruco.DICT_4X4_50

_cap = None
_detector = None
_warned = False


def start(camera_id=CAMERA_ID):
    global _cap, _detector
    d = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
    _detector = cv2.aruco.ArucoDetector(d, cv2.aruco.DetectorParameters())

    if not USE_CAMERA:
        print("[vision] USE_CAMERA=False。キーボード（← →）で操作します。")
        _cap = None
        return False

    # Windows は DirectShow を指定すると起動が数秒速い
    if sys.platform.startswith("win"):
        _cap = cv2.VideoCapture(camera_id, cv2.CAP_DSHOW)
    else:
        _cap = cv2.VideoCapture(camera_id)

    if not _cap.isOpened():
        print("[vision] カメラを開けませんでした。キーボード（← →）で操作します。")
        _cap = None
        return False
    _cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_W)
    _cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
    print(f"[vision] カメラ {camera_id} を開きました "
          f"({int(_cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))})")
    return True


def stop():
    global _cap
    if _cap is not None:
        _cap.release()
        _cap = None


def count_markers(frame):
    """※ 必ず「反転前」のフレームを渡すこと。
    ArUco は鏡像にすると辞書に無いコードになり、一切検出できなくなる。
    """
    corners, ids, _ = _detector.detectMarkers(frame)
    mid = frame.shape[1] // 2
    left = right = 0

    if ids is not None:
        if DEBUG_DRAW:
            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
        for i in range(len(ids)):
            marker_id = ids[i][0]  # 追加：マーカーのIDを取得
            if marker_id not in [0, 1, 2]:  # 追加：0, 1, 2 以外は無視する
                continue

            pts = corners[i][0]
            if cv2.contourArea(pts) < MIN_AREA:
                continue
            cx = int(pts[:, 0].mean())
            cy = int(pts[:, 1].mean())
            # カメラは観客の方を向いているので、画面に向かって左＝映像の右側
            is_left = (cx > mid) if SWAP_LR else (cx < mid)
            if is_left:
                left += 1
            else:
                right += 1
            if DEBUG_DRAW:
                cv2.circle(frame, (cx, cy), 8, (0, 0, 255), -1)
                cv2.putText(frame, "L" if is_left else "R", (cx - 12, cy + 42),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 3)

    if DEBUG_DRAW:
        cv2.line(frame, (mid, 0), (mid, frame.shape[0]), (255, 0, 0), 2)

    return left, right


def get_votes():
    global _warned
    if _cap is None:
        return _keyboard_votes()

    ok, frame = _cap.read()
    if not ok:
        if not _warned:
            print("[vision] カメラから読めません。キーボードにフォールバックします。")
            _warned = True
        return _keyboard_votes()

    left, right = count_markers(frame)     # 検出は反転前に
    if MIRROR:
        frame = cv2.flip(frame, 1)         # 反転は最後に
    return {"total": left + right, "left": left, "right": right, "frame": frame}


def _keyboard_votes():
    import pygame
    pressed = pygame.key.get_pressed()
    left  = 1 if pressed[pygame.K_LEFT]  else 0
    right = 1 if pressed[pygame.K_RIGHT] else 0
    return {"total": left + right, "left": left, "right": right, "frame": None}


if __name__ == "__main__":
    # python vision.py で左右判定だけを確認できる
    start()
    print("ESC で終了。画面に向かって左に立つ人が L と出れば SWAP_LR は正しい。")
    while True:
        v = get_votes()
        if v["frame"] is None:
            print("カメラが使えません"); break
        f = v["frame"]
        cv2.putText(f, f"LEFT {v['left']}", (20, 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
        cv2.putText(f, f"RIGHT {v['right']}", (f.shape[1] - 260, 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
        cv2.imshow("vision test", f)
        if cv2.waitKey(1) & 0xFF == 27:
            break
    stop()
    cv2.destroyAllWindows()