"""Serveur web (bibliothèque standard). Lancer : python backend/app.py puis ouvrir http://localhost:8000"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import core

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INDEX = PROJECT_ROOT / "static" / "index.html"
STYLESHEET = INDEX.parent / "css/style.css"
BACKGROUND_VIDEO = INDEX.parent / "media/background.mp4"
SCRIPT = INDEX.parent / "js/script.js"

class Handler(BaseHTTPRequestHandler):
    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}") if n < 100_000 else {}

    def do_GET(self):
        if self.path == "/":
            body = INDEX.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/css/style.css":
            body = STYLESHEET.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/js/script.js":
            body = SCRIPT.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/media/background.mp4":
            body = BACKGROUND_VIDEO.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/comptes":
            self._json({"comptes": core.lister_comptes()})
        else:
            self._json({"erreur": "Introuvable"}, 404)

    def do_POST(self):
        try:
            d = self._body()
            if self.path == "/api/valider":
                self._json({"erreurs": core.valider_mot_de_passe(str(d.get("mot_de_passe", "")))})
            elif self.path == "/api/generer":
                mdp = core.generer_mot_de_passe(int(d.get("longueur", 16)),
                    bool(d.get("majuscules")), bool(d.get("minuscules")),
                    bool(d.get("chiffres")), bool(d.get("speciaux")))
                self._json({"mot_de_passe": mdp})
            elif self.path == "/api/enregistrer":
                r = core.enregistrer(str(d.get("compte", "")), str(d.get("mot_de_passe", "")))
                self._json(r, 200 if r["ok"] else 400)
            else:
                self._json({"erreur": "Introuvable"}, 404)
        except (ValueError, TypeError) as e:
            self._json({"ok": False, "erreurs": [str(e)]}, 400)

if __name__ == "__main__":
    print("Serveur sur http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
