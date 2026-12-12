"""Run MediaPipe on every person in the Phase 5 COCO sample.

    python -m coco.run_pose

Resumable: results are saved to cache/coco/landmarks.pkl after every 20
people, as {annotation_id: (33, 5) array, or None if no person was found}.
"""

import pickle

import cv2
import pandas as pd
from tqdm import tqdm

from coco.pose import download, make_landmarker, run_crop
from coco.sample import SAMPLE_PATH
from dataset import ROOT

LANDMARKS_PATH = ROOT / "cache" / "coco" / "landmarks.pkl"


def main():
    sample = pd.read_parquet(SAMPLE_PATH)
    found = pickle.loads(LANDMARKS_PATH.read_bytes()) if LANDMARKS_PATH.exists() else {}
    todo = sample[~sample.annotation_id.isin(found)]
    landmarker = make_landmarker()
    for count, (_, row) in enumerate(tqdm(list(todo.iterrows()), desc="people"), 1):
        image = cv2.imread(str(download(row)))
        found[int(row.annotation_id)] = run_crop(landmarker, image, [int(v) for v in row.box])
        if count % 20 == 0 or count == len(todo):
            LANDMARKS_PATH.write_bytes(pickle.dumps(found))
    missing = sum(value is None for value in found.values())
    print(f"{len(found)} people, no pose found for {missing}")


if __name__ == "__main__":
    main()
