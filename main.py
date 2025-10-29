from flask import Flask, request, send_file, jsonify, make_response
from urllib.parse import urlencode, urlparse
from io import BytesIO
import requests
from PIL import Image
from qrcode import QRCode, constants
import qrcode
import json

app = Flask(__name__)

# Mappa livelli di correzione errore
ERROR_LEVELS = {
    "L": constants.ERROR_CORRECT_L,
    "M": constants.ERROR_CORRECT_M,
    "Q": constants.ERROR_CORRECT_Q,
    "H": constants.ERROR_CORRECT_H,
}

def get_logo_from_url(url, timeout=5):
    #Scarica logo da URL
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        logo = Image.open(BytesIO(response.content)).convert("RGBA")
        return logo
    except Exception as e:
        app.logger.warning(f"Impossibile scaricare il logo: {e}")
        return None

def create_qr_code(text, fill="black", back="white", size=600, border=4, 
                   error_correction="H", logo_url=None, logo_scale=0.2):
    #Genera QR code con parametri personalizzati
    # Limiti di sicurezza
    size = max(64, min(size, 4096))
    border = max(1, min(border, 20))
    ec_level = ERROR_LEVELS.get(error_correction.upper(), constants.ERROR_CORRECT_H)

    # Crea QR base
    qr = QRCode(
        error_correction=ec_level,
        box_size=10,
        border=border
    )
    qr.add_data(text)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color=fill, back_color=back).convert("RGBA")

    # Aggiungi logo se richiesto
    if logo_url:
        logo = get_logo_from_url(logo_url)
        if logo:
            w, h = qr_img.size
            logo_dimension = int(min(w, h) * max(0.05, min(logo_scale, 0.35)))
            logo = logo.resize((logo_dimension, logo_dimension), Image.LANCZOS)

            if logo.mode != "RGBA":
                logo = logo.convert("RGBA")

            # Centro del QR
            x = (w - logo_dimension) // 2
            y = (h - logo_dimension) // 2

            # Sfondo bianco sotto il logo
            padding = max(2, logo_dimension // 12)
            background = Image.new("RGBA", (logo_dimension + padding * 2, logo_dimension + padding * 2), 
                                 (255, 255, 255, 230))
            qr_img.alpha_composite(background, (x - padding, y - padding))
            qr_img.alpha_composite(logo, (x, y))

    # Resize finale
    qr_img = qr_img.resize((size, size), Image.LANCZOS)

    # Salva in buffer
    buffer = BytesIO()
    qr_img.convert("RGB").save(buffer, format="PNG", optimize=True)
    buffer.seek(0)
    return buffer

def check_url(url):
    """Verifica validità URL"""
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except:
        return False

def send_png(buffer, name="qr.png"):
    """Invia PNG come risposta"""
    resp = make_response(send_file(buffer, mimetype="image/png"))
    resp.headers["Content-Disposition"] = f'inline; filename="{name}"'
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp

@app.after_request
def cors(response):
    """Headers CORS"""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/qr", methods=["GET", "POST"])
def qr_text():
    """Endpoint principale per generare QR da testo"""
    logo = None
    opts = {}

    if request.method == "POST":
        json_data = request.get_json(silent=True)
        if isinstance(json_data, dict):
            logo = json_data.get("logo")
            opts = json_data
            text = json_data.get("text")
        else:
            form_data = request.form.to_dict(flat=True)
            logo = form_data.get("logo")
            opts = form_data
            text = form_data.get("text")
    else:
        text = request.args.get("text")
        logo = request.args.get("logo")
        opts = request.args.to_dict(flat=True)

    if not text:
        return jsonify({"error": "Parametro 'text' mancante"}), 400

    # Leggi opzioni
    size = int(opts.get("size", 600)) if str(opts.get("size", "")).isdigit() else 600
    border = int(opts.get("border", 4)) if str(opts.get("border", "")).isdigit() else 4
    fill = opts.get("fill", "black")
    back = opts.get("back", "white")
    ec = opts.get("ec", "H")

    try:
        buffer = create_qr_code(text, fill=fill, back=back, size=size, 
                               border=border, error_correction=ec, logo_url=logo)
        return send_png(buffer, "qr-text.png")
    except Exception as e:
        app.logger.exception("Errore in /qr")
        return jsonify({"error": "Impossibile generare QR", "detail": str(e)}), 500

@app.route("/qr-link", methods=["GET"])
def qr_link():
    """Genera QR da URL con validazione"""
    url = request.args.get("url")
    if not url:
        return jsonify({"error": "Parametro 'url' mancante"}), 400
    if not check_url(url):
        return jsonify({"error": "URL non valido"}), 400

    logo = request.args.get("logo")
    size = int(request.args.get("size", 600)) if str(request.args.get("size", "")).isdigit() else 600
    border = int(request.args.get("border", 4)) if str(request.args.get("border", "")).isdigit() else 4
    fill = request.args.get("fill", "black")
    back = request.args.get("back", "white")
    ec = request.args.get("ec", "H")

    try:
        buffer = create_qr_code(url, fill=fill, back=back, size=size, 
                               border=border, error_correction=ec, logo_url=logo)
        return send_png(buffer, "qr-link.png")
    except Exception as e:
        app.logger.exception("Errore in /qr-link")
        return jsonify({"error": "Impossibile generare QR", "detail": str(e)}), 500

@app.route("/qr-legacy", methods=["POST"])
def qr_legacy_post():
    """Endpoint legacy per compatibilità"""
    logo = None
    filename = "qr"
    json_data = request.get_json(silent=True)

    if isinstance(json_data, dict):
        logo = json_data.pop('logo', None)
        filename = json_data.get('info', filename)
        try:
            qr_data = urlencode({k: str(v) for k, v in json_data.items()}) if json_data else ''
        except:
            qr_data = json.dumps(json_data, ensure_ascii=False)
    else:
        form_data = request.form.to_dict(flat=True)
        logo = form_data.pop('logo', None)
        filename = form_data.get('info', filename)
        qr_data = urlencode(form_data) if form_data else ''

    try:
        buffer = create_qr_code(qr_data, logo_url=logo)
        return send_png(buffer, f"{filename}.png")
    except Exception as e:
        app.logger.exception("Errore in /qr-legacy")
        return jsonify({"error": "Impossibile generare QR", "detail": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7000, debug=True)
