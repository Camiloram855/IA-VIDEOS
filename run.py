"""Panel local de creación de videos."""
import json
import subprocess
import sys
import threading
import webbrowser
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

RAIZ = Path(__file__).resolve().parent

ESTADO = {"log": [], "codigo": None}
LOCK = threading.Lock()
ESTADO.update(corriendo=False, resultado=None)
PUERTO = 8765


# ------------------------------------------------------------------ trabajos
def _ejecutar_job(cmd):
    ESTADO["codigo"] = None
    ESTADO["log"] = []
    try:
        proc = subprocess.Popen(
            [str(c) for c in cmd], cwd=RAIZ,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", bufsize=1)
        for linea in proc.stdout:
            ESTADO["log"].append(linea.rstrip())
            ESTADO["log"] = ESTADO["log"][-400:]
        proc.wait()
        ESTADO["codigo"] = proc.returncode
    except Exception as e:
        ESTADO["log"].append(f"ERROR: {e}")
        ESTADO["codigo"] = 1
    finally:
        ESTADO['corriendo'] = False


# -------------------------------------------------------------------- rutas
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
            return self._archivo(RAIZ / 'estudio/ui/index.html', 'text/html; charset=utf-8')
        if u.path == "/api/estado":
            return self._json({
                "corriendo": ESTADO['corriendo'],
                "resultado": ESTADO['resultado'] if ESTADO['codigo']==0 else None,
                "codigo": ESTADO["codigo"],
                "log": "\n".join(ESTADO["log"][-120:]),
            })
        if u.path.startswith("/media/"):
            ruta = RAIZ / unquote(u.path[len("/media/"):])
            ruta = ruta.resolve()
            if not ruta.is_relative_to(RAIZ) or ruta.suffix.lower() not in {
                '.png', '.jpg', '.jpeg', '.webp', '.mp4', '.wav', '.mp3', '.m4a', '.ogg', '.srt', '.json'
            }:
                return self.send_error(403)
            tipos = {".json": "application/json; charset=utf-8", ".png": "image/png", ".mp4": "video/mp4", ".jpg": "image/jpeg",
                     ".wav": "audio/wav", ".mp3": "audio/mpeg"}
            return self._archivo(ruta, tipos.get(ruta.suffix.lower(), "application/octet-stream"))
        if u.path.startswith('/api/'):
            return self._json({'error': 'Función no disponible. Reinicia el estudio y actualiza la página.'}, 404)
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
            if ext not in ('.png','.jpg','.jpeg','.webp','.mp3','.wav','.m4a','.ogg','.mp4'):
                raise ValueError('Formato no admitido. Usa PNG/JPG/WebP, MP3/WAV/M4A/OGG o MP4.')
            length=int(self.headers.get('Content-Length',0))
            if not 0<length<=200*1024*1024:
                raise ValueError('El archivo debe pesar entre 1 byte y 200 MB.')
            folder=RAIZ/'assets/subidos'; folder.mkdir(parents=True, exist_ok=True)
            p=folder/(uuid.uuid4().hex+ext)
            try:
                with p.open('wb') as f:
                    left=length
                    while left:
                        chunk=self.rfile.read(min(left,1024*1024))
                        if not chunk: raise ValueError('Carga incompleta')
                        f.write(chunk); left-=len(chunk)
                if ext in ('.png','.jpg','.jpeg','.webp'):
                    from PIL import Image
                    with Image.open(p) as im: im.verify()
                elif ext == '.mp4':
                    from estudio.importado import duracion_video
                    duracion_video(p)
                else:
                    from estudio.util import duracion
                    if not 0<duracion(p)<=1800: raise ValueError('Audio vacío o de más de 30 minutos.')
            except Exception:
                p.unlink(missing_ok=True)
                raise
            return self._json({'ruta':p.relative_to(RAIZ).as_posix(),'nombre':name})
        datos = self._leer_cuerpo()
        if u.path == '/api/narracion':
            if self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}':
                return self._json({'error': 'Origen no permitido'}, 403)
            from estudio.narracion import generar
            ruta = generar(datos['voz'], datos['texto'])
            return self._json({'ruta': ruta.relative_to(RAIZ).as_posix()})
        if u.path == '/api/importado':
            from estudio.importado import validar,ruta_local,recurso_visual,duracion_video
            g=datos['guion']; validar(g)
            ruta_local(datos['audio'])
            if datos.get('video_base'):
                duracion_video(ruta_local(datos['video_base']))
            else:
                for s in g['escenas']:
                    recurso_visual(s)
            with LOCK:
                if ESTADO['corriendo']:
                    return self._json({'error':'Ya hay una producción en curso.'},409)
                job=RAIZ/'salida'/('importado-'+uuid.uuid4().hex[:12]); job.mkdir(parents=True)
                manifest=job/'proyecto.json'
                manifest.write_text(json.dumps(datos,ensure_ascii=False,indent=2),encoding='utf-8')
                base='/media/'+job.relative_to(RAIZ).as_posix()
                ESTADO.update(corriendo=True,codigo=None,log=[],resultado={'video':base+'/final.mp4','subtitulos':base+'/subtitulos.srt','proyecto':base+'/proyecto.json'})
                threading.Thread(target=_ejecutar_job,args=([sys.executable,'-X','utf8','-u','-m','estudio.importado',manifest],),daemon=True).start()
            return self._json({'ok':True})
        return self._json({'error': 'Función no disponible. Reinicia el estudio y actualiza la página.'}, 404)


class ServidorEstudio(ThreadingHTTPServer):
    allow_reuse_address = False
    allow_reuse_port = False

    def server_bind(self):
        import socket
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def abrir():
    url = f"http://127.0.0.1:{PUERTO}"
    try:
        servidor = ServidorEstudio(("127.0.0.1", PUERTO), Manejador)
    except OSError as exc:
        if getattr(exc, "winerror", None) not in (10048, 10013):
            raise
        from urllib.request import urlopen
        with urlopen(url + "/api/estado", timeout=3) as respuesta:
            if "corriendo" not in json.load(respuesta):
                raise RuntimeError("El puerto del estudio está ocupado.") from exc
        webbrowser.open(url)
        return
    print(f"Estudio abierto en {url}  (Ctrl+C para cerrar)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Cerrando estudio.")


if __name__ == "__main__":
    abrir()
