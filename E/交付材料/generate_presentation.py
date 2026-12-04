"""Validate and publish the actual 10-slide defense presentation.

The presentation was finalized in PowerPoint and is kept as a versioned binary.
This entry point prevents the former generated draft from replacing it.
"""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree


DELIVERY_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = DELIVERY_DIR.parents[1]
SOURCE = DELIVERY_DIR / "江浙沪PM2.5预测答辩.pptx"
OUTPUT = REPOSITORY_ROOT / SOURCE.name
def validate_presentation(path: Path) -> int:
    with zipfile.ZipFile(path) as archive:
        corrupt_member = archive.testzip()
        if corrupt_member:
            raise ValueError(f"答辩幻灯片压缩包损坏：{corrupt_member}")
        required_members = {"[Content_Types].xml", "ppt/presentation.xml"}
        missing = required_members.difference(archive.namelist())
        if missing:
            raise ValueError(f"答辩幻灯片缺少必要文件：{sorted(missing)}")
        names = sorted(
            (
                name
                for name in archive.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)
            ),
            key=lambda name: int(re.search(r"(\d+)\.xml$", name).group(1)),
        )
        for name in names:
            ElementTree.fromstring(archive.read(name))
    if not names:
        raise ValueError("答辩幻灯片不包含任何页面")
    return len(names)


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"缺少实际答辩幻灯片：{SOURCE}")
    slides = validate_presentation(SOURCE)
    shutil.copy2(SOURCE, OUTPUT)
    print(f"已核验并发布答辩幻灯片：{OUTPUT}（{slides} 页）")


if __name__ == "__main__":
    main()
