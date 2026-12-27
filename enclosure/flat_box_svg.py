"""Cut + engrave SVGs for monitor-v2.1-flat-box.scad, one per sheet thickness. Red = cut, blue = engrave (LightBurn layers).
Usage: python3 flat_box_svg.py 4.5 [more measured thicknesses, mm]   Drawn at true size: set the kerf offset in LightBurn."""
import re, subprocess, sys, tempfile, pathlib
here = pathlib.Path(__file__).parent; scad = here / "monitor-v2.1-flat-box.scad"
def path(part, t):
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "p.svg"
        subprocess.run(["openscad", "--backend=manifold", "-D", f'part="{part}"', "-D", f"T={t}", "-o", f, scad], check=True, capture_output=True)
        s = f.read_text()
    return [re.sub(r"\s+", " ", p).strip() for p in re.findall(r'<path d="(.*?)"', s, re.S)]
for t in sys.argv[1:]:
    cut, eng = path("cut", t), path("engrave", t)
    n = [list(map(float, p)) for p in re.findall(r"(-?[\d.]+(?:e-?\d+)?),(-?[\d.]+(?:e-?\d+)?)", " ".join(cut))]
    x0, y0 = min(p[0] for p in n), min(p[1] for p in n); w, h = max(p[0] for p in n) - x0, max(p[1] for p in n) - y0
    body = [f'<path fill="none" stroke="#FF0000" stroke-width="0.1" d="{p}"/>' for p in cut]
    body += [f'<path fill="#0000FF" fill-rule="evenodd" stroke="none" d="{p}"/>' for p in eng]
    out = here / f"monitor-v2.1-flat-box-{t}mm.svg"
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" viewBox="{x0:.3f} {y0:.3f} {w:.3f} {h:.3f}">\n' + "\n".join(body) + "\n</svg>\n")
    print(out.name, f"{w:.1f} x {h:.1f} mm")
