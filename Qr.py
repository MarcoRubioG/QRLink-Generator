import qrcode
import os
import io
import tarfile
import tempfile
import requests
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

CATEGORIAS = {
    "1":  {"nombre": "GitHub",           "icono": "github",       "color": "#1a1a2e"},
    "2":  {"nombre": "LinkedIn",         "icono": "linkedin",     "color": "#0077B5"},
    "3":  {"nombre": "Instagram",        "icono": "instagram",    "color": "#E1306C"},
    "4":  {"nombre": "YouTube",          "icono": "youtube",      "color": "#FF0000"},
    "5":  {"nombre": "WhatsApp",         "icono": "whatsapp",     "color": "#25D366"},
    "6":  {"nombre": "X (Twitter)",      "icono": "x",            "color": "#000000"},
    "7":  {"nombre": "Facebook",         "icono": "facebook",     "color": "#1877F2"},
    "8":  {"nombre": "TikTok",           "icono": "tiktok",       "color": "#010101"},
    "9":  {"nombre": "Telegram",         "icono": "telegram",     "color": "#26A5E4"},
    "10": {"nombre": "Discord",          "icono": "discord",      "color": "#5865F2"},
    "11": {"nombre": "Twitch",           "icono": "twitch",       "color": "#9146FF"},
    "12": {"nombre": "Spotify",          "icono": "spotify",      "color": "#1DB954"},
    "13": {"nombre": "Notion",           "icono": "notion",       "color": "#000000"},
    "14": {"nombre": "Linktree",         "icono": "linktree",     "color": "#43E55E"},
    "15": {"nombre": "Gmail",            "icono": "gmail",        "color": "#EA4335"},
    "16": {"nombre": "PayPal",           "icono": "paypal",       "color": "#003087"},
    "17": {"nombre": "Web / Personal",   "icono": "googlechrome", "color": "#4285F4"},
    "18": {"nombre": "Otro (sin ícono)", "icono": None,           "color": "#1a1a2e"},
}

_CACHE_DIR    = os.path.join(tempfile.gettempdir(), "qr_iconos_cache")
_TARBALL_URL  = "https://registry.npmjs.org/simple-icons/-/simple-icons-16.18.0.tgz"
_tarball_path = os.path.join(_CACHE_DIR, "simple-icons.tgz")
_icons_dir    = os.path.join(_CACHE_DIR, "icons")

os.makedirs(_CACHE_DIR, exist_ok=True)


