from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image


@dataclass
class PatternReport:
    width: int
    height: int
    mean_intensity: float
    vertical_symmetry_score: float
    horizontal_symmetry_score: float
    edge_density: float


@dataclass
class StarMarker:
    index: int
    image_x: int
    image_y: int
    color_rgb: Tuple[int, int, int]


@dataclass
class TransitionReport:
    mean_row_transition: float
    mean_col_transition: float
    top_rows: List[Tuple[int, float]]
    top_cols: List[Tuple[int, float]]


def _edge_density(gray_img: Image.Image) -> float:
    """Estimate edge density using simple adjacent-pixel gradients."""
    w, h = gray_img.size
    p = list(gray_img.getdata())
    edge_count = 0
    total = 0
    threshold = 12

    def at(x: int, y: int) -> int:
        return p[y * w + x]

    for y in range(h - 1):
        for x in range(w - 1):
            gx = abs(at(x + 1, y) - at(x, y))
            gy = abs(at(x, y + 1) - at(x, y))
            if gx + gy >= threshold:
                edge_count += 1
            total += 1
    return edge_count / total if total else 0.0


def _mirror_symmetry(gray_img: Image.Image, axis: str) -> float:
    """Score image mirror symmetry along the selected axis."""
    w, h = gray_img.size
    p = list(gray_img.getdata())

    def at(x: int, y: int) -> int:
        return p[y * w + x]

    score = 0.0
    count = 0
    if axis == "vertical":
        for y in range(h):
            for x in range(w // 2):
                a = at(x, y)
                b = at(w - 1 - x, y)
                score += 1.0 - (abs(a - b) / 255.0)
                count += 1
    else:
        for y in range(h // 2):
            for x in range(w):
                a = at(x, y)
                b = at(x, h - 1 - y)
                score += 1.0 - (abs(a - b) / 255.0)
                count += 1
    return score / count if count else 0.0


def _nearest_palette_name(rgb: Tuple[int, int, int]) -> str:
    """Map an RGB color to the nearest named reference palette entry."""
    palette = {
        "blue": (0, 112, 192),
        "green": (112, 173, 71),
        "yellow": (255, 192, 0),
        "red": (255, 0, 0),
    }
    best_name = "unknown"
    best_dist = float("inf")
    for name, ref in palette.items():
        dist = sum((rgb[i] - ref[i]) ** 2 for i in range(3))
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def _dominant_colors(
    image: Image.Image, colors: int = 16, top_k: int = 4
) -> List[Tuple[Tuple[int, int, int], float]]:
    """Return top-k dominant colors and their area ratios."""
    q = image.quantize(colors=colors, method=Image.Quantize.MEDIANCUT).convert("RGB")
    counter = Counter(q.getdata())
    total = image.size[0] * image.size[1]
    result: List[Tuple[Tuple[int, int, int], float]] = []
    for rgb, count in counter.most_common(top_k):
        result.append((rgb, count / total))
    return result


def _quadrant_mean_intensity(gray_img: Image.Image) -> List[Tuple[str, float]]:
    """Return mean grayscale intensity for TL/TR/BL/BR quadrants."""
    w, h = gray_img.size
    p = list(gray_img.getdata())
    mx, my = w // 2, h // 2

    def mean_box(x0: int, y0: int, x1: int, y1: int) -> float:
        s = 0
        cnt = 0
        for y in range(y0, y1):
            row = y * w
            for x in range(x0, x1):
                s += p[row + x]
                cnt += 1
        return s / cnt if cnt else 0.0

    return [
        ("TL", mean_box(0, 0, mx, my)),
        ("TR", mean_box(mx, 0, w, my)),
        ("BL", mean_box(0, my, mx, h)),
        ("BR", mean_box(mx, my, w, h)),
    ]


def _transition_report(
    gray_img: Image.Image, threshold: int = 20, top_k: int = 5
) -> TransitionReport:
    """Compute row/column transition densities as boundary proxies."""
    w, h = gray_img.size
    p = list(gray_img.getdata())

    def at(x: int, y: int) -> int:
        return p[y * w + x]

    row_trans: List[float] = []
    for y in range(h):
        t = 0
        for x in range(w - 1):
            if abs(at(x + 1, y) - at(x, y)) >= threshold:
                t += 1
        row_trans.append(t / (w - 1) if w > 1 else 0.0)

    col_trans: List[float] = []
    for x in range(w):
        t = 0
        for y in range(h - 1):
            if abs(at(x, y + 1) - at(x, y)) >= threshold:
                t += 1
        col_trans.append(t / (h - 1) if h > 1 else 0.0)

    top_rows = sorted(enumerate(row_trans), key=lambda x: x[1], reverse=True)[:top_k]
    top_cols = sorted(enumerate(col_trans), key=lambda x: x[1], reverse=True)[:top_k]
    return TransitionReport(
        mean_row_transition=sum(row_trans) / len(row_trans) if row_trans else 0.0,
        mean_col_transition=sum(col_trans) / len(col_trans) if col_trans else 0.0,
        top_rows=top_rows,
        top_cols=top_cols,
    )


def _extract_star_markers_from_pptx(
    pptx_path: str, image_path: str
) -> List[StarMarker]:
    """Read star annotations from slide XML and map them onto image pixels."""
    ns = {
        "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    }
    img = Image.open(image_path).convert("RGB")
    iw, ih = img.size
    markers: List[StarMarker] = []

    with zipfile.ZipFile(pptx_path) as zf:
        slide_xml = ET.fromstring(zf.read("ppt/slides/slide5.xml"))
        pic = slide_xml.find(".//p:pic", ns)
        if pic is None:
            return markers

        pic_off = pic.find(".//a:xfrm/a:off", ns)
        pic_ext = pic.find(".//a:xfrm/a:ext", ns)
        if pic_off is None or pic_ext is None:
            return markers

        px = int(pic_off.attrib["x"])
        py = int(pic_off.attrib["y"])
        pw = int(pic_ext.attrib["cx"])
        ph = int(pic_ext.attrib["cy"])

        idx = 0
        for sp in slide_xml.findall(".//p:sp", ns):
            geom = sp.find(".//a:prstGeom", ns)
            if geom is None or geom.attrib.get("prst") != "star5":
                continue
            off = sp.find(".//a:xfrm/a:off", ns)
            ext = sp.find(".//a:xfrm/a:ext", ns)
            if off is None or ext is None:
                continue
            idx += 1
            sx = int(off.attrib["x"])
            sy = int(off.attrib["y"])
            sw = int(ext.attrib["cx"])
            sh = int(ext.attrib["cy"])
            scx = sx + sw / 2
            scy = sy + sh / 2

            # Map slide coordinate into picture pixel coordinate.
            ix = int((scx - px) * iw / pw)
            iy = int((scy - py) * ih / ph)
            ix = max(0, min(iw - 1, ix))
            iy = max(0, min(ih - 1, iy))
            rgb = img.getpixel((ix, iy))
            markers.append(StarMarker(index=idx, image_x=ix, image_y=iy, color_rgb=rgb))

    return markers


def analyze_image(path: str) -> PatternReport:
    """Compute size, intensity, symmetry, and edge metrics for an image."""
    img = Image.open(path).convert("L")
    w, h = img.size
    pixels = list(img.getdata())
    mean_intensity = sum(pixels) / len(pixels)
    return PatternReport(
        width=w,
        height=h,
        mean_intensity=mean_intensity,
        vertical_symmetry_score=_mirror_symmetry(img, "vertical"),
        horizontal_symmetry_score=_mirror_symmetry(img, "horizontal"),
        edge_density=_edge_density(img),
    )


def demo() -> None:
    """Run pattern analysis and optional PPTX marker interpretation."""
    root = Path(__file__).resolve().parents[1]
    img_path = root / "extracted_media" / "image1.png"
    pptx_path = root / "20260303-19cd0ub-2026Q1V1.pptx"

    if not img_path.exists():
        print("[Q4] image not found:", img_path)
        return

    report = analyze_image(str(img_path))
    rgb_img = Image.open(img_path).convert("RGB")
    gray_img = rgb_img.convert("L")
    dominant = _dominant_colors(rgb_img, colors=16, top_k=4)
    quadrants = _quadrant_mean_intensity(gray_img)
    transitions = _transition_report(gray_img, threshold=20, top_k=5)
    print("[Q4]")
    print("Pattern analysis for", img_path.name)
    print(" size:", (report.width, report.height))
    print(" mean_intensity:", round(report.mean_intensity, 3))
    print(" vertical_symmetry_score:", round(report.vertical_symmetry_score, 4))
    print(" horizontal_symmetry_score:", round(report.horizontal_symmetry_score, 4))
    print(" edge_density:", round(report.edge_density, 4))
    print(" dominant_colors (rgb, ratio):")
    for rgb, ratio in dominant:
        print(f"  - {rgb}: {ratio:.4f}")
    print(" quadrant_mean_intensity:")
    for name, value in quadrants:
        print(f"  - {name}: {value:.2f}")
    print(" transition_density:")
    print("  mean_row_transition:", round(transitions.mean_row_transition, 4))
    print("  mean_col_transition:", round(transitions.mean_col_transition, 4))
    print(
        "  top_rows (index, density):",
        [(i, round(v, 4)) for i, v in transitions.top_rows],
    )
    print(
        "  top_cols (index, density):",
        [(i, round(v, 4)) for i, v in transitions.top_cols],
    )

    if pptx_path.exists():
        markers = _extract_star_markers_from_pptx(str(pptx_path), str(img_path))
        if markers:
            print(" star_markers:")
            for marker in markers:
                color_name = _nearest_palette_name(marker.color_rgb)
                print(
                    f"  - star#{marker.index} at ({marker.image_x},{marker.image_y}) "
                    f"rgb={marker.color_rgb} => {color_name}"
                )
            print(" interpretation:")
            print(
                "  - Stars are annotation markers highlighting selected color blocks."
            )
            print(
                "  - They likely indicate 'key cells' for discussing regional patterns."
            )
        else:
            print(" star_markers: none detected in slide xml")


if __name__ == "__main__":
    demo()
