"""Printable ChArUco board for 크기 기준 = 보드 (docs/charuco_board_A3.pdf).

The board is Real2Worlds2Real's default (real2sim calib.BOARD: 12 x 9 squares of 30 mm, 22.5 mm markers,
DICT_5X5_100); the agent writes the matching configs/<name>/charuco_board.json. Writes an A3 PDF at 300 dpi.

    .venv/bin/python real2sim_gui/tools/make_charuco.py [out.pdf]
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

BOARD = {"squares_x": 12, "squares_y": 9, "square_length": 0.030, "marker_length": 0.0225, "dictionary": "DICT_5X5_100"}
DPI = 300
A3 = (420, 297)  # mm, landscape


def px(mm):
    return int(round(mm / 25.4 * DPI))


def main(out):
    b = BOARD
    dic = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, b["dictionary"]))
    board = cv2.aruco.CharucoBoard((b["squares_x"], b["squares_y"]), b["square_length"], b["marker_length"], dic)
    size = (px(b["squares_x"] * b["square_length"] * 1000), px(b["squares_y"] * b["square_length"] * 1000))
    img = board.generateImage(size, marginSize=0, borderBits=1)
    page = np.full((px(A3[1]), px(A3[0])), 255, np.uint8)
    y0, x0 = (page.shape[0] - size[1]) // 2, (page.shape[1] - size[0]) // 2
    page[y0:y0 + size[1], x0:x0 + size[0]] = img
    pil = Image.fromarray(page)
    d = ImageDraw.Draw(pil)
    d.text((px(10), px(5)), "Real2Worlds2Real ChArUco 12x9, square 30 mm, marker 22.5 mm, DICT_5X5_100. "
           "Print A3 at 100% (no fit-to-page). Check: one square = 30 mm.", fill=0)
    pil.save(out, resolution=DPI)
    print(out)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "docs/charuco_board_A3.pdf"))
