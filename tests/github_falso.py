"""Un GitHub de mentira y un borrador del boletín, para probar que se publica sin tocar el repositorio. Lo usan tests/cuaderno.py y tests/test_borrador.py."""
import base64, hashlib

from app import boletin, github

PUNTO = "La inflación anual pasó de [3.80](mx_inflacion_q@2026-11-q2) a [4.68 %](mx_inflacion_q@2026-12-q1) en la primera quincena de diciembre."


def borrador():
    """La edición de diciembre con otra fecha y lo que se pide desde enero. Es un texto de prueba."""
    texto = (boletin.CARPETA / "2026-12.toml").read_text().replace('edicion = "2026-12"', f'edicion = "2027-01"\npuntos = ["{PUNTO}"]\nno_sabemos = ["Si el jitomate cederá."]')
    return {"boletin/2027-01.toml": texto, "boletin/2027-01.json": (boletin.CARPETA / "2026-12.json").read_text()}


class GitHub:
    """Lo que usa el sitio de la API: leer y guardar archivos, ver los pull requests abiertos e integrar uno. `pulls` es {número: dict(rama, archivos, …)}."""
    def __init__(self, principal, pulls):
        self.ramas, self.pulls, self.pedidos, self.tropiezos = dict(main=principal) | {x["rama"]: x["archivos"] for x in pulls.values()}, pulls, [], 0

    def version(self, rama):
        return hashlib.sha1(repr(sorted(self.ramas[rama].items())).encode()).hexdigest()

    def pide(self, metodo, ruta, dice=None, params=None, **cuerpo):
        self.pedidos.append((metodo, ruta, cuerpo))
        falla = lambda n: github.NoSePudo((dice or {}).get(n, f"error {n}"), n)
        blob = lambda x: hashlib.sha1(x.encode()).hexdigest()
        if ruta == "pulls":
            return [dict(number=n, html_url=f"https://github.com/ejemplo/pull/{n}", base=dict(ref="main", repo=dict(id=1)), head=dict(ref=x["rama"], sha=self.version(x["rama"]), repo=dict(id=x.get("copia", 1)))) for n, x in self.pulls.items()]
        if ruta.startswith("pulls/"):
            _, n, que = ruta.split("/")
            x = self.pulls[int(n)]
            if que == "files":
                return [dict(filename=a, status="modified" if a in self.ramas["main"] else "added") for a in x["archivos"]][:params["per_page"]]
            if self.tropiezos:
                self.tropiezos -= 1
                raise falla(405)
            if cuerpo["sha"] != self.version(x["rama"]):
                raise falla(409)
            self.ramas["main"] |= x["archivos"]
            del self.pulls[int(n)]
            return dict(sha="abc", merged=True)
        nombre = ruta.removeprefix("contents/")
        rama = next(r for r in self.ramas if (params or {}).get("ref", cuerpo.get("branch")) in (r, self.version(r)))
        archivos = self.ramas[rama]
        if metodo == "GET":
            if nombre not in archivos:
                raise falla(404)
            return dict(content=base64.b64encode(archivos[nombre].encode()).decode(), sha=blob(archivos[nombre]))
        if nombre in archivos and cuerpo.get("sha") != blob(archivos[nombre]):
            raise falla(409)
        archivos[nombre] = base64.b64decode(cuerpo["content"]).decode()
        return dict(commit=dict(html_url=f"https://github.com/ejemplo/commit/{nombre}", sha=self.version(rama)))
