"""One place for the 30-second timeline: which render each output frame uses,
and when each voice line starts. plan.json is written from this."""
import json, os

FPS = 24
TOTAL = 30 * FPS                       # 720 output frames
A0, A1 = 0, 6 * FPS                    # door opens, slow zoom in  (every frame rendered)
B0, B1 = 6 * FPS, 12 * FPS             # size drawing             (one still)
C0, C1 = 12 * FPS, 26 * FPS            # close-up + features      (rendered at 12 fps)
D0, D1 = 26 * FPS, TOTAL               # end card                 (one still)

# voice lines: (id, start seconds, latest end seconds, text)
VOICE = [
    ("v1", 0.7, 5.8, "This is a solid Wenge wood door, from Doors and Wood."),
    ("v2", 6.4, 11.8, "Size: 39 by 81 inches. One and a half inch thick."),
    ("v3", 12.4, 15.6, "Look closer. Raised panels, with clean and strong edges."),
    ("v4", 15.8, 19.0, "Real Wenge wood. Natural grain you can see and feel."),
    ("v5", 19.3, 24.4, "Hard and strong. Heavy and solid. It resists termites, and lasts for years."),
    ("v6", 24.6, 27.6, "Made to your size. Delivery all over Pakistan."),
    ("v7", 27.8, 29.8, "Doors and Wood. Call us today."),
]

FEATURES = [  # (text, appear second)
    ("Hard and strong wood", 19.4),
    ("Heavy and solid", 20.6),
    ("Resists termites", 21.8),
    ("Long lasting", 23.2),
    ("Made to your size", 24.7),
    ("Delivery all over Pakistan", 25.6),
]


def source(f):
    """render id used by output frame f"""
    if f < A1:
        return "a%03d" % f
    if f < B1:
        return "b000"
    if f < C1:
        return "c%03d" % ((f - C0) // 2)
    return "d000"


def renders():
    r = [{"id": "a%03d" % f, "kind": "open", "u": f / (A1 - 1)} for f in range(A0, A1)]
    r.append({"id": "b000", "kind": "dims", "u": 0})
    n = (C1 - C0) // 2
    r += [{"id": "c%03d" % i, "kind": "close", "u": i / (n - 1)} for i in range(n)]
    r.append({"id": "d000", "kind": "end", "u": 0})
    return r


if __name__ == "__main__":
    rs = renders()
    json.dump({"renders": rs}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan.json"), "w"))
    print(len(rs), "renders")
