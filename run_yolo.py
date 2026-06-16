"""Run the card YOLO model on trial_image and save the annotated result.

Input :  /home/eklavya/credit_card/trial_image.*   (any extension)
Output:  /home/eklavya/credit_card/yolo_result.jpg

Usage:
    python run_yolo.py                 # uses trial_image in credit_card/
    python run_yolo.py other.jpg       # optional: override the input path
"""
import glob
import sys
from ultralytics import YOLO

PROJECT_DIR = "/home/eklavya/credit_card"
MODEL_PATH = f"{PROJECT_DIR}/models/best_card.pt"
OUTPUT_PATH = f"{PROJECT_DIR}/yolo_result.jpg"


def find_input():
    if len(sys.argv) > 1:
        return sys.argv[1]
    matches = glob.glob(f"{PROJECT_DIR}/trial_image.*")
    if not matches:
        print(f"No trial_image.* found in {PROJECT_DIR}")
        sys.exit(1)
    return matches[0]


def main():
    image_path = find_input()
    print(f"Input : {image_path}")

    model = YOLO(MODEL_PATH)
    result = model(image_path, verbose=False)[0]

    # OBB models put detections in .obb; regular models in .boxes
    det = result.obb if result.obb is not None else result.boxes
    if det is None or len(det.cls) == 0:
        print("No detections.")
    else:
        print("Detections:")
        for cls_t, conf_t in zip(det.cls, det.conf):
            print(f"  {model.names[int(cls_t)]:20s} conf={float(conf_t):.2f}")

    result.save(filename=OUTPUT_PATH)   # saves the image with boxes drawn
    print(f"Output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
