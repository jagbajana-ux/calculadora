import ast
import operator

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import platform

import database

# Solo en computadora: en el celular la app usa toda la pantalla
if platform not in ("android", "ios"):
    Window.size = (360, 640)
Window.clearcolor = (0.09, 0.10, 0.13, 1)

OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

COLOR_NUMERO = (0.20, 0.22, 0.27, 1)
COLOR_OPERADOR = (0.26, 0.30, 0.38, 1)
COLOR_LIMPIAR = (0.58, 0.24, 0.26, 1)
COLOR_BORRAR = (0.35, 0.26, 0.29, 1)
COLOR_IGUAL = (0.18, 0.54, 0.88, 1)
COLOR_HISTORIAL = (0.22, 0.25, 0.32, 1)


def evaluar(expresion):
    """Evalúa una expresión aritmética de forma segura (sin usar eval)."""

    def _ev(nodo):
        if isinstance(nodo, ast.Expression):
            return _ev(nodo.body)
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
            return nodo.value
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in OPERADORES:
            return OPERADORES[type(nodo.op)](_ev(nodo.left), _ev(nodo.right))
        if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in OPERADORES:
            return OPERADORES[type(nodo.op)](_ev(nodo.operand))
        raise ValueError("Expresión no válida")

    expr = expresion.replace("×", "*").replace("÷", "/")
    resultado = _ev(ast.parse(expr, mode="eval"))
    if isinstance(resultado, float) and resultado.is_integer():
        resultado = int(resultado)
    elif isinstance(resultado, float):
        resultado = round(resultado, 10)
    return resultado


def _color_boton(texto):
    if texto == "C":
        return COLOR_LIMPIAR
    if texto == "DEL":
        return COLOR_BORRAR
    if texto == "=":
        return COLOR_IGUAL
    if texto in ("(", ")", "÷", "×", "-", "+"):
        return COLOR_OPERADOR
    return COLOR_NUMERO


class RoundedButton(Button):
    """Botón con esquinas redondeadas y efecto sutil al presionar."""

    def __init__(self, fill_color=COLOR_NUMERO, radius=14, **kwargs):
        super().__init__(
            background_normal="",
            background_down="",
            background_color=(0, 0, 0, 0),
            **kwargs,
        )
        self._fill_color = fill_color
        with self.canvas.before:
            self._bg_color = Color(*fill_color)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
        self.bind(pos=self._sync_bg, size=self._sync_bg, state=self._on_state)

    def _sync_bg(self, *_):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def _on_state(self, _, state):
        factor = 1.18 if state == "down" else 1.0
        r, g, b, a = self._fill_color
        self._bg_color.rgba = (min(r * factor, 1.0), min(g * factor, 1.0), min(b * factor, 1.0), a)


