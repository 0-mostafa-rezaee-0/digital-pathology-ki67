"""Cut the six annotated DeepLIIF sample tiles into data/samples.

Get the source first (public repository of the dataset authors):
    git clone --depth 1 https://github.com/nadeemlab/DeepLIIF
Then:
    python scripts/prepare_samples.py path/to/DeepLIIF
"""

import sys
from pathlib import Path

from PIL import Image

SPLITS = {
    "dev": ["Bladder1", "Lung1"],
    "test": ["34_3", "22_2", "6_2", "799_2"],
}
TILE = 512


def main(deepliif: Path) -> None:
    source = deepliif / "Datasets" / "Sample_Dataset"
    target = Path(__file__).resolve().parents[1] / "data" / "samples"
    for split, names in SPLITS.items():
        out = target / split
        out.mkdir(parents=True, exist_ok=True)
        for name in names:
            if split == "dev":  # six panels side by side: IHC first, mask last
                sheet = Image.open(source / "train" / f"{name}.png").convert("RGB")
                ihc = sheet.crop((0, 0, TILE, TILE))
                mask = sheet.crop((sheet.width - TILE, 0, sheet.width, TILE))
            else:
                ihc = Image.open(source / "test_cli" / f"{name}.png").convert("RGB")
                mask = Image.open(source / "test_groundtruth" / f"{name}.png").convert("RGB")
            ihc.save(out / f"{name}.png")
            mask.save(out / f"{name}_mask.png")
            print("wrote", split, name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
