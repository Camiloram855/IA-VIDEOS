#!/usr/bin/env python3
"""Panel web del estudio (solo con módulos estándar de Python).

  python run.py --gui       (o python estudio_ui.py)
Abre http://127.0.0.1:8765 en tu navegador.
"""
import html
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

ESTADO = {"proceso": None, "log": [], "codigo": None, "cmd": ""}
LOCK = threading.Lock()
ESTADO.update(corriendo=False, resultado=None)
PUERTO = 8765


# ------------------------------------------------------------------ trabajos
def _ejecutar_job(cmd):
    ESTADO["cmd"] = " ".join(str(c) for c in cmd)
    ESTADO["codigo"] = None
    ESTADO["log"] = []
    try:
        proc = subprocess.Popen(
            [str(c) for c in cmd], cwd=RAIZ,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", bufsize=1)
        ESTADO["proceso"] = proc
        for linea in proc.stdout:
            ESTADO["log"].append(linea.rstrip())
            ESTADO["log"] = ESTADO["log"][-400:]
        proc.wait()
        ESTADO["codigo"] = proc.returncode
    except Exception as e:
        ESTADO["log"].append(f"ERROR: {e}")
        ESTADO["codigo"] = 1
    finally:
        ESTADO["proceso"] = None
        ESTADO['corriendo'] = False


# -------------------------------------------------------------------- rutas
def _guiones():
    return sorted((RAIZ / "guiones").glob("*.json"))


class Manejador(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silenciar access log
        pass

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_cuerpo(self):
        largo = int(self.headers.get("Content-Length", 0))
        if not 0 <= largo <= 5*1024*1024:
            raise ValueError('El JSON supera el límite de 5 MB.')
        return json.loads(self.rfile.read(largo) or b"{}") if largo else {}

    def _archivo(self, ruta, tipo):
        try:
            size = Path(ruta).stat().st_size
        except OSError:
            self.send_error(404)
            return
        start, end = 0, size-1
        rango=self.headers.get('Range')
        if rango:
            import re
            m=re.fullmatch(r'bytes=(\d*)-(\d*)', rango)
            if not m or not any(m.groups()):
                return self.send_error(416)
            if m[1]:
                start=int(m[1]); end=min(int(m[2]),end) if m[2] else end
            else:
                start=max(0,size-int(m[2]))
            if start>end or start>=size:
                return self.send_error(416)
        self.send_response(206 if rango else 200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(end-start+1))
        self.send_header('Accept-Ranges','bytes')
        if rango:
            self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with open(ruta,'rb') as f:
                f.seek(start); remaining=end-start+1
                while remaining:
                    chunk=f.read(min(1024*1024,remaining))
                    if not chunk: break
                    self.wfile.write(chunk); remaining-=len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self._archivo(RAIZ / 'estudio/ui/importar.html', 'text/html; charset=utf-8')
        if u.path == '/avanzado':
            return self._archivo(RAIZ / "estudio" / "ui" / "index.html", "text/html; charset=utf-8")
        if u.path == "/api/guiones":
            return self._json([{"nombre": p.stem, "ruta": str(p)} for p in _guiones()])
        if u.path == "/api/guion":
            ruta = Path(parse_qs(u.query)["ruta"][0])
            return self._json({"ruta": str(ruta), "contenido": ruta.read_text(encoding="utf-8")})
        if u.path == "/api/estado":
            return self._json({
                "corriendo": ESTADO['corriendo'],
                "resultado": ESTADO['resultado'] if ESTADO['codigo']==0 else None,
                "codigo": ESTADO["codigo"],
                "cmd": ESTADO["cmd"],
                "log": "\n".join(ESTADO["log"][-120:]),
            })
        if u.path == "/api/miniaturas":
            ruta = Path(parse_qs(u.query)["guion"][0])
            try:
                import json as _j
                g = _j.loads(ruta.read_text(encoding="utf-8"))
                from estudio.util import slug, RAIZ as _R
                carpeta = _R / "salida" / slug(g.get("titulo", "video"))
                imgs = sorted((carpeta / "imagenes").glob("*.png"))
                final = carpeta / "final.mp4"
                return self._json({
                    "carpeta": str(carpeta),
                    "final": f"/media/{final.relative_to(_R).as_posix()}" if final.exists() else None,
                    "escenas": [{"n": int(p.stem), "url": f"/media/{p.relative_to(_R).as_posix()}"}
                                for p in imgs],
                })
            except Exception as e:
                return self._json({"error": str(e)}, 400)
        if u.path.startswith("/media/"):
            ruta = RAIZ / unquote(u.path[len("/media/"):])
            ruta = ruta.resolve()
            if not ruta.is_relative_to(RAIZ.resolve()):
                return self.send_error(403)
            tipos = {".png": "image/png", ".mp4": "video/mp4", ".jpg": "image/jpeg",
                     ".wav": "audio/wav", ".mp3": "audio/mpeg"}
            return self._archivo(ruta, tipos.get(ruta.suffix.lower(), "application/octet-stream"))
        self.send_error(404)

    def do_POST(self):
        try:
            origin=self.headers.get('Origin')
            if origin and urlparse(origin).netloc != self.headers.get('Host'):
                return self._json({'error':'Origen no permitido'},403)
            return self._post()
        except (ValueError, KeyError, OSError, TypeError, RuntimeError) as e:
            return self._json({'error':str(e)},400)

    def _post(self):
        u = urlparse(self.path)
        if u.path == '/api/subir':
            name=parse_qs(u.query).get('nombre',['archivo'])[0]
            ext=Path(name).suffix.lower()
            if ext not in ('.png','.jpg','.jpeg','.webp','.mp3','.wav','.m4a','.ogg'):
                raise ValueError('Formato no admitido. Usa PNG/JPG/WebP o MP3/WAV/M4A/OGG.')
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=200*1024*1024:
                raise ValueError('El archivo debe pesar entre 1 byte y 200 MB.')
            folder=RAIZ/'assets/subidos'; folder.mkdir(exist_ok=True)
            p=folder/(uuid.uuid4().hex+ext)
            with p.open('wb') as f:
                left=length
                while left:
                    chunk=self.rfile.read(min(left,1024*1024))
                    if not chunk: raise ValueError('Carga incompleta')
                    f.write(chunk); left-=len(chunk)
            if ext in ('.png','.jpg','.jpeg','.webp'):
                from PIL import Image
                with Image.open(p) as im: im.verify()
            else:
                from estudio.util import duracion
                if not 0<duracion(p)<=1800: raise ValueError('Audio vacío o de más de 30 minutos.')
            return self._json({'ruta':p.relative_to(RAIZ).as_posix(),'nombre':name})
        datos = self._leer_cuerpo()
        if u.path == '/api/importado':
            from estudio.importado import validar,ruta_local
            g=datos['guion']; validar(g)
            ruta_local(datos['audio'])
            for s in g['escenas']: ruta_local(s['archivo_imagen'])
            with LOCK:
                if ESTADO['corriendo']:
                    return self._json({'error':'Ya hay una producción en curso.'},409)
                job=RAIZ/'salida'/('importado-'+uuid.uuid4().hex[:12]); job.mkdir()
                manifest=job/'proyecto.json'
                manifest.write_text(json.dumps(datos,ensure_ascii=False,indent=2),encoding='utf-8')
                base='/media/'+job.relative_to(RAIZ).as_posix()
                ESTADO.update(corriendo=True,codigo=None,log=[],resultado={'video':base+'/final.mp4','subtitulos':base+'/subtitulos.srt','proyecto':base+'/proyecto.json'})
                threading.Thread(target=_ejecutar_job,args=([sys.executable,'-u','-m','estudio.importado',manifest],),daemon=True).start()
            return self._json({'ok':True})
        if u.path == "/api/guion":
            ruta = Path(datos["ruta"])
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(datos["contenido"], encoding="utf-8")
            return self._json({"ok": True, "ruta": str(ruta)})
        if u.path == "/api/crear":
            from estudio.util import slug
            tema = datos.get("tema", "nuevo video")
            formato = datos.get("formato", "short")
            ruta = RAIZ / "guiones" / f"{slug(tema)}.json"
            guion = {"titulo": tema, "formato": formato, "personaje": "",
                     "descripcion": "", "etiquetas": [], "aviso_ia": True,
                     "genero_musica": None, "escenas": [
                         {"texto": "", "imagen": "", "emocion": "neutral",
                          "plano": "medio", "movimiento": "", "sfx": "", "pausa": 0}]}
            ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
            return self._json({"ok": True, "ruta": str(ruta)})
        if u.path == "/api/validar":
            try:
                g = json.loads(datos["contenido"])
                from estudio import guion as gm
                gm.migrar(g)
                errores, avisos = gm.validar(g)
                return self._json({"errores": errores, "avisos": avisos})
            except Exception as e:
                return self._json({"errores": [f"JSON inválido: {e}"], "avisos": []})
        if u.path == "/api/ejecutar":
            if ESTADO['corriendo']:
                return self._json({"error": "Ya hay una producción en curso."}, 409)
            cmd = [sys.executable, RAIZ / "run.py", datos["guion"],
                   "--etapa", datos.get("etapa", "todo")]
            if datos.get("motor_voz"):
                cmd += ["--motor-voz", datos["motor_voz"]]
            if datos.get("motor_imagen"):
                cmd += ["--motor-imagen", datos["motor_imagen"]]
            if datos.get("animacion"):
                cmd += ["--animacion", datos["animacion"]]
            if datos.get("escena"):
                cmd += ["--escena", str(datos["escena"])]
            if datos.get("forzar"):
                cmd += ["--forzar"]
            ESTADO.update(corriendo=True,resultado=None)
            threading.Thread(target=_ejecutar_job, args=(cmd,), daemon=True).start()
            return self._json({"ok": True})
        if u.path == "/api/detener":
            proc = ESTADO.get("proceso")
            if proc:
                proc.kill()
                ESTADO["log"].append("(detenido por el usuario)")
            return self._json({"ok": True})
        if u.path == "/api/abrir":
            subprocess.Popen(["explorer", os.path.normpath(datos["ruta"])])
            return self._json({"ok": True})
        self.send_error(404)


def abrir():
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    url = f"http://127.0.0.1:{PUERTO}"
    print(f"Estudio abierto en {url}  (Ctrl+C para cerrar)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Cerrando estudio.")


if __name__ == "__main__":
    abrir()
