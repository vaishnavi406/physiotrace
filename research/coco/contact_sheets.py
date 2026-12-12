"""Contact sheets of every lying candidate, for checking by eye (Phase 5).

    python -m coco.contact_sheets OUTPUT_FOLDER

20 crops per sheet, COCO labels only (no MediaPipe), each tile labelled with
its number and COCO annotation ID. The sheets show people, so they go to a
folder outside the repo.
"""

import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from coco.pose import download
from coco.select import PEOPLE_PATH

PER_SHEET, COLUMNS, TILE = 20, 5, 320
LINES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16)]


def tile(row, number):
    image = cv2.imread(str(download(row)))
    points = np.array(row.annotation).reshape(17, 3)
    for a, b in LINES:
        if points[a, 2] and points[b, 2]:
            cv2.line(image, tuple(map(int, points[a, :2])), tuple(map(int, points[b, :2])),
                     (0, 255, 0), max(2, int(row["size"] / 80)))
    left, top, right, bottom = row.box
    crop = image[top:bottom, left:right]
    scale = (TILE - 4) / max(crop.shape[:2])
    crop = cv2.resize(crop, None, fx=scale, fy=scale)
    cell = np.full((TILE + 34, TILE, 3), 40, np.uint8)
    cell[34:34 + crop.shape[0], :crop.shape[1]] = crop
    cv2.putText(cell, f"#{number}  ID {row.annotation_id}", (6, 24), 0, 0.65, (255, 255, 255), 2)
    return cell


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    people = pd.read_parquet(PEOPLE_PATH)
    lying = people[people.group == "lying"].sort_values("annotation_id").reset_index(drop=True)
    lying[["annotation_id"]].assign(number=np.arange(1, len(lying) + 1)).to_csv(
        out / "lying_candidates.csv", index=False)
    for start in range(0, len(lying), PER_SHEET):
        chunk = lying.iloc[start:start + PER_SHEET]
        cells = [tile(row, start + i + 1) for i, (_, row) in enumerate(chunk.iterrows())]
        while len(cells) % COLUMNS:
            cells.append(np.full_like(cells[0], 40))
        rows = [np.hstack(cells[i:i + COLUMNS]) for i in range(0, len(cells), COLUMNS)]
        name = out / f"lying_{start + 1:03d}-{start + len(chunk):03d}.jpg"
        cv2.imwrite(str(name), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(name)


if __name__ == "__main__":
    main()