def _descargar_pack():
    if os.path.isdir(_icons_dir) and len(os.listdir(_icons_dir)) > 5:
        return True
    print("    Descargando íconos (solo ocurre la primera vez)...", end="", flush=True)
    try:
        r = requests.get(_TARBALL_URL, timeout=40, stream=True)
        r.raise_for_status()
        with open(_tarball_path, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
        os.makedirs(_icons_dir, exist_ok=True)
        with tarfile.open(_tarball_path, "r:gz") as tar:
            for member in tar.getmembers():
                if member.name.startswith("package/icons/") and member.name.endswith(".svg"):
                    member.name = os.path.basename(member.name)
                    tar.extract(member, path=_icons_dir, filter="data")
        print(" ✓")
        return True
    except Exception as e:
        print(f"\n    Error descargando íconos: {e}")
        return False


def _svg_a_pil(svg_path, color, size=120):
    with open(svg_path, encoding="utf-8") as f:
        svg = f.read()
    svg = svg.replace("<path ", f'<path fill="{color}" ')
    tmp_path = os.path.join(_CACHE_DIR, "_tmp_icon.svg")
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(svg)
    try:
        drawing = svg2rlg(tmp_path)
        scale = size / 24
        drawing.width = size
        drawing.height = size
        drawing.contents[0].transform = (scale, 0, 0, scale, 0, 0)
        buf = io.BytesIO()
        renderPM.drawToFile(drawing, buf, fmt="PNG", dpi=96)
        buf.seek(0)
        img = Image.open(buf).convert("RGBA").resize((size, size), Image.LANCZOS)
        # svglib renderiza el SVG volteado verticalmente — se corrige con flip
        img = ImageOps.flip(img)
        return img
    except Exception:
        return None


def _icono_linkedin(color, size=120):
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * 0.15), fill=color)
    font = None
    for fp in [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(fp):
            font = ImageFont.truetype(fp, int(size * 0.62))
            break
    text = "in"
    if font:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            ((size - tw) // 2 - bbox[0], (size - th) // 2 - bbox[1] - int(size * 0.04)),
            text, fill="white", font=font,
        )
    else:
        draw.text((size // 3, size // 3), text, fill="white")
    return img


def obtener_icono(nombre, color, size=120):
    if nombre is None:
        return None
    if nombre == "linkedin":
        return _icono_linkedin(color, size)
    svg_path = os.path.join(_icons_dir, f"{nombre}.svg")
    if not os.path.exists(svg_path):
        if not _descargar_pack():
            return None
    if not os.path.exists(svg_path):
        print(f"   Ícono '{nombre}' no encontrado, se omitirá.")
        return None
    return _svg_a_pil(svg_path, color, size)


def _rect_redondeado(img, w, h, radio, fill=None, outline=None, grosor=2):
    draw = ImageDraw.Draw(img)
    if fill:
        draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radio, fill=fill)
    if outline:
        draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radio, outline=outline, width=grosor)


def _insertar_icono(qr_img, icono):
    qr_w, qr_h = qr_img.size
    max_ico = int(min(qr_w, qr_h) * 0.22)
    icono = icono.copy()
    icono.thumbnail((max_ico, max_ico), Image.LANCZOS)
    iw, ih  = icono.size
    pad     = int(max_ico * 0.22)
    bw, bh  = iw + pad * 2, ih + pad * 2
    radio   = int(min(bw, bh) * 0.28)
    off     = 5

    sombra = Image.new("RGBA", (bw + off * 2, bh + off * 2), (0, 0, 0, 0))
    _rect_redondeado(sombra, sombra.width, sombra.height, radio, fill=(0, 0, 0, 110))
    sombra = sombra.filter(ImageFilter.GaussianBlur(7))

    fondo = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    _rect_redondeado(fondo, bw, bh, radio, fill=(255, 255, 255, 255))

    borde = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    _rect_redondeado(borde, bw, bh, radio, outline=(210, 210, 220, 200), grosor=2)

    cx = (qr_w - bw) // 2
    cy = (qr_h - bh) // 2

    qr_img.paste(sombra, (cx - off, cy - off + 3), sombra)
    qr_img.paste(fondo,  (cx, cy), fondo)
    qr_img.paste(borde,  (cx, cy), borde)
    qr_img.paste(icono,  (cx + pad, cy + pad), icono)
    return qr_img


def generar_qr(url, archivo, icono_img, color_qr="#1a1a2e"):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=14,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=color_qr, back_color="white").convert("RGBA")
    if icono_img:
        img = _insertar_icono(img, icono_img)
    img.convert("RGB").save(archivo, quality=95)
    return os.path.abspath(archivo)


def mostrar_menu():
    print("\n┌────────────────────────────────────────────────────┐")
    print("│          ¿Para qué necesitas el código QR?         │")
    print("├────────────────────────────────────────────────────┤")
    items = list(CATEGORIAS.items())
    for i in range(0, len(items), 2):
        k1, v1 = items[i]
        izq = f"  {k1:>2}. {v1['nombre']:<20}"
        if i + 1 < len(items):
            k2, v2 = items[i + 1]
            der = f"  {k2:>2}. {v2['nombre']}"
        else:
            der = ""
        print(f"│{izq}{der:<28}│")
    print("└────────────────────────────────────────────────────┘")


def main():
    print("╔════════════════════════════════════════════════════╗")
    print("║           GENERADOR DE CÓDIGOS QR                  ║")
    print("║  Ícono automático · Colores oficiales · Sin expirar ║")
    print("╚════════════════════════════════════════════════════╝")

    mostrar_menu()
    while True:
        op = input("\n Elige una opción (número): ").strip()
        if op in CATEGORIAS:
            cat = CATEGORIAS[op]
            break
        print("    Opción no válida.")

    print(f"\n✅ Categoría: {cat['nombre']}")
    while True:
        url = input("🔗 Ingresa el enlace:\n> ").strip()
        if url:
            break
        print("   El enlace no puede estar vacío.")

    nombre = input("\nNombre del archivo (Enter = 'codigo_qr.png'):\n> ").strip()
    if not nombre:
        nombre = "codigo_qr.png"
    if not nombre.lower().endswith(".png"):
        nombre += ".png"

    icono_img = None
    if cat["icono"]:
        print(f"\n⏳ Preparando ícono de {cat['nombre']}...")
        icono_img = obtener_icono(cat["icono"], cat["color"])
        if icono_img is None:
            print("    Se generará el QR sin ícono.")

    print("⏳ Generando código QR...")
    ruta = generar_qr(url, nombre, icono_img, color_qr=cat["color"])

    print(f"\n¡Listo!")
    print(f"   Archivo: {ruta}")
    print(f"   Red:     {cat['nombre']}")
    print(f"   URL:     {url}")
    print("\n  El QR es permanente y nunca expira.\n")


if __name__ == "__main__":
    main()