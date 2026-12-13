"""Printable ChArUco boards for 크기 기준 = 보드 (docs/charuco_board_A3.pdf, docs/charuco_board_A4.pdf).

A3: Real2Worlds2Real's default board (real2sim calib.BOARD: 12 x 9 squares of 30 mm, 22.5 mm markers, DICT_5X5_100).
A4: 9 x 6 squares of the same 30 mm squares and 22.5 mm markers (270 x 180 mm), so it is detected from as far away.
The agent writes the matching configs/<name>/charuco_board.json (real2sim_gui/agent.py BOARDS). PDFs at 300 dpi, to
be printed at 100 % (no fit-to-page).

    .venv/bin/python real2sim_gui/tools/make_charuco.py            # both PDFs into docs/
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

BOARDS = {
    "A3": {"squares_x": 12, "squares_y": 9, "square_length": 0.030, "marker_length": 0.0225, "dictionary": "DICT_5X5_100"},
    "A4": {"squares_x": 9, "squares_y": 6, "square_length": 0.030, "marker_length": 0.0225, "dictionary": "DICT_5X5_100"},
}
PAPER = {"A3": (420, 297), "A4": (297, 210)}  # mm, landscape
DPI = 300


def px(mm):
    return int(round(mm / 25.4 * DPI))


def board_image(b):
    dic = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, b["dictionary"]))
    board = cv2.aruco.CharucoBoard((b["squares_x"], b["squares_y"]), b["square_length"], b["marker_length"], dic)
    size = (px(b["squares_x"] * b["square_length"] * 1000), px(b["squares_y"] * b["square_length"] * 1000))
    return board.generateImage(size, marginSize=0, borderBits=1)


def make(paper, out):
    b = BOARDS[paper]
    img = board_image(b)
    w, h = PAPER[paper]
    page = np.full((px(h), px(w)), 255, np.uint8)
    y0, x0 = (page.shape[0] - img.shape[0]) // 2, (page.shape[1] - img.shape[1]) // 2
    page[y0:y0 + img.shape[0], x0:x0 + img.shape[1]] = img
    pil = Image.fromarray(page)
    ImageDraw.Draw(pil).text(
        (px(8), px(4)), f"ChArUco {b['squares_x']}x{b['squares_y']}, square 30 mm, marker 22.5 mm, {b['dictionary']}. "
        f"Print {paper} at 100% (no fit-to-page). Check: one square = 30 mm.", fill=0)
    pil.save(out, resolution=DPI)
    print(out)


if __name__ == "__main__":
    docs = Path(__file__).resolve().parents[2] / "docs"
    for paper in BOARDS:
        make(paper, docs / f"charuco_board_{paper}.pdf")