class Calculadora(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", spacing=10, padding=14, **kwargs)

        caja_pantalla = BoxLayout(
            orientation="vertical", padding=(16, 10), spacing=2, size_hint_y=0.22
        )
        with caja_pantalla.canvas.before:
            Color(0.14, 0.16, 0.21, 1)
            self._pantalla_bg = RoundedRectangle(
                pos=caja_pantalla.pos, size=caja_pantalla.size, radius=[12]
            )
        caja_pantalla.bind(
            pos=self._actualizar_fondo_pantalla, size=self._actualizar_tamano_caja
        )

        self.pantalla = TextInput(
            text="0",
            font_size="38sp",
            multiline=False,
            keyboard_mode="managed",
            halign="right",
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            foreground_color=(0.97, 0.98, 1, 1),
            cursor_color=(0.18, 0.54, 0.88, 1),
            cursor_width="2sp",
            padding=(0, 14, 0, 0),
            size_hint_y=0.65,
        )
        self.pantalla.bind(
            text=lambda *_: self._actualizar_vista_previa(),
            on_text_validate=lambda *_: self.calcular(),
        )

        self.vista_previa = Label(
            text="",
            font_size="20sp",
            color=(0.62, 0.68, 0.78, 1),
            halign="right",
            valign="top",
            size_hint_y=0.35,
        )
        self.vista_previa.bind(size=lambda w, s: setattr(w, "text_size", s))

        caja_pantalla.add_widget(self.pantalla)
        caja_pantalla.add_widget(self.vista_previa)
        self.add_widget(caja_pantalla)

        btn_hist = RoundedButton(
            text="Historial",
            font_size="16sp",
            bold=True,
            fill_color=COLOR_HISTORIAL,
            radius=12,
            color=(0.90, 0.93, 0.98, 1),
            size_hint_y=0.08,
            on_release=self.mostrar_historial,
        )
        self.add_widget(btn_hist)

        grid = GridLayout(cols=4, spacing=8, size_hint_y=0.70)
        botones = [
            "C", "DEL", "(", ")",
            "7", "8", "9", "÷",
            "4", "5", "6", "×",
            "1", "2", "3", "-",
            "0", ".", "=", "+",
        ]
        for texto in botones:
            grid.add_widget(
                RoundedButton(
                    text=texto,
                    font_size="25sp",
                    bold=True,
                    fill_color=_color_boton(texto),
                    radius=14,
                    color=(0.96, 0.97, 1, 1),
                    on_release=self.presionar,
                )
            )
        self.add_widget(grid)

    def _actualizar_fondo_pantalla(self, widget, pos):
        self._pantalla_bg.pos = pos

    def _actualizar_tamano_caja(self, widget, size):
        self._pantalla_bg.size = size

    def _actualizar_vista_previa(self):
        expresion = self.pantalla.text
        if expresion in ("", "0", "Error"):
            self.vista_previa.text = ""
            return
        try:
            resultado = str(evaluar(expresion))
            self.vista_previa.text = f"= {resultado}" if resultado != expresion else ""
        except Exception:
            self.vista_previa.text = ""

    def presionar(self, boton):
        texto = boton.text
        actual = self.pantalla.text

        if texto == "C":
            self.pantalla.text = "0"
        elif texto == "DEL":
            if actual in ("0", "Error"):
                self.pantalla.text = "0"
            else:
                self.pantalla.do_backspace()
                if not self.pantalla.text:
                    self.pantalla.text = "0"
        elif texto == "=":
            self.calcular()
        else:
            if actual in ("0", "Error"):
                self.pantalla.text = texto
                self.pantalla.cursor = (len(texto), 0)
            else:
                self.pantalla.insert_text(texto)

    def calcular(self):
        expresion = self.pantalla.text
        try:
            resultado = evaluar(expresion)
        except Exception:
            self.pantalla.text = "Error"
            self.vista_previa.text = ""
            return
        database.guardar_operacion(expresion, resultado)
        self.pantalla.text = str(resultado)
        self.vista_previa.text = ""

    def mostrar_historial(self, *_):
        contenido = BoxLayout(orientation="vertical", spacing=8, padding=8)

        lista = GridLayout(cols=1, spacing=6, size_hint_y=None)
        lista.bind(minimum_height=lista.setter("height"))

        registros = database.obtener_historial()
        if not registros:
            lista.add_widget(
                Label(
                    text="Sin operaciones todavía",
                    color=(0.75, 0.78, 0.85, 1),
                    size_hint_y=None,
                    height=dp(50),
                )
            )
        for _id, expresion, resultado in registros:
            b = RoundedButton(
                text=f"{expresion} = {resultado}",
                markup=True,
                halign="right",
                valign="middle",
                padding=(dp(12), dp(6)),
                fill_color=COLOR_NUMERO,
                radius=10,
                color=(0.95, 0.96, 1, 1),
                size_hint_y=None,
                height=dp(76),
            )
            b.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(24), s[1])))
            b.expresion = expresion
            b.bind(on_release=lambda w: self.usar_operacion(w.expresion))
            lista.add_widget(b)

        scroll = ScrollView()
        scroll.add_widget(lista)
        contenido.add_widget(scroll)

        fila = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.popup = Popup(title="Historial", content=contenido, size_hint=(0.92, 0.82))
        fila.add_widget(
            RoundedButton(
                text="Borrar todo",
                font_size="14sp",
                fill_color=COLOR_LIMPIAR,
                radius=10,
                bold=True,
                on_release=self.borrar_historial,
            )
        )
        fila.add_widget(
            RoundedButton(
                text="Cerrar",
                font_size="14sp",
                fill_color=COLOR_OPERADOR,
                radius=10,
                bold=True,
                on_release=self.popup.dismiss,
            )
        )
        contenido.add_widget(fila)
        self.popup.open()

    def usar_operacion(self, expresion):
        self.pantalla.text = expresion
        self._actualizar_vista_previa()
        self.popup.dismiss()

    def borrar_historial(self, *_):
        database.borrar_historial()
        self.popup.dismiss()


class CalculadoraApp(App):
    def build(self):
        self.title = "Calculadora"
        database.crear_tabla()
        return Calculadora()


aplicacion = CalculadoraApp()
aplicacion.run()