import struct
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ICON_PATH = ROOT / "local_ai_workstation.ico"
EXE_NAME = "LocalAIWorkstation"


def bgra(r: int, g: int, b: int, a: int = 255) -> bytes:
    return bytes((b, g, r, a))


def make_icon(path: Path) -> None:
    size = 32
    pixels: list[bytes] = []
    for y in range(size):
        for x in range(size):
            border = x in (0, size - 1) or y in (0, size - 1)
            letter_l = (8 <= x <= 10 and 8 <= y <= 23) or (8 <= x <= 16 and 21 <= y <= 23)
            letter_a = (
                (20 <= x <= 22 and 8 <= y <= 23)
                or (15 <= x <= 17 and 14 <= y <= 23)
                or (16 <= x <= 21 and 8 <= y <= 10)
                or (17 <= x <= 22 and 15 <= y <= 17)
            )
            if border:
                pixels.append(bgra(238, 242, 255))
            elif letter_l or letter_a:
                pixels.append(bgra(238, 242, 255))
            else:
                # Mild blue diagonal so the icon stays visible on dark/light taskbars.
                r = 18 + min(20, x // 2)
                g = 24 + min(18, y // 2)
                b = 36 + min(34, (x + y) // 2)
                pixels.append(bgra(r, g, b))

    # ICO DIB pixel data is bottom-up.
    xor = b"".join(
        pixels[(size - 1 - y) * size + x] for y in range(size) for x in range(size)
    )
    and_mask = b"\x00" * (size * 4)
    dib = (
        struct.pack(
            "<IIIHHIIIIII",
            40,
            size,
            size * 2,
            1,
            32,
            0,
            len(xor) + len(and_mask),
            0,
            0,
            0,
            0,
        )
        + xor
        + and_mask
    )
    icon_dir = struct.pack("<HHH", 0, 1, 1)
    icon_entry = struct.pack(
        "<BBBBHHII",
        size,
        size,
        0,
        0,
        1,
        32,
        len(dib),
        6 + 16,
    )
    path.write_bytes(icon_dir + icon_entry + dib)


def main() -> None:
    make_icon(ICON_PATH)
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onefile",
        "--name",
        EXE_NAME,
        "--icon",
        str(ICON_PATH),
        "desktop_workstation.py",
    ]
    subprocess.check_call(cmd, cwd=ROOT)
    print(ROOT / "dist" / f"{EXE_NAME}.exe")


if __name__ == "__main__":
    main()
