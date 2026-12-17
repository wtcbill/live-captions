"""Read PDF and PowerPoint pages for local review without playing media."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[4]


def as_pdf(source, work):
    if source.suffix.lower() == ".pdf":
        return source
    if source.suffix.lower() not in {".ppt", ".pptx"}:
        raise ValueError("只支持 PDF、PPT、PPTX")
    office = shutil.which("soffice") or r"C:\Program Files\LibreOffice\program\soffice.com"
    profile = (work / "profile").as_uri()
    # Include hidden slides to keep references aligned with the deck's page order.
    subprocess.run([
        office, "-env:UserInstallation=" + profile, "--headless", "--norestore",
        "--convert-to", 'pdf:impress_pdf_Export:{"ExportHiddenSlides":{"type":"boolean","value":"true"}}',
        "--outdir", str(work), str(source),
    ], check=True, timeout=120, stdout=subprocess.PIPE,
        env={**os.environ, "TEMP": str(work), "TMP": str(work)})
    result = work / (source.stem + ".pdf")
    if not result.is_file():
        raise RuntimeError("PowerPoint 转换未生成 PDF，请核对原件和 LibreOffice")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--render", type=int, nargs="+")
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    folder = ROOT / ".runtime" / "handouts" / "review"
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as tmp:
        with pdfium.PdfDocument(str(as_pdf(source, Path(tmp)))) as document:
            pages = args.render or range(1, len(document) + 1)
            if any(n < 1 or n > len(document) for n in pages):
                parser.error(f"页码应在 1 至 {len(document)} 之间")
            if args.render:
                images = Path(mkdtemp(dir=folder))
            for n in pages:
                page = document[n-1]
                if args.render:
                    output = images / f"{n}.png"
                    page.render(scale=1500 / page.get_width()).to_pil().save(output)
                    row = {"page": n, "image": str(output)}
                else:
                    text = page.get_textpage().get_text_bounded()
                    row = {"page": n, "text": text}
                print(json.dumps(row, ensure_ascii=False))
                page.close()


if __name__ == "__main__":
    main()
