import random
import sys

import os

sys.path.insert(0, os.path.dirname(__file__))
from pixelkit import pixel_text, sprite, text_width

W, H = 1200, 320


DUMBBELL = [
    ".##.........##.",
    "####.......####",
    "####hhhhhhh####",
    "####.......####",
    ".##.........##.",
]

ISLAND = [
    "....rrrrrrrrrrrr....",
    "...rrrrrrrrrrrrrr...",
    "....w.w..w..w.w.....",
    "....w.w..w..w.w.....",
    "....w.w..w..w.w.....",
    "..ggggggggggggggggg.",
    ".ggggggggggggggggggg",
    "..ddddddddddddddddd.",
    "...dddddddddddddd...",
    ".....dddddddddd.....",
    ".......dddddd.......",
    ".........dd.........",
]


def main(out_path, quest="GYMRPG", icon=None):
    rnd = random.Random(5)
    bg_top, bg_bot = "#14112b", "#2a1745"
    gold, gold_dark, cream, muted = "#f5b83d", "#b97a12", "#f7ecd2", "#a99cc9"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'shape-rendering="crispEdges" role="img" aria-label="Philipp: student who builds web apps, tools and small games">',
        "<defs>",
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bg_top}"/>'
        f'<stop offset="1" stop-color="{bg_bot}"/></linearGradient>',
        "<style>"
        "@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}"
        ".s{animation:tw 3s ease-in-out infinite}"
        "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}"
        ".fl{animation:fl 4s ease-in-out infinite}"
        ".fl2{animation:fl 5s ease-in-out infinite;animation-delay:-2s}"
        "@keyframes bl{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".cur{animation:bl 1s steps(1) infinite}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
        ".bob{animation:bob 2.4s steps(4) infinite}"
        "</style>",
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="18" fill="url(#sky)"/>',
    ]

    for _ in range(140):
        sx, sy = rnd.randrange(10, W - 10), rnd.randrange(8, H - 20)
        if sx < 1040 and 50 < sy < 290:
            continue
        size = rnd.choice([3, 3, 3, 4, 6])
        delay = rnd.uniform(0, 3)
        dur = rnd.uniform(2, 4.5)
        parts.append(
            f'<rect class="s" x="{sx}" y="{sy}" width="{size}" height="{size}" fill="{cream}" '
            f'style="animation-delay:-{delay:.2f}s;animation-duration:{dur:.2f}s"/>'
        )

    pal = {"r": "#c45a3c", "w": cream, "g": "#5fbf5a", "d": "#6b4a3a"}
    parts.append(f'<g class="fl">{sprite(ISLAND, 970, 34, 10, pal)}</g>')
    small = {"r": "#c45a3c", "w": cream, "g": "#4fa54b", "d": "#5a3e31"}
    parts.append(f'<g class="fl2" opacity="0.75">{sprite(ISLAND, 1080, 200, 4, small)}</g>')

    title = "PHILIPP"
    tpx = 12
    tx, ty = 70, 62
    parts.append(pixel_text(title, tx + tpx // 2 + 2, ty + tpx // 2 + 2, tpx, "#0b0918"))
    parts.append(pixel_text(title, tx, ty, tpx, gold))
    tw = text_width(title, tpx)
    parts.append(f'<rect class="cur" x="{tx + tw + 14}" y="{ty}" width="{tpx}" height="{tpx * 7}" fill="{cream}"/>')

    sub = "STUDENT · WEB APPS · TOOLS · SMALL GAMES"
    parts.append(pixel_text(sub, tx, ty + tpx * 7 + 30, 4, muted))

    if icon:
        parts.append(f'<g transform="translate({tx - 8} 208) scale(0.66)">{icon}</g>')
    else:
        parts.append(sprite(DUMBBELL, tx, 232, 6, {"#": gold, "h": cream}))

    label = f"ACTIVE QUEST: {quest}"
    lx = tx + 15 * 6 + 24
    parts.append(pixel_text(label, lx, 226, 3, cream))
    bx, by, bw, bh = lx, 252, 420, 18
    parts.append(f'<rect x="{bx - 3}" y="{by - 3}" width="{bw + 6}" height="{bh + 6}" fill="{cream}"/>')
    parts.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#0b0918"/>')
    anim = ('<animate attributeName="width" values="0;{w};{w};0" keyTimes="0;0.7;0.9;1" '
            'dur="6s" repeatCount="indefinite"/>').format(w=bw)
    parts.append(f'<rect x="{bx}" y="{by}" width="0" height="{bh}" fill="{gold}">{anim}</rect>')
    parts.append(f'<rect x="{bx}" y="{by}" width="0" height="4" fill="#ffd77a">{anim}</rect>')
    parts.append(f'<g opacity="0">{pixel_text("+XP", bx + bw + 16, by + 1, 3, gold)}'
                 '<animate attributeName="opacity" values="0;0;1;0" keyTimes="0;0.68;0.75;1" '
                 'dur="6s" repeatCount="indefinite"/></g>')

    parts.append("</svg>")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


if __name__ == "__main__":
    main(sys.argv[1], *sys.argv[2:3])
