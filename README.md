
# Qr-creator

Questo repository contiene un singolo script: `main.py` — una piccola API Flask per generare QR code (con opzione di inserire un logo centrale). Non ci sono altri file o cartelle richieste dal progetto.

Questo README spiega come installare i requisiti, avviare il server e usare gli endpoint presenti in `main.py`.

## Requisiti
- Python 3.8 o superiore
- Pacchetti Python necessari:
  - Flask
  - qrcode
  - Pillow
  - requests

Suggerimento: usa un virtual environment (venv) per isolare le dipendenze.

## Installazione rapida (Windows PowerShell)

```powershell
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install Flask qrcode pillow requests
```

## Avviare il server

Esegui il server con:

```powershell
python main.py
```

Per default il server ascolta su `0.0.0.0:7000` in modalità debug (vedi `main.py`).

## Endpoint — uso minimo

Tutti gli endpoint restituiscono immagine PNG in caso di successo (`Content-Type: image/png`).

- GET /health
  - Verifica semplice dello stato: ritorna JSON `{ "status": "ok" }`.

- GET, POST /qr
  - Genera un QR a partire da un testo.
  - Parametri utili (query string o JSON/form-data):
    - `text` : testo da codificare (obbligatorio)
    - `logo` : URL pubblico opzionale di un'immagine da inserire al centro del QR
    - `size` : dimensione finale in pixel (default 600)
    - `border` : bordo del QR (default 4)
    - `fill` : colore dei moduli (default `black`)
    - `back` : colore di sfondo (default `white`)
    - `ec` : livello di correzione errori (`L`, `M`, `Q`, `H`, default `H`)

- GET /qr-link
  - Genera un QR che punta a un URL: passare `?url=https://...`.
  - L'URL viene validato (deve avere schema `http` o `https`).

- POST /qr-legacy
  - Endpoint di compatibilità: serializza i campi ricevuti (form o JSON) e genera un QR contenente quei dati.

Esempi rapidi

Con curl (POST JSON):

```powershell
curl -X POST http://localhost:7000/qr \
  -H "Content-Type: application/json" \
  -d '{"text":"Ciao","logo":"https://example.com/logo.png"}' \
  --output qr.png
```

Con Python (requests):

```python
import requests

resp = requests.post('http://localhost:7000/qr', json={"text":"Ciao"})
if resp.status_code == 200:
    with open('qr.png', 'wb') as f:
        f.write(resp.content)
else:
    print('Errore', resp.status_code, resp.text)
```

## Note pratiche
- Logo: il server tenta di scaricare l'immagine dal `logo` URL. Se il download fallisce o l'immagine non è valida, il QR viene comunque generato senza logo (viene loggato un warning).
- Limiti: `main.py` applica limiti pratici a parametri come `size` e `border` per evitare output troppo grandi.
- CORS: è abilitato per sviluppo (`Access-Control-Allow-Origin: *`). Se distribuisci in produzione, valuta di restringere le origini.

## Prossimi passi 
- Creazione di un interfaccia tramite React

