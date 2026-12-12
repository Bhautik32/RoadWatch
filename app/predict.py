import argparse
from datetime import datetime
from pathlib import Path

from ultralytics import YOLO


APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
DEFAULT_MODEL = ROOT / "models" /"roadwatch_corrected_best.pt"
OUTPUT_ROOT = ROOT / "predictions"
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


def main():
    parser = argparse.ArgumentParser(
        description="Run the RoadWatch YOLO model on an image or image folder."
    )
    parser.add_argument("source", help="Path to an image or a folder of images")
    parser.add_argument(
        "--model",
        default=str(DEFAULT_MODEL),
        help=f"Model checkpoint path (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.15,
        help="Minimum detection confidence from 0 to 1 (default: 0.15)",
    )
    args = parser.parse_args()

    source = Path(args.source).expanduser().resolve()
    model_path = Path(args.model).expanduser().resolve()

    if not model_path.is_file():
        parser.error(f"Model checkpoint not found: {model_path}")
    if not source.exists():
        parser.error(f"Image source not found: {source}")
    if not 0.0 < args.conf < 1.0:
        parser.error("--conf must be greater than 0 and less than 1")
    if source.is_dir() and not any(
        path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
        for path in source.iterdir()
    ):
        parser.error(f"No supported images found directly in folder: {source}")
    if source.is_file() and source.suffix.lower() not in IMAGE_SUFFIXES:
        parser.error(f"Unsupported image file type: {source.suffix}")

    run_name = datetime.now().strftime("run_%Y%m%d_%H%M%S")
    output_dir = OUTPUT_ROOT / run_name
    model = YOLO(str(model_path))
    results = model.predict(
        source=str(source),
        imgsz=640,
        conf=args.conf,
        device="cpu",
        save=True,
        project=str(OUTPUT_ROOT),
        name=run_name,
        verbose=False,
    )

    for result in results:
        print(f"\n{Path(result.path).name}:")
        boxes = result.boxes
        if boxes is None or len(boxes) == 0:
            print(f"  No detections at confidence >= {args.conf:.2f}")
            continue

        for box in boxes:
            class_id = int(box.cls.item())
            confidence = float(box.conf.item())
            coordinates = [round(value, 1) for value in box.xyxy[0].tolist()]
            class_name = result.names.get(class_id, str(class_id))
            print(
                f"  {class_name}: {confidence:.2f}, "
                f"box xyxy={coordinates}"
            )

    print(f"\nAnnotated images saved to: {output_dir}")


if __name__ == "__main__":
    main()
