"""Lo que se mueve en una herramienta: deslizadores, listas y opciones. Cada control es un campo de un formulario y lo elegido va en la dirección, así que
cualquier cuenta se puede guardar, compartir o abrir sin JavaScript. web/js/elige.js cambia la página sin recargar.

    c = Controles("/camino", elige)
    ritmo = c.numero("ritmo", 3, 0, 10)          lo que viene en la dirección, dentro de sus límites
    c.desliza("ritmo", "Ritmo de los precios", ritmo, 0, 10, .1, "% anual")
"""
import math
from html import escape
from urllib.parse import urlencode

from app.dibujo import num


class Controles:
    def __init__(self, ruta, elige):
        self.ruta, self.elige, self.v = ruta, elige, {}  # v: lo que se usa, ya revisado

    def numero(self, clave, defecto, de, a, dec=1):
        """Un número de la dirección. Si no se entiende, el de siempre; si se pasa, el límite."""
        try:
            x = float(str(self.elige.get(clave, "")).replace(",", "").replace("−", "-"))
            x = min(max(x, de), a) if math.isfinite(x) else defecto
        except ValueError:
            x = defecto
        self.v[clave] = round(x, dec) if dec else int(round(x))
        return self.v[clave]

    def opcion(self, clave, defecto, opciones):
        x = self.elige.get(clave)
        self.v[clave] = x if x in opciones else defecto
        return self.v[clave]

    def liga(self, **cambios):
        """La dirección de esta misma página con otra elección."""
        return self.ruta + "?" + urlencode({k: v for k, v in (self.v | cambios).items() if v not in (None, "")})

    def consulta(self):
        """Lo elegido, para compartir la dirección. Vacío si nadie eligió nada."""
        return self.liga().removeprefix(self.ruta) if any(k in self.v for k in self.elige) else ""

    # ------------------------------------------------------------ cómo se dibujan
    def forma(self, *campos, nombre="Elige", boton="Calcular"):
        """La ventana de los mandos. Lo elegido con un enlace se conserva como campo oculto."""
        texto = "".join(campos)
        ocultos = "".join(f'<input type="hidden" name="{k}" value="{escape(str(v))}">' for k, v in self.v.items() if f'name="{k}"' not in texto and v not in (None, ""))
        return f'<form class="mandos" action="{self.ruta}" data-elige><p class="barra">{escape(nombre)}</p>{ocultos}{texto}<noscript><button class="boton">{escape(boton)}</button></noscript></form>'

    def desliza(self, clave, nombre, de, a, paso, unidad="", dec=1, ayuda=""):
        v = self.v[clave]
        return (f'<label class="desliza"><span>{escape(nombre)} <output data-unidad="{escape(unidad)}" data-dec="{dec}">{num(v, dec)}{escape(unidad)}</output></span>'
                f'<input type="range" id="{clave}" name="{clave}" min="{de}" max="{a}" step="{paso}" value="{v}">{f"<small>{escape(ayuda)}</small>" if ayuda else ""}</label>')

    def lista(self, clave, nombre, opciones):
        """`opciones` es {valor: nombre} o {grupo: {valor: nombre}}."""
        una = lambda k, n: f'<option value="{escape(k)}"{" selected" if k == self.v[clave] else ""}>{escape(n)}</option>'
        dentro = "".join(f'<optgroup label="{escape(k)}">{"".join(una(*x) for x in n.items())}</optgroup>' if isinstance(n, dict) else una(k, n) for k, n in opciones.items())
        return f'<label class="campo"><span>{escape(nombre)}</span><select id="{clave}" name="{clave}">{dentro}</select></label>'

    def escribe(self, clave, nombre, tipo="number", antes="", despues="", **atributos):
        extra = "".join(f' {k}="{escape(str(v))}"' for k, v in atributos.items())
        return (f'<label class="campo"><span>{escape(nombre)}</span><span class="cifra-libre">{f"<i>{antes}</i>" if antes else ""}<input type="{tipo}" id="{clave}" name="{clave}" value="{escape(str(self.v[clave]))}"{extra}>'
                f'{f"<i>{despues}</i>" if despues else ""}</span></label>')

    def botones(self, clave, nombre, opciones):
        """Unas cuantas opciones a la vista, cada una con su enlace."""
        return (f'<div class="con-nombre"><span>{escape(nombre)}</span><div class="seg" role="group" aria-label="{escape(nombre)}">' + "".join(
            f'<a href="{escape(self.liga(**{clave: k}))}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if k == self.v[clave] else ""}>{escape(n)}</a>' for k, n in opciones.items()) + "</div></div>")
