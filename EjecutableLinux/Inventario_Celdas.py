import flet as ft
import psycopg2
from psycopg2 import extras
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
import os
import sys
import re
from dotenv import load_dotenv
import asyncio
from datetime import datetime
import subprocess

BASE_DIR = (
    os.path.dirname(sys.executable)
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
load_dotenv(dotenv_path=os.path.join(BASE_DIR, ".env"))

ARGON2_HASHER = PasswordHasher()


def generar_hash_credencial(credencial):
    """Genera un hash Argon2id para una contraseña o PIN."""
    return ARGON2_HASHER.hash(str(credencial))


def verificar_hash_credencial(hash_guardado, credencial):
    """Verifica una credencial contra un hash Argon2id."""
    try:
        return ARGON2_HASHER.verify(str(hash_guardado), str(credencial))
    except (VerifyMismatchError, VerificationError, ValueError):
        return False


DB_PARAMS = {
    "host": os.getenv("TRONIX_DB_HOST"),
    "database": os.getenv("TRONIX_DB_NAME"),
    "user": os.getenv("TRONIX_DB_USER"),
    "password": os.getenv("TRONIX_DB_PASSWORD"),
    "port": os.getenv("TRONIX_DB_PORT"),
}


def ejecutar_consulta(query, params=None, retorno=False):
    conn = None
    resultado = []
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor(cursor_factory=extras.RealDictCursor)

        es_escritura = any(
            kw in query.upper()
            for kw in ["INSERT", "UPDATE", "DELETE", "REGISTRAR_CELDA", "RECHAZAR_CELDA"]
        )
        if es_escritura and sesion and sesion.id_usuario:
            cur.execute(
                "SELECT set_config('tronix.usuario_id', %s, true);",
                (str(sesion.id_usuario),),
            )
        cur.execute(query, params)
        if retorno:
            resultado = cur.fetchall()
        conn.commit()
        cur.close()
    except Exception as e:
        print("Error crítico en pasarela de datos SQL:", type(e).__name__)
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()
    return resultado


def ejecutar_transaccion(funcion_transaccion):
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor(cursor_factory=extras.RealDictCursor)

        if sesion and sesion.id_usuario:
            cur.execute(
                "SELECT set_config('tronix.usuario_id', %s, true);",
                (str(sesion.id_usuario),),
            )

        resultado = funcion_transaccion(cur)
        conn.commit()
        return resultado
    except Exception as e:
        if conn:
            conn.rollback()
        print("ERROR EN TRANSACCIÓN:", type(e).__name__)
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


class SesionSistema:
    def __init__(self):
        self.id_usuario = None
        self.username = None
        self.nombre_completo = None
        self.rol = None
        self.area = None

    def abrir_sesion(self, datos_usuario):
        self.id_usuario = datos_usuario["id_usuario"]
        self.username = datos_usuario["username"]
        self.nombre_completo = datos_usuario["nombre_completo"]
        self.rol = datos_usuario["rol"].upper()
        self.area = datos_usuario["area"]

    def cerrar_sesion(self):
        self.__init__()


sesion = SesionSistema()


def generar_pdf_registro_celdas(datos_ticket, lista_celdas):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        Image,
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    carpeta_solicitudes = os.path.join(BASE_DIR, "Solicitudes_Celdas")
    if not os.path.exists(carpeta_solicitudes):
        os.makedirs(carpeta_solicitudes)

    nombre_archivo = os.path.join(
        carpeta_solicitudes, f"Solicitud_{datos_ticket['folio']}.pdf"
    )
    doc = SimpleDocTemplate(
        nombre_archivo,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    story = []

    styles = getSampleStyleSheet()
    style_normal = styles["Normal"]
    style_empresa = ParagraphStyle(
        "NombreCorp", parent=style_normal, fontName="Helvetica-Bold", fontSize=20, alignment=1
    )
    style_titulo = ParagraphStyle(
        "TituloCorp", parent=style_normal, fontName="Helvetica", fontSize=14, alignment=1
    )
    style_bloque_folio = ParagraphStyle(
        "BloqueFolio", parent=style_normal, fontName="Helvetica", fontSize=12, alignment=2
    )
    style_campo = ParagraphStyle(
        "CampoCorp", parent=style_normal, fontName="Helvetica", fontSize=10, leading=14
    )
    style_tabla_header = ParagraphStyle(
        "TabHeader", parent=style_normal, fontName="Helvetica-Bold", fontSize=10, alignment=1
    )
    style_tabla_centro = ParagraphStyle(
        "TabCentro", parent=style_normal, fontName="Helvetica", fontSize=10, alignment=1
    )
    style_tabla_izq = ParagraphStyle(
        "TabIzq", parent=style_normal, fontName="Helvetica", fontSize=10, alignment=0
    )
    style_firma = ParagraphStyle(
        "FirmaStyle", parent=style_normal, fontName="Helvetica-Bold", fontSize=10, alignment=1
    )

    logo = Image(os.path.join(BASE_DIR, "Recursos", "Tronix_1.png"), width=80, height=65)

    header_data = [
        [
            logo,
            [
                Paragraph("<b>TRONIX TECHNOLOGY</b>", style_empresa),
                Spacer(4, 20),
                Paragraph("Solicitud de materiales de Almacén TX-Z01", style_titulo),
            ],
            Paragraph(
                f"Folio: <font color='#FA3907'><b>{datos_ticket['folio']}</b></font>",
                style_bloque_folio,
            ),
        ]
    ]

    header_table = Table(header_data, colWidths=[120, 300, 120])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, 0), "LEFT"),
                ("ALIGN", (2, 0), (2, 0), "RIGHT"),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 20))

    info_data = [
        [Paragraph(f"Fecha de Solicitud: &nbsp;&nbsp;<u>{datos_ticket['fecha']}</u>", style_campo), ""],
        [Paragraph(f"Solicitante: &nbsp;&nbsp;<u>{datos_ticket['solicitante']}</u>", style_campo), ""],
        [Paragraph(f"Departamento: &nbsp;&nbsp;<u>{datos_ticket['departamento']}</u>", style_campo), ""],
        [
            Paragraph(
                f"Acción: &nbsp;&nbsp;<u><font color='#2E7D32'><b>{datos_ticket['accion']}</b></font></u>",
                style_campo,
            ),
            "",
        ],
    ]

    info_table = Table(info_data, colWidths=[380, 160])
    info_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 20))

    tabla_articulos = [
        [
            Paragraph("Cantidad", style_tabla_header),
            Paragraph("Tamaño", style_tabla_header),
            Paragraph("Descripción", style_tabla_header),
            Paragraph("Observaciones", style_tabla_header),
        ]
    ]

    observacion_impresa = False
    for item in lista_celdas:
        cap_2_txt = f"{item['cap_2']:g} mAh" if item.get("cap_2") is not None else "N/A"
        cap_3_txt = f"{item['cap_3']:g} mAh" if item.get("cap_3") is not None else "N/A"

        desc_texto = (
            f"<b>ID:</b> {item['codigo']}<br/>"
            f"<b>Número de Celda:</b> {item['numero']}<br/>"
            f"<b>Química:</b> {item['quimica']}<br/>"
            f"<b>Resistencia Interna:</b> {item['resistencia']:g} Ω<br/>"
            f"<b>Cap. Nominal:</b> {item['cap_nominal']:g} mAh<br/>"
            f"<b>Capacidades:</b> C1: {item['cap_1']:g} mAh | C2: {cap_2_txt} | C3: {cap_3_txt}<br/>"
            f"<b>Cap. Total:</b> {item['cap_total']:g} mAh"
        )

        if not observacion_impresa:
            texto_capturado = (
                datos_ticket.get("observaciones", "").strip()
                if datos_ticket.get("observaciones")
                else ""
            )
            obs_texto = texto_capturado if texto_capturado else "Sin ninguna observación."
            observacion_impresa = True
        else:
            obs_texto = ""

        tabla_articulos.append(
            [
                Paragraph("1 pza", style_tabla_centro),
                Paragraph(str(item["tamano"]), style_tabla_centro),
                Paragraph(desc_texto, style_tabla_izq),
                Paragraph(obs_texto, style_tabla_izq),
            ]
        )

    ultima_fila = len(tabla_articulos) - 1
    art_table = Table(tabla_articulos, colWidths=[65, 85, 230, 160])
    art_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 1, colors.black),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("LINEBEFORE", (1, 0), (1, -1), 0.5, colors.black),
                ("LINEBEFORE", (2, 0), (2, -1), 0.5, colors.black),
                ("LINEBEFORE", (3, 0), (3, -1), 0.5, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("SPAN", (3, 1), (3, ultima_fila)),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    story.append(art_table)
    story.append(Spacer(1, 50))

    firmas_data = [
        [Paragraph("Firma del solicitante:", style_firma)],
        [Spacer(1, 35)],
        [Paragraph("________________________________________", style_firma)],
    ]

    firmas_table = Table(firmas_data, colWidths=[540])
    firmas_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )

    story.append(firmas_table)
    doc.build(story)
    return nombre_archivo


def main(page: ft.Page):
    BASE_WIDTH = 1500
    BASE_HEIGHT = 900

    import platform
    page.title = "Inventario CELDAS"
    if platform.system() == "Windows":
        page.window.icon = os.path.join(BASE_DIR, "Recursos", "IconoCeldas.ico")
    else:
        page.window.icon = os.path.join(BASE_DIR, "Recursos", "IconoCeldas.png")
    page.window.maximized = True
    page.padding = 0
    page.spacing = 0
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    page.fonts = {"fuente_logo": "techno_hideo_bold.ttf"}

    lienzo_interno = ft.Column(
        width=BASE_WIDTH,
        height=BASE_HEIGHT,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=45,
    )

    contenedor_escalado = ft.Container(
        content=lienzo_interno,
        width=BASE_WIDTH,
        height=BASE_HEIGHT,
        padding=ft.Padding.all(20),
        scale=ft.Scale(scale=1.0, alignment=ft.Alignment(0, 0)),
        alignment=ft.Alignment(0, 0),
    )

    def ajustar_escala(e=None):
        if not page.width or not page.height:
            return
        escala_x = page.width / BASE_WIDTH
        escala_y = page.height / BASE_HEIGHT
        contenedor_escalado.scale = ft.Scale(
            scale=min(escala_x, escala_y),
            alignment=ft.Alignment(0, 0),
        )
        page.update()

    page.on_resize = ajustar_escala
    page.controls.append(contenedor_escalado)

    class ListaRedirigida(list):
        def clear(self):
            lienzo_interno.controls.clear()

    page.controls = ListaRedirigida([contenedor_escalado])

    def _add_redirigido(*controls):
        tiene_appbar = any(isinstance(c, ft.AppBar) for c in controls)
        tiene_expand = any(getattr(c, "expand", False) for c in controls)
        if not tiene_appbar and not tiene_expand:
            lienzo_interno.alignment = ft.MainAxisAlignment.CENTER
            lienzo_interno.spacing = 20
        else:
            lienzo_interno.alignment = ft.MainAxisAlignment.START
            lienzo_interno.spacing = 10

        lienzo_interno.controls.extend(controls)
        page.update()

    page.add = _add_redirigido

    async def inicializar_escala_arranque():
        await asyncio.sleep(0.15)
        ajustar_escala()

    usuario_tarjeta_cache = None

    def evaluar_estado_bloqueo_usuario(id_usuario):
        res = ejecutar_consulta(
            """
            SELECT
                intentos_fallidos,
                bloqueo_permanente,
                bloqueado_hasta,
                EXTRACT(EPOCH FROM (bloqueado_hasta - CURRENT_TIMESTAMP)) AS segundos_restantes
            FROM public.usuarios_sistema
            WHERE id_usuario = %s;
            """,
            (id_usuario,),
            retorno=True,
        )
        if not res:
            return "OK", ""
        row = res[0]
        if row.get("bloqueo_permanente"):
            return (
                "PERMANENTE",
                "Cuenta bloqueada por múltiples intentos fallidos. Solicite el PIN de seguridad de un administrador.",
            )
        seg = row.get("segundos_restantes")
        if seg is not None and float(seg) > 0:
            seg_int = int(float(seg)) + 1
            mins, secs = divmod(seg_int, 60)
            return (
                "TEMPORAL",
                f"Cuenta bloqueada temporalmente. Intente de nuevo en {mins}m {secs:02d}s.",
            )
        return "OK", ""

    def registrar_fallo_acceso(id_usuario, nombre_usuario):
        res = ejecutar_consulta(
            """
            UPDATE public.usuarios_sistema
            SET intentos_fallidos = intentos_fallidos + 1
            WHERE id_usuario = %s
            RETURNING intentos_fallidos;
            """,
            (id_usuario,),
            retorno=True,
        )
        intentos = int(res[0]["intentos_fallidos"]) if res else 1
        if intentos == 3:
            ejecutar_consulta(
                """
                UPDATE public.usuarios_sistema
                SET bloqueado_hasta = CURRENT_TIMESTAMP + INTERVAL '5 minutes'
                WHERE id_usuario = %s;
                """,
                (id_usuario,),
            )
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (
                    f"Bloqueo temporal (5 min): El usuario {nombre_usuario} alcanzó sus 3 primeros intentos fallidos de acceso.",
                ),
            )
            return (
                "TEMPORAL",
                "Has fallado 3 veces seguidas. Tu usuario queda bloqueado durante 5 minutos.",
            )
        elif intentos >= 6:
            ejecutar_consulta(
                """
                UPDATE public.usuarios_sistema
                SET bloqueo_permanente = TRUE,
                    bloqueado_hasta = NULL
                WHERE id_usuario = %s;
                """,
                (id_usuario,),
            )
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (
                    f"Bloqueo de seguridad: El usuario {nombre_usuario} bloqueó su cuenta por intentos fallidos y requiere PIN de administrador.",
                ),
            )
            return (
                "PERMANENTE",
                "Has fallado 3 veces más. Tu cuenta quedó bloqueada hasta que un administrador ingrese su PIN de seguridad.",
            )
        restantes = 3 - (intentos % 3)
        return (
            "FALLO",
            f"Credencial incorrecta. Intentos restantes antes del bloqueo: {restantes}.",
        )

    def reiniciar_intentos_acceso(id_usuario):
        ejecutar_consulta(
            """
            UPDATE public.usuarios_sistema
            SET intentos_fallidos = 0,
                bloqueado_hasta = NULL,
                bloqueo_permanente = FALSE,
                ultimo_acceso = CURRENT_TIMESTAMP
            WHERE id_usuario = %s;
            """,
            (id_usuario,),
        )

    def abrir_dialogo_desbloqueo_admin(id_usuario_bloqueado, callback_desbloqueado):
        tf_pin_admin_unlock = ft.TextField(
            label="PIN de Seguridad de Administrador",
            password=True,
            can_reveal_password=True,
            width=320,
            autofocus=True,
            prefix_icon=ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED,
        )
        txt_err_unlock = ft.Text("", color=ft.Colors.RED_700, size=12)

        def validar_desbloqueo(_):
            pin_ingresado = (tf_pin_admin_unlock.value or "").strip()
            if not pin_ingresado:
                txt_err_unlock.value = "Ingresa el PIN de seguridad de un administrador."
                page.update()
                return

            admins = ejecutar_consulta(
                """
                SELECT id_usuario, nombre_completo, pin_admin_hash
                FROM public.usuarios_sistema
                WHERE UPPER(rol) = 'ADMINISTRADOR'
                    AND activo = TRUE
                    AND pin_admin_hash IS NOT NULL;
                """,
                retorno=True,
            )
            admin_autorizador = next(
                (
                    a
                    for a in (admins or [])
                    if verificar_hash_credencial(a["pin_admin_hash"], pin_ingresado)
                ),
                None,
            )
            if not admin_autorizador:
                txt_err_unlock.value = "PIN de seguridad de administrador incorrecto."
                tf_pin_admin_unlock.value = ""
                page.update()
                return

            res_desbloq = ejecutar_consulta(
                "SELECT nombre_completo FROM public.usuarios_sistema WHERE id_usuario = %s;",
                (id_usuario_bloqueado,),
                retorno=True,
            )
            nombre_desbloqueado = (
                res_desbloq[0]["nombre_completo"]
                if res_desbloq
                else f"ID {id_usuario_bloqueado}"
            )

            reiniciar_intentos_acceso(id_usuario_bloqueado)
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (
                    f"Cuenta desbloqueada: Un administrador desbloqueó al usuario {nombre_desbloqueado}.",
                ),
            )

            dlg_unlock.open = False
            page.update()
            callback_desbloqueado()

        dlg_unlock = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Desbloquear Cuenta de Usuario",
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.GREEN_900,
            ),
            content=ft.Container(
                width=340,
                height=140,
                content=ft.Column(
                    [
                        ft.Text(
                            "Ingrese el PIN de autorización de un administrador:",
                            size=13,
                        ),
                        tf_pin_admin_unlock,
                        txt_err_unlock,
                    ],
                    spacing=10,
                ),
            ),
            actions=[
                ft.FilledButton(
                    "Desbloquear",
                    bgcolor=ft.Colors.GREEN_700,
                    on_click=validar_desbloqueo,
                ),
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda _: setattr(dlg_unlock, "open", False)
                    or page.update(),
                ),
            ],
        )
        page.show_dialog(dlg_unlock)

    def pantalla_bienvenida():
        page.controls.clear()
        page.bgcolor = ft.Colors.BLACK
        contenedor_escalado.bgcolor = ft.Colors.BLACK

        page.add(
            ft.Column(
                controls=[
                    ft.Text(
                        "INVENTARIO CELDAS",
                        size=100,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                        font_family="fuente_logo",
                    ),
                    ft.Container(height=20),
                    ft.Image(src="Tronix_2.png", height=260),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            )
        )
        page.update()

        async def pasar_a_identificacion():
            await asyncio.sleep(0.5)
            page.bgcolor = ft.Colors.WHITE
            contenedor_escalado.bgcolor = ft.Colors.WHITE
            pantalla_identificacion()

        page.run_task(pasar_a_identificacion)


    def pantalla_identificacion(e=None):
        nonlocal usuario_tarjeta_cache
        usuario_tarjeta_cache = None
        sesion.cerrar_sesion()

        usuario_tarjeta_cache = None
        page.controls.clear()
        
        tarjeta_input = ft.TextField(
            label="Código de Tarjeta de Identificación",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            width=320,
            autofocus=True,
            prefix_icon=ft.Icons.CREDIT_CARD,
            text_align=ft.TextAlign.CENTER,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=1.5)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=2.0)
                ),
            },
        )


        
        error_txt = ft.Text("", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.W_500)

        def verificar_codigo_rfid(evt):
            nonlocal usuario_tarjeta_cache
            codigo_leido = tarjeta_input.value.strip()
            if not codigo_leido: 
                return
            
            query = """
                SELECT
                    id_usuario,
                    username,
                    nombre_completo,
                    area,
                    rol,
                    password_tarjeta_hash
                FROM public.usuarios_sistema
                WHERE codigo_tarjeta = %s
                AND activo = TRUE;
            """
            res = ejecutar_consulta(query, (codigo_leido,), retorno=True)

            if res and len(res) > 0:
                usuario_tarjeta_cache = res[0]
                error_txt.value = ""
                pantalla_verificar_pin(None)
            else:
                error_txt.value = "Identificación no registrada o cuenta suspendida."
                tarjeta_input.value = ""
                page.update()
                page.run_task(tarjeta_input.focus)

        tarjeta_input.on_submit = verificar_codigo_rfid

        page.add(
            ft.Container(content=ft.Image(src="Tronix_1.png", height=150), margin=ft.Padding.only(bottom=10)),
            ft.Text("Favor de colocar su identificación en el escáner", size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
            ft.Container(height=10),
            tarjeta_input,
            error_txt,
            ft.Container(height=10),
            ft.Button("Entrar sin identificación", on_click=pantalla_login_manual, 
                      bgcolor=ft.Colors.GREEN_50, color=ft.Colors.GREEN_900, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)))
        )
        page.update()

    def pantalla_verificar_pin(e=None):
        page.controls.clear()
        
        if not usuario_tarjeta_cache:
            pantalla_identificacion()
            return

        pass_input = ft.TextField(
            label="PIN de Tarjeta",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            password=True, 
            can_reveal_password=True,
            width=280,
            autofocus=True,
            prefix_icon=ft.Icons.LOCK_ROUNDED,
            text_align=ft.TextAlign.CENTER,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=1.5)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=2.0)
                ),
            },
        )
        
        saludo_txt = ft.Text(
            f"Usuario: {usuario_tarjeta_cache['nombre_completo']}\nÁrea: {usuario_tarjeta_cache['area']}", 
            size=16, 
            text_align=ft.TextAlign.CENTER,
            weight=ft.FontWeight.W_500
        )
        
        error_txt = ft.Text("", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.W_500)

        btn_desbloquear_pin = ft.OutlinedButton(
            "Desbloquear cuenta (Admin)",
            icon=ft.Icons.LOCK_OPEN_ROUNDED,
            visible=False,
            on_click=lambda _: abrir_dialogo_desbloqueo_admin(
                usuario_tarjeta_cache["id_usuario"],
                lambda: (
                    setattr(error_txt, "value", "Cuenta desbloqueada. Ingresa tu PIN."),
                    setattr(error_txt, "color", ft.Colors.GREEN_700),
                    setattr(btn_desbloquear_pin, "visible", False),
                    page.update()
                )
            )
        )


        def validar_pin_hash(evt):
            nonlocal usuario_tarjeta_cache

            pin_ingresado = pass_input.value.strip()
            if not pin_ingresado:
                return

            estado_bloq, msg_bloq = evaluar_estado_bloqueo_usuario(usuario_tarjeta_cache["id_usuario"])
            if estado_bloq != "OK":
                error_txt.color = ft.Colors.RED_700
                error_txt.value = msg_bloq
                btn_desbloquear_pin.visible = (estado_bloq == "PERMANENTE")
                pass_input.value = ""
                page.update()
                return


            if verificar_hash_credencial(
                usuario_tarjeta_cache["password_tarjeta_hash"],
                pin_ingresado
            ):
                datos_usuario = dict(usuario_tarjeta_cache)

                datos_usuario.pop("password_tarjeta_hash", None)

                reiniciar_intentos_acceso(datos_usuario["id_usuario"])


                sesion.abrir_sesion(datos_usuario)
                pass_input.value = ""

                usuario_tarjeta_cache = None

                error_txt.value = ""
                pantalla_menu()
            else:
                estado_f, msg_f = registrar_fallo_acceso(
                    usuario_tarjeta_cache["id_usuario"],
                    usuario_tarjeta_cache["nombre_completo"]
                )
                error_txt.color = ft.Colors.RED_700
                error_txt.value = msg_f
                btn_desbloquear_pin.visible = (estado_f == "PERMANENTE")
                pass_input.value = ""
                page.update()
                page.run_task(pass_input.focus)

        pass_input.on_submit = validar_pin_hash

        page.add(
            ft.Container(content=ft.Image(src="Tronix_1.png", height=120)),
            saludo_txt,
            pass_input,
            error_txt,
            btn_desbloquear_pin,
            ft.Container(height=10),
            ft.Row(
                controls=[
                    ft.TextButton(
                        "Volver al Escáner", on_click=pantalla_identificacion,
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.GREEN_50, 
                            color=ft.Colors.GREEN_900, 
                            shape=ft.RoundedRectangleBorder(radius=12)
                        )
                    ),
                    ft.FilledButton(
                        "Ingresar", on_click=validar_pin_hash,
                        bgcolor=ft.Colors.GREEN_900, 
                        color=ft.Colors.WHITE
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER, spacing=20
            )
        )
        page.update()


    def pantalla_login_manual(e=None):
        page.controls.clear()


        user_input = ft.TextField(
            label="Nombre de Usuario",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            width=280,
            prefix_icon=ft.Icons.PERSON_ROUNDED,
            text_align=ft.TextAlign.CENTER,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=1.5)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=2.0)
                ),
            },
        )
    

        pass_input = ft.TextField(
            label="Contraseña",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            password=True, can_reveal_password=True,
            width=280,
            prefix_icon=ft.Icons.PASSWORD_ROUNDED,
            text_align=ft.TextAlign.CENTER,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=1.5)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=2.0)
                ),
            },
        )

        error_txt = ft.Text("", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.W_500)

        usuario_bloqueado_id = {"id": None}
        btn_desbloquear_manual = ft.OutlinedButton(
            "Desbloquear cuenta (Admin)",
            icon=ft.Icons.LOCK_OPEN_ROUNDED,
            visible=False,
            on_click=lambda _: abrir_dialogo_desbloqueo_admin(
                usuario_bloqueado_id["id"],
                lambda: (
                    setattr(error_txt, "value", "Cuenta desbloqueada. Ya puedes ingresar."),
                    setattr(error_txt, "color", ft.Colors.GREEN_700),
                    setattr(btn_desbloquear_manual, "visible", False),
                    page.update()
                )
            )
        )


        def validar_credenciales_web(evt):
            usuario = user_input.value.strip()
            password = pass_input.value.strip()

            if not usuario or not password:
                error_txt.value = "Favor de completar todos los campos."
                page.update()
                return

            query = """
                SELECT
                    id_usuario,
                    username,
                    nombre_completo,
                    area,
                    rol,
                    password_web_hash
                FROM public.usuarios_sistema
                WHERE username = %s
                AND activo = TRUE;
            """

            res = ejecutar_consulta(query, (usuario,), retorno=True)

            if res and len(res) > 0:
                user_row = res[0]
                estado_bloq, msg_bloq = evaluar_estado_bloqueo_usuario(user_row["id_usuario"])
                if estado_bloq != "OK":
                    usuario_bloqueado_id["id"] = user_row["id_usuario"]
                    error_txt.color = ft.Colors.RED_700
                    error_txt.value = msg_bloq
                    btn_desbloquear_manual.visible = (estado_bloq == "PERMANENTE")
                    pass_input.value = ""
                    page.update()
                    return

                if verificar_hash_credencial(user_row["password_web_hash"], password):
                    reiniciar_intentos_acceso(user_row["id_usuario"])
                    datos_usuario = dict(user_row)
                    datos_usuario.pop("password_web_hash", None)
                    sesion.abrir_sesion(datos_usuario)
                    pass_input.value = ""
                    error_txt.value = ""
                    pantalla_menu()
                else:
                    estado_f, msg_f = registrar_fallo_acceso(
                        user_row["id_usuario"],
                        user_row["nombre_completo"]
                    )
                    usuario_bloqueado_id["id"] = user_row["id_usuario"]
                    error_txt.color = ft.Colors.RED_700
                    error_txt.value = msg_f
                    btn_desbloquear_manual.visible = (estado_f == "PERMANENTE")
                    pass_input.value = ""
                    page.update()
                    page.run_task(pass_input.focus)
            else:
                error_txt.color = ft.Colors.RED_700
                error_txt.value = "Credenciales incorrectas o cuenta inactiva."
                btn_desbloquear_manual.visible = False
                pass_input.value = ""
                page.update()
                page.run_task(pass_input.focus)


        user_input.on_submit = lambda e: page.run_task(pass_input.focus)
        pass_input.on_submit = validar_credenciales_web


        page.add(
            ft.Container(content=ft.Image(src="Tronix_1.png", height=120)),
            ft.Text("Control de Acceso Manual", size=18, weight=ft.FontWeight.BOLD),
            user_input,
            pass_input,
            error_txt,
            btn_desbloquear_manual,
            ft.Container(height=10),
            ft.Row(
                controls=[
                    ft.TextButton(
                        "Volver al Escáner", 
                        on_click=pantalla_identificacion,
                        style=ft.ButtonStyle(
                            bgcolor=ft.Colors.GREEN_50, 
                            color=ft.Colors.GREEN_900, 
                            shape=ft.RoundedRectangleBorder(radius=12)
                        )
                    ),
                    ft.FilledButton(
                        "Ingresar", 
                        on_click=validar_credenciales_web,
                        bgcolor=ft.Colors.GREEN_900, 
                        color=ft.Colors.WHITE
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER, spacing=20
            )
        )
        page.update()


    def pantalla_menu(e=None):
        page.controls.clear()

        page.add(
            ft.AppBar(
                leading=ft.TextButton(
                    content=ft.Text("Salir", color=ft.Colors.BLACK, size=16),
                    on_click=pantalla_identificacion,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Row(
                        controls=[
                            ft.Image(src="Tronix_1.png", height=50),
                            ft.Container(width=10),
                        ],
                        spacing=15,
                    )
                ],
            ),
            ft.Container(
                content=ft.Text(
                    "INVENTARIO CELDAS",
                    size=60,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                ),
                padding=ft.Padding.only(top=10),
                alignment=ft.Alignment(0, 0),
            ),
            ft.Column(
                controls=[
                    ft.Text(
                        f"¡Bienvenido, {sesion.nombre_completo}!",
                        size=46,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        f"Rol: {sesion.rol}  |  Área: {sesion.area}",
                        size=16,
                        color=ft.Colors.GREY_700,
                        font_family="Helvetica",
                    ),
                    ft.Container(height=40),
                    ft.Text(
                        "¿Qué acción desea realizar el día de hoy?",
                        size=22,
                        weight=ft.FontWeight.W_400,
                    ),
                    ft.Container(height=25),
                    ft.Row(
                        controls=[
                            ft.FilledButton(
                                "Revisar Inventario",
                                on_click=pantalla_inventario_celdas,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.GREEN_900,
                                    color=ft.Colors.WHITE,
                                    shape=ft.RoundedRectangleBorder(radius=8),
                                ),
                            ),
                            ft.FilledButton(
                                "Registrar Celdas",
                                on_click=pantalla_registrar_celdas,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.GREEN_900,
                                    color=ft.Colors.WHITE,
                                    shape=ft.RoundedRectangleBorder(radius=8),
                                ),
                            ),
                            ft.FilledButton(
                                "Ver Esquemas",
                                on_click=pantalla_ver_esquemas,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.GREEN_900,
                                    color=ft.Colors.WHITE,
                                    shape=ft.RoundedRectangleBorder(radius=8),
                                ),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=30,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
        )
        page.update()



    def pantalla_inventario_celdas(e=None):
        page.controls.clear()
        contenedor_tabla = ft.Column(expand=True)

        res_quim_tam = ejecutar_consulta(
            """
            SELECT cq.nombre_quimica, ct.codigo_tamano
            FROM celdas.catalogo_tam ct
            JOIN celdas.catalogo_quimicas cq ON cq.id_quimica = ct.id_quimica
            WHERE ct.activo = TRUE AND cq.activo = TRUE
            ORDER BY cq.nombre_quimica ASC, ct.codigo_tamano ASC;
            """,
            retorno=True,
        )

        opciones_quim_tam = [ft.dropdown.Option("TODOS")]
        if res_quim_tam:
            for qt in res_quim_tam:
                etiqueta = f"{qt['nombre_quimica']} - {qt['codigo_tamano']}"
                opciones_quim_tam.append(ft.dropdown.Option(etiqueta))

        def al_cambiar_filtros(evt):
            actualizar_tabla_inventario()

        dropdown_quim_tam = ft.Dropdown(
            value="TODOS",
            label="Química + Tamaño",
            width=240,
            options=opciones_quim_tam,
            on_select=al_cambiar_filtros,
        )

        dropdown_performance = ft.Dropdown(
            value="TODOS",
            label="Performance",
            width=180,
            options=[
                ft.dropdown.Option("TODOS"),
                ft.dropdown.Option("ALTO"),
                ft.dropdown.Option("MEDIO"),
                ft.dropdown.Option("BAJO"),
            ],
            on_select=al_cambiar_filtros,
        )

        def abrir_dialogo_rechazar_celda(id_celda_pk, codigo_celda):
            tf_motivo = ft.TextField(
                label="Motivo del rechazo (obligatorio)",
                width=360,
                multiline=True,
                min_lines=2,
                max_lines=3,
                autofocus=True,
                hint_text="Ej. Daño físico en cubierta o fuga de electrolito",
                hint_style=ft.TextStyle(color=ft.Colors.GREY_400),
            )
            txt_error_rechazo = ft.Text(
                "", color=ft.Colors.RED_700, size=12, weight=ft.FontWeight.W_500
            )

            def confirmar_rechazo(_):
                motivo_limpio = (tf_motivo.value or "").strip()
                if not motivo_limpio:
                    txt_error_rechazo.value = "Debes escribir el motivo del rechazo."
                    page.update()
                    return

                try:
                    def ejecutar_rechazo(cur):
                        cur.execute(
                            "SELECT celdas.rechazar_celda(%s, %s, %s);",
                            (id_celda_pk, sesion.id_usuario, motivo_limpio),
                        )

                    ejecutar_transaccion(ejecutar_rechazo)
                    dlg_rechazo.open = False
                    page.update()
                    actualizar_tabla_inventario()
                except Exception as ex:
                    txt_error_rechazo.value = str(ex).split("\n")[0]
                    page.update()

            dlg_rechazo = ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    f"Rechazar Celda {codigo_celda}",
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.RED_800,
                ),
                content=ft.Container(
                    width=380,
                    height=185,
                    content=ft.Column(
                        [
                            ft.Text(
                                "Esta celda quedará marcada como RECHAZADA y no podrá asignarse ni modificarse.",
                                size=13,
                                color=ft.Colors.GREY_700,
                            ),
                            tf_motivo,
                            txt_error_rechazo,
                        ],
                        spacing=10,
                    ),
                ),
                actions=[
                    ft.FilledButton(
                        "Confirmar Rechazo",
                        bgcolor=ft.Colors.RED_700,
                        color=ft.Colors.WHITE,
                        on_click=confirmar_rechazo,
                    ),
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda _: setattr(dlg_rechazo, "open", False)
                        or page.update(),
                    ),
                ],
            )
            page.show_dialog(dlg_rechazo)

        def actualizar_tabla_inventario():
            filtro_qt = dropdown_quim_tam.value
            filtro_perf = dropdown_performance.value

            query = """
                SELECT *
                FROM celdas.vista_celdas_inventario
                WHERE UPPER(estado) <> 'RETIRADA'
            """
            params = []

            if filtro_qt and filtro_qt != "TODOS":
                partes_qt = filtro_qt.split(" - ", 1)
                if len(partes_qt) == 2:
                    query += " AND UPPER(quimica) = %s AND UPPER(tamano) = %s"
                    params.extend([partes_qt[0].upper(), partes_qt[1].upper()])

            if filtro_perf and filtro_perf != "TODOS":
                query += " AND UPPER(performance) = %s"
                params.append(filtro_perf.upper())

            query += " ORDER BY quimica ASC, tamano ASC, numero_celda ASC;"
            celdas_lista = ejecutar_consulta(
                query, tuple(params) if params else None, retorno=True
            )

            (
                w_id,
                w_num,
                w_quim,
                w_tam,
                w_res,
                w_cnom,
                w_caps,
                w_perf,
                w_ctot,
                w_est,
                w_acc,
            ) = (120, 75, 100, 90, 105, 115, 190, 115, 115, 115, 70)

            cabecera_fija = ft.Container(
                bgcolor=ft.Colors.GREEN_50,
                padding=ft.Padding(left=12, right=12, top=12, bottom=12),
                border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("ID", width=w_id, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Número", width=w_num, weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                        ft.Text("Química", width=w_quim, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Tamaño", width=w_tam, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Resistencia", width=w_res, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Cap. Nominal", width=w_cnom, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Capacidades", width=w_caps, weight=ft.FontWeight.BOLD, size=13, expand=True),
                        ft.Text("Performance", width=w_perf, weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                        ft.Text("Cap. Total", width=w_ctot, weight=ft.FontWeight.BOLD, size=13),
                        ft.Text("Estado", width=w_est, weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                        ft.Text("Acción", width=w_acc, weight=ft.FontWeight.BOLD, size=13, text_align=ft.TextAlign.CENTER),
                    ]
                ),
            )

            controles_renglones = []

            if celdas_lista and len(celdas_lista) > 0:
                for cel in celdas_lista:
                    id_pk = cel.get("id_celda")
                    v_id = str(cel.get("id", ""))
                    v_num = str(cel.get("numero_celda", ""))
                    v_quim = str(cel.get("quimica", ""))
                    v_tam = str(cel.get("tamano", ""))

                    v_res = f"{float(cel.get('resistencia_interna', 0)):g} Ω"
                    v_cnom = f"{float(cel.get('capacidad_nominal', 0)):g} mAh"
                    v_ctot = f"{float(cel.get('capacidad_total', 0)):g} mAh"

                    lineas_caps = [f"C1: {float(cel.get('capacidad_1', 0)):g} mAh"]
                    if cel.get("capacidad_2") is not None:
                        lineas_caps.append(f"C2: {float(cel.get('capacidad_2')):g} mAh")
                    if cel.get("capacidad_3") is not None:
                        lineas_caps.append(f"C3: {float(cel.get('capacidad_3')):g} mAh")
                    texto_capacidades = "\n".join(lineas_caps)

                    v_perf = str(cel.get("performance", "PENDIENTE")).upper()
                    color_perf = ft.Colors.GREY_700
                    if v_perf == "ALTO":
                        color_perf = ft.Colors.GREEN_800
                    elif v_perf == "MEDIO":
                        color_perf = ft.Colors.AMBER_900
                    elif v_perf == "BAJO":
                        color_perf = ft.Colors.RED_700

                    v_estado = str(cel.get("estado", "DISPONIBLE")).upper()
                    color_tag = ft.Colors.GREEN_700
                    if v_estado == "RESERVADA":
                        color_tag = ft.Colors.AMBER_800
                    elif v_estado == "RECHAZADA":
                        color_tag = ft.Colors.RED_700

                    boton_accion = (
                        ft.Container(
                            width=w_acc,
                            alignment=ft.Alignment(0, 0),
                            content=ft.IconButton(
                                icon=ft.Icons.BLOCK_ROUNDED,
                                icon_color=ft.Colors.RED_700,
                                icon_size=20,
                                tooltip="Marcar celda como defectuosa / rechazada",
                                on_click=lambda e, pk=id_pk, cod=v_id: abrir_dialogo_rechazar_celda(
                                    pk, cod
                                ),
                            ),
                        )
                        if v_estado == "DISPONIBLE"
                        else ft.Container(width=w_acc)
                    )

                    fila_datos = ft.Container(
                        padding=ft.Padding(left=12, right=12, top=10, bottom=10),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(v_id, width=w_id, weight=ft.FontWeight.W_500, size=13),
                                ft.Text(v_num, width=w_num, text_align=ft.TextAlign.CENTER, size=13),
                                ft.Text(v_quim, width=w_quim, size=13),
                                ft.Text(v_tam, width=w_tam, size=13),
                                ft.Text(v_res, width=w_res, size=13),
                                ft.Text(v_cnom, width=w_cnom, size=13),
                                ft.Text(texto_capacidades, width=w_caps, max_lines=None, expand=True, size=12),
                                ft.Text(
                                    v_perf,
                                    width=w_perf,
                                    weight=ft.FontWeight.BOLD,
                                    color=color_perf,
                                    text_align=ft.TextAlign.CENTER,
                                    size=12,
                                ),
                                ft.Text(
                                    v_ctot,
                                    width=w_ctot,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.GREEN_900,
                                    size=13,
                                ),
                                ft.Container(
                                    content=ft.Text(
                                        v_estado,
                                        size=11,
                                        color=ft.Colors.WHITE,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    bgcolor=color_tag,
                                    padding=ft.Padding.only(left=8, right=8, top=4, bottom=4),
                                    border_radius=4,
                                    width=w_est,
                                    alignment=ft.Alignment(0, 0),
                                ),
                                boton_accion,
                            ],
                        ),
                    )
                    controles_renglones.append(fila_datos)
                    controles_renglones.append(
                        ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_300)
                    )
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text(
                            "No se encontraron celdas registradas con estos filtros.",
                            size=15,
                            color=ft.Colors.GREY_600,
                        ),
                        padding=30,
                        alignment=ft.Alignment(0, 0),
                    )
                )

            contenedor_tabla.controls.clear()
            contenedor_tabla.controls.extend(
                [
                    cabecera_fija,
                    ft.Container(height=5),
                    ft.ListView(controls=controles_renglones, expand=True, spacing=5),
                ]
            )
            page.update()


        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_menu,
                ),
                title=ft.Text(
                    "REVISAR INVENTARIO DE CELDAS",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Row(
                        [
                            ft.Image(src="Tronix_1.png", height=50),
                            ft.Container(width=15),
                        ]
                    )
                ],
            ),
            ft.Row(
                controls=[
                    dropdown_quim_tam,
                    dropdown_performance,
                    ft.Button(
                        "Ver Historial",
                        icon=ft.Icons.HISTORY_ROUNDED,
                        on_click=lambda _: pantalla_historial_celdas(),
                        bgcolor=ft.Colors.GREEN_50,
                        color=ft.Colors.GREEN_900,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=12)
                        ),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=20,
            ),
            ft.Divider(),
            contenedor_tabla,
        )
        actualizar_tabla_inventario()
        page.update()


    def pantalla_historial_celdas(e=None):
        page.controls.clear()
        contenedor_tabla_historial = ft.Column(expand=True)
        solo_baterias = {"activo": False}

        buscador_historial = ft.TextField(
            label="Buscar por ID de celda, Usuario o Fecha (AAAA-MM-DD)",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            width=360,
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            hint_text="Ej. 26650-2 o 2026-12-09",
            hint_style=ft.TextStyle(color=ft.Colors.GREY_400),
            on_submit=lambda _: actualizar_tabla_historial(),
        )

        def alternar_filtro_baterias(evt):
            solo_baterias["activo"] = not solo_baterias["activo"]
            if solo_baterias["activo"]:
                btn_solo_baterias.text = "Mostrar Todo el Historial"
                btn_solo_baterias.icon = ft.Icons.LIST_ALT_ROUNDED
                btn_solo_baterias.bgcolor = ft.Colors.GREEN_900
                btn_solo_baterias.color = ft.Colors.WHITE
            else:
                btn_solo_baterias.text = "Referencias de Baterías Fabricadas"
                btn_solo_baterias.icon = ft.Icons.BATTERY_CHARGING_FULL_ROUNDED
                btn_solo_baterias.bgcolor = ft.Colors.GREEN_50
                btn_solo_baterias.color = ft.Colors.GREEN_900
            actualizar_tabla_historial()

        btn_solo_baterias = ft.Button(
            "Referencias de Baterías Fabricadas",
            icon=ft.Icons.BATTERY_CHARGING_FULL_ROUNDED,
            on_click=alternar_filtro_baterias,
            bgcolor=ft.Colors.GREEN_50,
            color=ft.Colors.GREEN_900,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
        )

        def abrir_pdf_evento(evt, mov):
            evento = str(mov.get("evento", "")).upper()
            folio_num = int(mov.get("folio_movimiento") or 1)
            folio_5 = f"{folio_num:05d}"
            folio_8 = str(mov.get("folio", f"{folio_num:08d}"))
            id_esquema = mov.get("id_esquema")

            carpeta_celdas = os.path.join(BASE_DIR, "Solicitudes_Celdas")
            ruta_pdf = None

            if evento == "REGISTRO":
                ruta_5 = os.path.join(carpeta_celdas, f"Solicitud_{folio_5}.pdf")
                ruta_8 = os.path.join(carpeta_celdas, f"Solicitud_{folio_8}.pdf")
                ruta_pdf = ruta_5 if os.path.exists(ruta_5) else ruta_8
            elif evento in ("ASIGNACIÓN", "DEVOLUCIÓN"):
                ref_esq = f"{int(id_esquema):05d}" if id_esquema else folio_5
                ruta_pdf = os.path.join(carpeta_celdas, f"Esquema_{ref_esq}.pdf")
            elif evento == "RETIRO":
                ref_bat = f"{int(id_esquema):05d}" if id_esquema else folio_5
                ruta_pdf = os.path.join(carpeta_celdas, f"Bateria_{ref_bat}.pdf")

            if ruta_pdf and os.path.exists(ruta_pdf):
                if hasattr(os, "startfile"):
                    os.startfile(ruta_pdf)
                else:
                    subprocess.run(["xdg-open", ruta_pdf], check=True)
            else:
                if evento == "REGISTRO":
                    detalle_msg = f"El archivo físico no se encuentra en la ruta: {ruta_pdf}"
                else:
                    detalle_msg = (
                        f"El documento de {evento.lower()} (Folio #{folio_8}) estará disponible "
                        "en cuanto se configure el módulo de esquemas y fabricación de baterías."
                    )
                dialogo_error_pdf = ft.AlertDialog(
                    title=ft.Text(
                        "Documento no disponible",
                        color=ft.Colors.RED_700,
                        weight=ft.FontWeight.BOLD,
                    ),
                    content=ft.Text(detalle_msg),
                    actions=[
                        ft.TextButton(
                            "Entendido",
                            on_click=lambda _: setattr(dialogo_error_pdf, "open", False)
                            or page.update(),
                        )
                    ],
                )
                page.show_dialog(dialogo_error_pdf)

        def actualizar_tabla_historial():
            evento_sel = dropdown_filtro_evento.value
            texto_busqueda = buscador_historial.value.strip().upper()

            query = "SELECT * FROM celdas.vista_historial_celdas WHERE 1=1"
            params = []

            if solo_baterias["activo"]:
                query += " AND UPPER(evento) = 'RETIRO'"
            elif evento_sel and evento_sel != "TODOS":
                query += " AND UPPER(evento) = %s"
                params.append(evento_sel.upper())

            if texto_busqueda:
                query += """
                    AND (
                        UPPER(ids_detalle) LIKE %s)
                        OR UPPER(usuario) LIKE %s
                        OR CAST(fecha AS TEXT) LIKE %s
                    )
                """
                params.extend(
                    [f"%{texto_busqueda}%", f"%{texto_busqueda}%", f"%{texto_busqueda}%"]
                )

            query += " ORDER BY fecha DESC, hora DESC, id_historial DESC;"
            movimientos = ejecutar_consulta(
                query, tuple(params) if params else None, retorno=True
            )

            w_id, w_usr, w_evt, w_fec, w_hr, w_pdf = 150, 220, 150, 130, 100, 320

            cabecera_fija_hist = ft.Container(
                bgcolor=ft.Colors.GREEN_50,
                padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("ID", width=w_id, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Usuario", width=w_usr, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Evento", width=w_evt, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Fecha", width=w_fec, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Hora", width=w_hr, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text(
                            "PDF",
                            width=w_pdf,
                            weight=ft.FontWeight.BOLD,
                            size=14,
                            expand=True,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ]
                ),
            )

            controles_renglones = []

            if movimientos and len(movimientos) > 0:
                for mov in movimientos:
                    v_id = str(mov.get("id", ""))
                    v_usr = str(mov.get("usuario", ""))
                    v_evt = str(mov.get("evento", "")).upper()
                    v_folio = str(mov.get("folio", "00000000"))
                    v_obs = str(mov.get("observaciones") or "").strip()

                    f_obj = mov.get("fecha")
                    h_obj = mov.get("hora")
                    f_str = (
                        f_obj.strftime("%Y-%m-%d")
                        if hasattr(f_obj, "strftime")
                        else str(f_obj)
                    )
                    h_str = (
                        h_obj.strftime("%H:%M:%S")
                        if hasattr(h_obj, "strftime")
                        else str(h_obj)
                    )

                    color_evt = ft.Colors.GREEN_800
                    if v_evt == "ASIGNACIÓN":
                        color_evt = ft.Colors.AMBER_900
                    elif v_evt == "RETIRO":
                        color_evt = ft.Colors.BLUE_800
                    elif v_evt == "DEVOLUCIÓN":
                        color_evt = ft.Colors.TEAL_800
                    elif v_evt == "RECHAZO":
                        color_evt = ft.Colors.RED_700

                    if v_evt == "RECHAZO":
                        texto_motivo = (
                            v_obs
                            if v_obs.startswith("Motivo:")
                            else f"Motivo: {v_obs or 'Sin especificar'}"
                        )
                        celda_pdf = ft.Container(
                            width=w_pdf,
                            expand=True,
                            alignment=ft.Alignment(0, 0),
                            content=ft.Text(
                                texto_motivo,
                                color=ft.Colors.RED_800,
                                size=13,
                                weight=ft.FontWeight.W_500,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        )
                    else:
                        celda_pdf = ft.Container(
                            width=w_pdf,
                            expand=True,
                            alignment=ft.Alignment(0, 0),
                            content=ft.IconButton(
                                icon=ft.Icons.PICTURE_AS_PDF_ROUNDED,
                                icon_color=ft.Colors.RED_700,
                                tooltip=f"Ver documento ({v_evt} · Folio #{v_folio})",
                                on_click=lambda e, m=dict(mov): abrir_pdf_evento(e, m),
                            ),
                        )

                    fila_historial = ft.Container(
                        bgcolor=ft.Colors.RED_50 if v_evt == "RECHAZO" else None,
                        padding=ft.Padding(left=15, right=15, top=8, bottom=8),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(v_id, width=w_id, weight=ft.FontWeight.W_500, size=13),
                                ft.Text(v_usr, width=w_usr, size=13),
                                ft.Text(
                                    v_evt,
                                    width=w_evt,
                                    weight=ft.FontWeight.BOLD,
                                    color=color_evt,
                                    size=13,
                                ),
                                ft.Text(f_str, width=w_fec, size=13),
                                ft.Text(h_str[:5], width=w_hr, size=13),
                                celda_pdf,
                            ],
                        ),
                    )
                    controles_renglones.append(fila_historial)
                    controles_renglones.append(
                        ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_300)
                    )
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text(
                            "No se registran movimientos bajo este filtro.",
                            size=15,
                            color=ft.Colors.GREY_600,
                        ),
                        padding=30,
                        alignment=ft.Alignment(0, 0),
                    )
                )

            contenedor_tabla_historial.controls.clear()
            contenedor_tabla_historial.controls.extend(
                [
                    cabecera_fija_hist,
                    ft.Container(height=5),
                    ft.ListView(controls=controles_renglones, expand=True, spacing=5),
                ]
            )
            page.update()

        def al_cambiar_evento(evt):
            solo_baterias["activo"] = False
            btn_solo_baterias.text = "Referencias de Baterías Fabricadas"
            btn_solo_baterias.icon = ft.Icons.BATTERY_CHARGING_FULL_ROUNDED
            btn_solo_baterias.bgcolor = ft.Colors.GREEN_50
            btn_solo_baterias.color = ft.Colors.GREEN_900
            buscador_historial.value = ""
            actualizar_tabla_historial()

        dropdown_filtro_evento = ft.Dropdown(
            value="TODOS",
            label="Filtrar por Evento",
            width=210,
            options=[
                ft.dropdown.Option("TODOS"),
                ft.dropdown.Option("REGISTRO"),
                ft.dropdown.Option("ASIGNACIÓN"),
                ft.dropdown.Option("RETIRO"),
                ft.dropdown.Option("DEVOLUCIÓN"),
                ft.dropdown.Option("RECHAZO"),
            ],
            on_select=al_cambiar_evento,
        )

        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_inventario_celdas,
                ),
                title=ft.Text(
                    "HISTORIAL DE MOVIMIENTOS DE CELDAS",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Container(
                        content=ft.Image(src="Tronix_1.png", height=50),
                        padding=ft.Padding.only(right=15),
                    )
                ],
            ),
            ft.Row(
                controls=[
                    dropdown_filtro_evento,
                    buscador_historial,
                    btn_solo_baterias,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=20,
            ),
            ft.Divider(),
            contenedor_tabla_historial,
        )

        actualizar_tabla_historial()
        page.update()


    def pantalla_registrar_celdas(e=None):
        page.controls.clear()
        lote_celdas = {}
        contador_lineas = {"n": 0}

        res_quimicas = ejecutar_consulta(
            """
            SELECT id_quimica, nombre_quimica
            FROM celdas.catalogo_quimicas
            WHERE activo = TRUE
            ORDER BY id_quimica ASC;
            """,
            retorno=True,
        )
        lista_quimicas_activas = [
            str(q["nombre_quimica"]).strip() for q in (res_quimicas or [])
        ]

        res_tamanos = ejecutar_consulta(
            """
            SELECT cq.nombre_quimica, ct.codigo_tamano
            FROM celdas.catalogo_tam ct
            JOIN celdas.catalogo_quimicas cq ON cq.id_quimica = ct.id_quimica
            WHERE ct.activo = TRUE AND cq.activo = TRUE;
            """,
            retorno=True,
        )
        mapa_quimica_tamanos = {}
        tamanos_registrados_global = set()
        for row in res_tamanos or []:
            q_nom = str(row["nombre_quimica"]).strip()
            t_cod = str(row["codigo_tamano"]).strip().upper()
            mapa_quimica_tamanos.setdefault(q_nom, set()).add(t_cod)
            tamanos_registrados_global.add(t_cod)

        quimica_default = (
            lista_quimicas_activas[0] if lista_quimicas_activas else "OTRA"
        )

        dialogo_formulario = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formulario de Registro"),
            content=ft.Text("Cargando..."),
        )
        dialogo_confirmacion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmación"),
            content=ft.Text("Procesando..."),
        )

        def cerrar_dialogo_simple(evt=None):
            dialogo_formulario.open = False
            dialogo_confirmacion.open = False
            page.update()
            page.run_task(input_codigo.focus)

        usuario_txt = ft.Text(
            f"Usuario: {sesion.nombre_completo}",
            size=16,
            weight=ft.FontWeight.W_500,
        )

        input_codigo = ft.TextField(
            label="Escanear o digitar ID de celda (Ej. 26650-2)",
            label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
            color=ft.Colors.GREEN_900,
            cursor_color=ft.Colors.GREEN_900,
            width=420,
            autofocus=True,
            prefix_icon=ft.Icons.BARCODE_READER,
            text_align=ft.TextAlign.LEFT,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=1.5)
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    side=ft.BorderSide(color=ft.Colors.GREEN_900, width=2.0)
                ),
            },
        )

        input_observaciones = ft.TextField(
            label="Observaciones generales:",
            width=340,
            multiline=True,
            min_lines=2,
            max_lines=3,
            prefix_icon=ft.Icons.COMMENT,
            hint_text="De las celdas o del registro",
        )

        alerta_error_reg = ft.Text(
            "", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.BOLD
        )
        panel_tabla_reg = ft.Column(expand=True)
        lista_reg_ref = ft.Ref[ft.ListView]()

        def notificar_anomalia_muro(mensaje_muro):
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                VALUES ('DESCONOCIDO', %s);
                """,
                (mensaje_muro[:250],),
            )

        def validar_item_celda(item, clave_actual):
            """Evalúa si la fila tiene alguna anomalía de formato, catálogo o duplicado."""
            codigo = item["codigo"]
            quimica = item["quimica"]
            tamano = item["tamano"]

            if not item.get("formato_valido", True):
                return (
                    f"El ID '{codigo}' no cumple con el formato TAMAÑO-NÚMERO (ej. 26650-2).",
                    None,
                )

            duplicado_lote = any(
                k != clave_actual and otro["codigo"] == codigo
                for k, otro in lote_celdas.items()
            )
            if duplicado_lote:
                return (
                    f"El ID '{codigo}' ya fue escaneado en esta misma lista.",
                    None,
                )

            res_dup_bd = ejecutar_consulta(
                """
                SELECT 1
                FROM celdas.celdas_inventario
                WHERE UPPER(id_celda_codigo) = %s
                LIMIT 1;
                """,
                (codigo,),
                retorno=True,
            )
            if res_dup_bd:
                return (
                    f"El ID '{codigo}' ya se encuentra registrado en el inventario de celdas.",
                    None,
                )

            if quimica == "OTRA":
                return (
                    f"La celda '{codigo}' debe tener una química válida. "
                    "Alerta enviada al administrador para su registro.",
                    f"Registro de química de celdas pendiente: Debe registrarse antes de dar de alta el ID {codigo}.",
                )

            if tamano not in tamanos_registrados_global:
                return (
                    f"El tamaño '{tamano}' del ID '{codigo}' no está registrado en el catálogo. "
                    "Alerta enviada al administrador.",
                    f"Registro de tamaño de celda pendiente: El tamaño {tamano} (ID {codigo}) no existe en catálogo.",
                )

            tamanos_de_esa_quimica = mapa_quimica_tamanos.get(quimica, set())
            if tamano not in tamanos_de_esa_quimica:
                return (
                    f"Concordancia inválida en '{codigo}': El tamaño '{tamano}' no corresponde a la química '{quimica}'.",
                    f"Concordancia de celda pendiente: Tamaño {tamano} con química {quimica} no configurado (ID {codigo}).",
                )

            return None, None

        def parsear_numero_positivo(texto, permitir_cero=False):
            val_str = (texto or "").strip()
            if not val_str:
                return None
            try:
                num = float(val_str)
                if permitir_cero:
                    return num if num >= 0 else None
                return num if num > 0 else None
            except ValueError:
                return None

        def calcular_total_fila(item):
            c1 = parsear_numero_positivo(item["cap_1_str"], permitir_cero=True) or 0.0
            c2 = (
                parsear_numero_positivo(item["cap_2_str"], permitir_cero=True) or 0.0
                if item["cap_2_habilitada"] == "Sí"
                else 0.0
            )
            c3 = (
                parsear_numero_positivo(item["cap_3_str"], permitir_cero=True) or 0.0
                if item["cap_3_habilitada"] == "Sí"
                else 0.0
            )
            return c1 + c2 + c3

        def registrar_escaneo_celda(evt=None):
            alerta_error_reg.value = ""
            v_codigo = (input_codigo.value or "").strip().upper()
            if not v_codigo:
                return

            match = re.match(r"^([A-Z0-9]+)-([0-9]+)$", v_codigo)
            if match and int(match.group(2)) > 0:
                v_tamano = match.group(1)
                v_numero = str(int(match.group(2)))
                formato_ok = True
            else:
                v_tamano = "INVÁLIDO"
                v_numero = "—"
                formato_ok = False

            quimica_sugerida = quimica_default
            if formato_ok:
                for q_nom, tams in mapa_quimica_tamanos.items():
                    if v_tamano in tams:
                        quimica_sugerida = q_nom
                        break

            contador_lineas["n"] += 1
            clave_nueva = f"celda_{contador_lineas['n']}"

            nuevo_item = {
                "codigo": v_codigo,
                "numero": v_numero,
                "tamano": v_tamano,
                "formato_valido": formato_ok,
                "quimica": quimica_sugerida,
                "resistencia_str": "",
                "cap_nominal_str": "",
                "cap_1_str": "",
                "cap_2_habilitada": "No",
                "cap_2_str": "",
                "cap_3_habilitada": "No",
                "cap_3_str": "",
                "error_msg": None,
            }

            err_ui, err_muro = validar_item_celda(nuevo_item, clave_nueva)
            nuevo_item["error_msg"] = err_ui
            if err_ui:
                alerta_error_reg.value = err_ui
                if err_muro:
                    notificar_anomalia_muro(err_muro)

            lote_celdas[clave_nueva] = nuevo_item
            input_codigo.value = ""
            renderizar_rejilla_celdas(clave_scroll=clave_nueva)
            page.run_task(input_codigo.focus)

        input_codigo.on_submit = registrar_escaneo_celda

        def abrir_dialogo_eliminar(clave_linea):
            item = lote_celdas[clave_linea]

            def confirmar_borrado(_):
                if clave_linea in lote_celdas:
                    del lote_celdas[clave_linea]
                alerta_error_reg.value = ""
                dialogo_confirmacion.open = False
                renderizar_rejilla_celdas()
                page.run_task(input_codigo.focus)

            dialogo_confirmacion.title = ft.Text(
                "¿Seguro que desea eliminar este registro?",
                weight=ft.FontWeight.BOLD,
            )
            dialogo_confirmacion.content = ft.Text(
                f"La celda '{item['codigo']}' se removerá de la lista actual."
            )
            dialogo_confirmacion.actions = [
                ft.TextButton(
                    "Eliminar registro",
                    on_click=confirmar_borrado,
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.RED_100, color=ft.Colors.RED_900
                    ),
                ),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple),
            ]
            page.show_dialog(dialogo_confirmacion)

        def lanzar_alerta_cancelacion():
            dialogo_confirmacion.title = ft.Text(
                "¿Seguro que desea regresar al menú anterior?",
                weight=ft.FontWeight.BOLD,
            )
            dialogo_confirmacion.content = ft.Text(
                "Al volver al menú central se perderán las celdas escaneadas en esta sesión."
            )
            dialogo_confirmacion.actions = [
                ft.TextButton(
                    "Salir al menú",
                    on_click=lambda _: setattr(dialogo_confirmacion, "open", False)
                    or pantalla_menu(),
                ),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple),
            ]
            page.show_dialog(dialogo_confirmacion)

        def renderizar_rejilla_celdas(clave_scroll=None):
            (
                w_id,
                w_num,
                w_quim,
                w_tam,
                w_res,
                w_cnom,
                w_c1,
                w_c2,
                w_c3,
                w_ctot,
                w_acc,
            ) = (115, 65, 130, 80, 100, 110, 100, 165, 165, 110, 65)

            cabecera_rejilla = ft.Container(
                bgcolor=ft.Colors.GREEN_50,
                padding=10,
                border_radius=6,
                content=ft.Row(
                    controls=[
                        ft.Text("ID", width=w_id, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Número", width=w_num, weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER),
                        ft.Text("Química", width=w_quim, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Tamaño", width=w_tam, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Resistencia (Ω)", width=w_res, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Cap. Nominal", width=w_cnom, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Cap. 1 (mAh)", width=w_c1, weight=ft.FontWeight.BOLD, size=12),
                        ft.Text("Cap. 2 (mAh)", width=w_c2, weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER),
                        ft.Text("Cap. 3 (mAh)", width=w_c3, weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER),
                        ft.Text("Cap. Total", width=w_ctot, weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER, color=ft.Colors.GREEN_900),
                        ft.Text("Acción", width=w_acc, weight=ft.FontWeight.BOLD, size=12, text_align=ft.TextAlign.CENTER),
                    ],
                    spacing=8,
                ),
            )

            renglones = []
            fila_scroll_encontrada = False
            opciones_quim_fila = [
                ft.dropdown.Option(q) for q in lista_quimicas_activas
            ] + [ft.dropdown.Option("OTRA")]

            for clave_linea, item in lote_celdas.items():
                err_ui, _ = validar_item_celda(item, clave_linea)
                item["error_msg"] = err_ui
                tiene_error = err_ui is not None

                total_actual = calcular_total_fila(item)
                txt_total_fila = ft.Text(
                    f"{total_actual:g} mAh",
                    width=w_ctot,
                    text_align=ft.TextAlign.CENTER,
                    weight=ft.FontWeight.BOLD,
                    size=13,
                    color=ft.Colors.RED_700 if tiene_error else ft.Colors.GREEN_900,
                )

                def actualizar_total_en_vivo(it=item, lbl=txt_total_fila):
                    tot = calcular_total_fila(it)
                    lbl.value = f"{tot:g} mAh"
                    lbl.update()

                def al_cambiar_quimica(evt, c=clave_linea, it=item):
                    it["quimica"] = evt.control.value
                    e_ui, e_muro = validar_item_celda(it, c)
                    it["error_msg"] = e_ui
                    if e_ui:
                        alerta_error_reg.value = e_ui
                        if e_muro:
                            notificar_anomalia_muro(e_muro)
                    else:
                        alerta_error_reg.value = ""
                    renderizar_rejilla_celdas()

                dd_quimica = ft.Dropdown(
                    value=item["quimica"],
                    width=w_quim,
                    options=opciones_quim_fila,
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                    on_select=al_cambiar_quimica,
                )

                tf_resistencia = ft.TextField(
                    value=item["resistencia_str"],
                    width=w_res,
                    hint_text="0.00",
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    on_change=lambda e, it=item: it.update(
                        {"resistencia_str": e.control.value}
                    ),
                )

                tf_cap_nominal = ft.TextField(
                    value=item["cap_nominal_str"],
                    width=w_cnom,
                    hint_text="mAh",
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    on_change=lambda e, it=item: it.update(
                        {"cap_nominal_str": e.control.value}
                    ),
                )

                tf_cap_1 = ft.TextField(
                    value=item["cap_1_str"],
                    width=w_c1,
                    hint_text="mAh",
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    on_change=lambda e, it=item, lbl=txt_total_fila: (
                        it.update({"cap_1_str": e.control.value}),
                        actualizar_total_en_vivo(it, lbl),
                    ),
                )

                tf_cap_2 = ft.TextField(
                    value=item["cap_2_str"],
                    width=95,
                    hint_text="mAh",
                    disabled=(item["cap_2_habilitada"] != "Sí"),
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    on_change=lambda e, it=item, lbl=txt_total_fila: (
                        it.update({"cap_2_str": e.control.value}),
                        actualizar_total_en_vivo(it, lbl),
                    ),
                )

                def al_cambiar_hab_c2(evt, it=item, tf=tf_cap_2, lbl=txt_total_fila):
                    it["cap_2_habilitada"] = evt.control.value
                    if evt.control.value != "Sí":
                        it["cap_2_str"] = ""
                        tf.value = ""
                        tf.disabled = True
                    else:
                        tf.disabled = False
                    tf.update()
                    actualizar_total_en_vivo(it, lbl)

                dd_hab_c2 = ft.Dropdown(
                    value=item["cap_2_habilitada"],
                    width=64,
                    options=[ft.dropdown.Option("No"), ft.dropdown.Option("Sí")],
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=6, vertical=4),
                    on_select=al_cambiar_hab_c2,
                )

                tf_cap_3 = ft.TextField(
                    value=item["cap_3_str"],
                    width=95,
                    hint_text="mAh",
                    disabled=(item["cap_3_habilitada"] != "Sí"),
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
                    on_change=lambda e, it=item, lbl=txt_total_fila: (
                        it.update({"cap_3_str": e.control.value}),
                        actualizar_total_en_vivo(it, lbl),
                    ),
                )

                def al_cambiar_hab_c3(evt, it=item, tf=tf_cap_3, lbl=txt_total_fila):
                    it["cap_3_habilitada"] = evt.control.value
                    if evt.control.value != "Sí":
                        it["cap_3_str"] = ""
                        tf.value = ""
                        tf.disabled = True
                    else:
                        tf.disabled = False
                    tf.update()
                    actualizar_total_en_vivo(it, lbl)

                dd_hab_c3 = ft.Dropdown(
                    value=item["cap_3_habilitada"],
                    width=64,
                    options=[ft.dropdown.Option("No"), ft.dropdown.Option("Sí")],
                    dense=True,
                    content_padding=ft.Padding.symmetric(horizontal=6, vertical=4),
                    on_select=al_cambiar_hab_c3,
                )

                es_fila_scroll = (
                    clave_scroll is not None and clave_linea == clave_scroll
                )
                if es_fila_scroll:
                    fila_scroll_encontrada = True

                renglones.append(
                    ft.Container(
                        key=(
                            ft.ScrollKey("ultimo_escaneo_celda")
                            if es_fila_scroll
                            else None
                        ),
                        padding=ft.Padding(left=10, right=10, top=6, bottom=6),
                        bgcolor=ft.Colors.RED_50 if tiene_error else None,
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Text(
                                    item["codigo"],
                                    width=w_id,
                                    weight=ft.FontWeight.W_500,
                                    size=13,
                                ),
                                ft.Text(
                                    item["numero"],
                                    width=w_num,
                                    text_align=ft.TextAlign.CENTER,
                                    size=13,
                                ),
                                dd_quimica,
                                ft.Text(item["tamano"], width=w_tam, size=13),
                                tf_resistencia,
                                tf_cap_nominal,
                                tf_cap_1,
                                ft.Row(
                                    [dd_hab_c2, tf_cap_2],
                                    width=w_c2,
                                    spacing=4,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Row(
                                    [dd_hab_c3, tf_cap_3],
                                    width=w_c3,
                                    spacing=4,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                txt_total_fila,
                                ft.Container(
                                    width=w_acc,
                                    alignment=ft.Alignment(0, 0),
                                    content=ft.IconButton(
                                        ft.Icons.DELETE,
                                        icon_color=ft.Colors.RED,
                                        icon_size=20,
                                        tooltip="Eliminar registro",
                                        on_click=lambda e, c=clave_linea: abrir_dialogo_eliminar(
                                            c
                                        ),
                                    ),
                                ),
                            ],
                        ),
                    )
                )
                renglones.append(
                    ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_200)
                )

            panel_tabla_reg.controls.clear()
            panel_tabla_reg.controls.append(cabecera_rejilla)

            if renglones:
                panel_tabla_reg.controls.append(
                    ft.Container(
                        content=ft.ListView(
                            ref=lista_reg_ref,
                            controls=renglones,
                            expand=True,
                            spacing=4,
                            build_controls_on_demand=False,
                            cache_extent=3000,
                        ),
                        expand=True,
                    )
                )
            else:
                panel_tabla_reg.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Text(
                                    "Esperando registros del lector de códigos de barras...",
                                    size=14,
                                    italic=True,
                                    color=ft.Colors.GREY_500,
                                )
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        padding=40,
                    )
                )
            page.update()

            if fila_scroll_encontrada:

                async def desplazar_ultima_celda():
                    lista = lista_reg_ref.current
                    if lista is not None:
                        await lista.scroll_to(
                            scroll_key="ultimo_escaneo_celda",
                            duration=300,
                            curve=ft.AnimationCurve.EASE_OUT,
                        )

                page.run_task(desplazar_ultima_celda)

        def lanzar_formulario_registro_pdf(evt):
            alerta_error_reg.value = ""

            if not lote_celdas:
                alerta_error_reg.value = (
                    "No se ha registrado ninguna celda en la lista para poder continuar."
                )
                page.update()
                page.run_task(input_codigo.focus)
                return

            for clave_linea, item in lote_celdas.items():
                err_ui, _ = validar_item_celda(item, clave_linea)
                if err_ui:
                    alerta_error_reg.value = (
                        "Error: Deben corregirse los registros marcados en rojo antes de guardar."
                    )
                    renderizar_rejilla_celdas()
                    return

                res_val = parsear_numero_positivo(
                    item["resistencia_str"], permitir_cero=False
                )
                cnom_val = parsear_numero_positivo(
                    item["cap_nominal_str"], permitir_cero=False
                )
                c1_val = parsear_numero_positivo(
                    item["cap_1_str"], permitir_cero=True
                )

                if res_val is None:
                    alerta_error_reg.value = (
                        f"La celda '{item['codigo']}' requiere una Resistencia Interna mayor a 0."
                    )
                    page.update()
                    return

                if cnom_val is None:
                    alerta_error_reg.value = (
                        f"La celda '{item['codigo']}' requiere una Capacidad Nominal mayor a 0."
                    )
                    page.update()
                    return

                if c1_val is None:
                    alerta_error_reg.value = (
                        f"La celda '{item['codigo']}' requiere un valor numérico válido en Capacidad 1."
                    )
                    page.update()
                    return

                if item["cap_2_habilitada"] == "Sí":
                    c2_val = parsear_numero_positivo(
                        item["cap_2_str"], permitir_cero=True
                    )
                    if c2_val is None:
                        alerta_error_reg.value = (
                            f"La celda '{item['codigo']}' tiene Capacidad 2 en 'Sí' pero sin un valor numérico válido."
                        )
                        page.update()
                        return

                if item["cap_3_habilitada"] == "Sí":
                    c3_val = parsear_numero_positivo(
                        item["cap_3_str"], permitir_cero=True
                    )
                    if c3_val is None:
                        alerta_error_reg.value = (
                            f"La celda '{item['codigo']}' tiene Capacidad 3 en 'Sí' pero sin un valor numérico válido."
                        )
                        page.update()
                        return

            input_folio_m = ft.TextField(
                label="Número de Folio (Se asigna al guardar)",
                value="Se asignará automáticamente",
                disabled=True,
                width=340,
                prefix_icon=ft.Icons.NUMBERS,
            )
            input_sol_m = ft.TextField(
                label="Solicitante (Fijo por Sesión)",
                value=str(sesion.nombre_completo),
                disabled=True,
                width=340,
                prefix_icon=ft.Icons.PERSON,
            )
            input_acc_m = ft.TextField(
                label="Acción",
                value="REGISTRAR",
                disabled=True,
                width=340,
                prefix_icon=ft.Icons.MOVE_TO_INBOX,
            )

            def subproceso_guardado_celdas(v_obs):
                transaccion_confirmada = False
                try:
                    def ejecutar_lote(cur):
                        cur.execute(
                            "SELECT nextval('celdas.secuencia_folios_tronix') AS folio_lote;"
                        )
                        folio_lote_num = int(cur.fetchone()["folio_lote"])
                        folio_primer_registro = f"{folio_lote_num:05d}"
                        celdas_para_pdf = []

                        for item in lote_celdas.values():
                            res_val = parsear_numero_positivo(
                                item["resistencia_str"], permitir_cero=False
                            )
                            cnom_val = parsear_numero_positivo(
                                item["cap_nominal_str"], permitir_cero=False
                            )
                            c1_val = parsear_numero_positivo(
                                item["cap_1_str"], permitir_cero=True
                            )
                            c2_val = (
                                parsear_numero_positivo(
                                    item["cap_2_str"], permitir_cero=True
                                )
                                if item["cap_2_habilitada"] == "Sí"
                                else None
                            )
                            c3_val = (
                                parsear_numero_positivo(
                                    item["cap_3_str"], permitir_cero=True
                                )
                                if item["cap_3_habilitada"] == "Sí"
                                else None
                            )
                            ctot_val = (
                                c1_val
                                + (c2_val if c2_val is not None else 0.0)
                                + (c3_val if c3_val is not None else 0.0)
                            )

                            cur.execute(
                                """
                                SELECT celdas.registrar_celda(
                                    %s, %s, %s, %s, %s, %s, %s, %s, %s
                                ) AS id_celda;
                                """,
                                (
                                    item["codigo"],
                                    item["quimica"],
                                    res_val,
                                    cnom_val,
                                    c1_val,
                                    c2_val,
                                    c3_val,
                                    sesion.id_usuario,
                                    v_obs,
                                ),
                            )
                            res_ins = cur.fetchone()
                            if not res_ins or not res_ins["id_celda"]:
                                raise Exception(
                                    f"No se pudo registrar la celda {item['codigo']}."
                                )

                            id_celda_nueva = res_ins["id_celda"]

                            cur.execute(
                                """
                                UPDATE celdas.historial_celdas
                                SET folio_movimiento = %s
                                WHERE id_celda = %s
                                  AND evento = 'REGISTRO';
                                """,
                                (folio_lote_num, id_celda_nueva),
                            )

                            celdas_para_pdf.append(
                                {
                                    "codigo": item["codigo"],
                                    "numero": item["numero"],
                                    "quimica": item["quimica"],
                                    "tamano": item["tamano"],
                                    "resistencia": res_val,
                                    "cap_nominal": cnom_val,
                                    "cap_1": c1_val,
                                    "cap_2": c2_val,
                                    "cap_3": c3_val,
                                    "cap_total": ctot_val,
                                }
                            )

                        return {
                            "folio": folio_primer_registro or "00001",
                            "celdas_pdf": celdas_para_pdf,
                        }

                    resultado = ejecutar_transaccion(ejecutar_lote)
                    transaccion_confirmada = True

                    datos_ticket_pdf = {
                        "folio": resultado["folio"],
                        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "solicitante": sesion.nombre_completo,
                        "departamento": sesion.area,
                        "accion": "REGISTRAR",
                        "observaciones": v_obs,
                    }

                    generar_pdf_registro_celdas(
                        datos_ticket_pdf, resultado["celdas_pdf"]
                    )

                    dialogo_confirmacion.open = False
                    page.update()

                    def cerrar_y_reiniciar(_):
                        dialogo_exito.open = False
                        lote_celdas.clear()
                        page.update()
                        pantalla_registrar_celdas(None)

                    def cerrar_y_menu(_):
                        dialogo_exito.open = False
                        lote_celdas.clear()
                        page.update()
                        pantalla_menu()

                    dialogo_exito = ft.AlertDialog(
                        modal=True,
                        title=ft.Text(
                            "Inventario de celdas actualizado",
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREEN_900,
                        ),
                        content=ft.Text(
                            "¡Celdas registradas con éxito en el inventario!\n"
                            "Su comprobante ha sido generado en el Historial."
                        ),
                        actions=[
                            ft.TextButton(
                                "Nuevo Lote", on_click=cerrar_y_reiniciar
                            ),
                            ft.TextButton(
                                "Salir al Menú", on_click=cerrar_y_menu
                            ),
                        ],
                        actions_alignment=ft.MainAxisAlignment.END,
                    )
                    page.show_dialog(dialogo_exito)

                except Exception as err:
                    dialogo_confirmacion.open = False
                    page.update()
                    if transaccion_confirmada:
                        alerta_error_reg.value = (
                            "Las celdas quedaron registradas, pero ocurrió un error al generar el PDF."
                        )
                    else:
                        detalle_err = (
                            str(err).splitlines()[0]
                            if str(err)
                            else "Error desconocido"
                        )
                        alerta_error_reg.value = (
                            f"No se pudo completar el registro: {detalle_err}"
                        )
                    page.update()

            def guardar_en_db_celdas(evt):
                obs_capturada = (
                    input_observaciones.value.strip()
                    if input_observaciones.value
                    else "Sin ninguna observación."
                )

                dialogo_formulario.open = False
                dialogo_confirmacion.title = None
                dialogo_confirmacion.content = ft.Container(
                    width=400,
                    height=120,
                    padding=20,
                    content=ft.Row(
                        [
                            ft.ProgressRing(
                                width=50,
                                height=50,
                                stroke_width=5,
                                color=ft.Colors.GREEN_900,
                            ),
                            ft.Container(width=15),
                            ft.Text(
                                "Registrando celdas...",
                                size=18,
                                weight=ft.FontWeight.W_500,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                )
                dialogo_confirmacion.actions = []
                dialogo_confirmacion.open = True
                page.update()
                subproceso_guardado_celdas(obs_capturada)

            def mostrar_resumen_celdas_modal(_):
                resumen_lista = [
                    f"☆ {item['codigo']} ({item['quimica']} · {item['tamano']}) - Total: {calcular_total_fila(item):g} mAh"
                    for item in lote_celdas.values()
                ]

                def cerrar_lista(_):
                    dialogo_formulario.title = ft.Text(
                        "Formulario de Registro de Celdas",
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.GREEN_900,
                    )
                    dialogo_formulario.content = contenido_formulario
                    dialogo_formulario.actions = acciones_formulario
                    page.update()

                dialogo_formulario.title = ft.Text(
                    "Resumen de Celdas a Registrar", weight=ft.FontWeight.BOLD
                )
                dialogo_formulario.content = ft.Container(
                    width=400,
                    height=200,
                    content=ft.ListView(
                        [
                            ft.Text(linea, size=14, weight=ft.FontWeight.W_500)
                            for linea in resumen_lista
                        ]
                    ),
                )
                dialogo_formulario.actions = [
                    ft.TextButton("Cerrar Lista", on_click=cerrar_lista)
                ]
                page.update()

            contenido_formulario = ft.Container(
                width=380,
                height=360,
                content=ft.ListView(
                    [
                        ft.Text(
                            "Por favor complete los datos para el comprobante de ingreso",
                            size=13,
                            color=ft.Colors.GREY_700,
                        ),
                        ft.Container(height=5),
                        input_folio_m,
                        input_sol_m,
                        input_acc_m,
                        input_observaciones,
                        ft.Container(height=5),
                        ft.OutlinedButton(
                            "Ver lista completa de celdas",
                            on_click=mostrar_resumen_celdas_modal,
                            width=340,
                        ),
                    ],
                    spacing=12,
                ),
            )

            acciones_formulario = [
                ft.TextButton(
                    "Guardar Información", on_click=guardar_en_db_celdas
                ),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple),
            ]

            dialogo_formulario.title = ft.Text(
                "Formulario de Registro de Celdas",
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.GREEN_900,
            )
            dialogo_formulario.content = contenido_formulario
            dialogo_formulario.actions = acciones_formulario
            page.show_dialog(dialogo_formulario)

        page.add(
            ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(
                                "REGISTRAR CELDAS",
                                size=24,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Row(
                                [
                                    ft.FilledButton(
                                        "Listo",
                                        icon=ft.Icons.CHECK,
                                        on_click=lanzar_formulario_registro_pdf,
                                        tooltip="Registrar celdas",
                                        bgcolor=ft.Colors.GREEN_50,
                                        color=ft.Colors.GREEN_800,
                                        style=ft.ButtonStyle(
                                            shape=ft.RoundedRectangleBorder(
                                                radius=12
                                            )
                                        ),
                                    ),
                                    ft.FilledButton(
                                        "Cancelar",
                                        icon=ft.Icons.CLOSE,
                                        on_click=lambda _: lanzar_alerta_cancelacion(),
                                        tooltip="Cancelar movimiento",
                                        bgcolor=ft.Colors.GREEN_50,
                                        color=ft.Colors.RED_700,
                                        style=ft.ButtonStyle(
                                            shape=ft.RoundedRectangleBorder(
                                                radius=12
                                            )
                                        ),
                                    ),
                                    ft.Image(src="Tronix_1.png", height=50),
                                    ft.Container(width=5),
                                ],
                                spacing=10,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Row([ft.Container(width=80), usuario_txt]),
                        ],
                        alignment=ft.MainAxisAlignment.START,
                    ),
                    ft.Container(height=10),
                    ft.Row(
                        controls=[input_codigo],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        controls=[alerta_error_reg],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Divider(height=20, thickness=1, color=ft.Colors.GREY_300),
                    panel_tabla_reg,
                ],
                expand=True,
                spacing=15,
            )
        )
        renderizar_rejilla_celdas()
        page.update()
        page.run_task(input_codigo.focus)


    def pantalla_ver_esquemas(e=None):
        page.controls.clear()

        esquema_seleccionado = {"data": None}
        panel_detalle_izq = ft.Column(expand=True, spacing=15)
        lista_esquemas_der = ft.Column(
            expand=True, spacing=6, scroll=ft.ScrollMode.ADAPTIVE
        )

        def verificar_tabla_esquemas_existe():
            res = ejecutar_consulta(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'celdas'
                      AND table_name = 'esquemas_bateria'
                ) AS existe;
                """,
                retorno=True,
            )
            return bool(res and res[0].get("existe"))

        def abrir_dialogo_pin_bloqueo(esq):
            esta_bloqueado = bool(esq.get("bloqueado"))
            accion_txt = "Desbloquear" if esta_bloqueado else "Bloquear"

            tf_pin_usuario = ft.TextField(
                label="PIN de Tarjeta / Acceso Manual",
                label_style=ft.TextStyle(color=ft.Colors.GREEN_900),
                color=ft.Colors.GREEN_900,
                cursor_color=ft.Colors.GREEN_900,
                password=True,
                can_reveal_password=True,
                width=320,
                autofocus=True,
                prefix_icon=ft.Icons.LOCK_ROUNDED,
            )
            txt_error_pin = ft.Text(
                "", color=ft.Colors.RED_700, size=12, weight=ft.FontWeight.W_500
            )

            def confirmar_candado(_):
                pin_val = (tf_pin_usuario.value or "").strip()
                if not pin_val:
                    txt_error_pin.value = "Ingresa tu PIN de acceso manual."
                    page.update()
                    return

                res_u = ejecutar_consulta(
                    """
                    SELECT password_tarjeta_hash, password_web_hash
                    FROM public.usuarios_sistema
                    WHERE id_usuario = %s AND activo = TRUE;
                    """,
                    (sesion.id_usuario,),
                    retorno=True,
                )
                if not res_u:
                    txt_error_pin.value = "No se pudo validar tu usuario en sesión."
                    page.update()
                    return

                u_row = res_u[0]
                pin_valido = (
                    (
                        u_row.get("password_tarjeta_hash")
                        and verificar_hash_credencial(
                            u_row["password_tarjeta_hash"], pin_val
                        )
                    )
                    or (
                        u_row.get("password_web_hash")
                        and verificar_hash_credencial(
                            u_row["password_web_hash"], pin_val
                        )
                    )
                )

                if not pin_valido:
                    txt_error_pin.value = "PIN incorrecto."
                    tf_pin_usuario.value = ""
                    page.update()
                    return

                nuevo_estado_bloqueo = not esta_bloqueado
                ejecutar_consulta(
                    """
                    UPDATE celdas.esquemas_bateria
                    SET bloqueado = %s,
                        fecha_actualizacion = CURRENT_TIMESTAMP
                    WHERE id_esquema = %s;
                    """,
                    (nuevo_estado_bloqueo, esq["id_esquema"]),
                )

                dlg_pin.open = False
                page.update()
                cargar_esquemas_pendientes(id_mantener=esq["id_esquema"])

            dlg_pin = ft.AlertDialog(
                modal=True,
                title=ft.Text(
                    f"{accion_txt} Esquema #{int(esq['folio_esquema']):05d}",
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_900,
                ),
                content=ft.Container(
                    width=340,
                    height=145,
                    content=ft.Column(
                        [
                            ft.Text(
                                f"Ingresa tu PIN para {accion_txt.lower()} la edición de este esquema:",
                                size=13,
                                color=ft.Colors.GREY_700,
                            ),
                            tf_pin_usuario,
                            txt_error_pin,
                        ],
                        spacing=10,
                    ),
                ),
                actions=[
                    ft.FilledButton(
                        accion_txt,
                        bgcolor=ft.Colors.GREEN_900,
                        color=ft.Colors.WHITE,
                        on_click=confirmar_candado,
                    ),
                    ft.TextButton(
                        "Cancelar",
                        on_click=lambda _: setattr(dlg_pin, "open", False)
                        or page.update(),
                    ),
                ],
            )
            page.show_dialog(dlg_pin)

        def renderizar_detalle_izquierdo():
            panel_detalle_izq.controls.clear()
            esq = esquema_seleccionado["data"]

            if not esq:
                panel_detalle_izq.controls.append(
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Column(
                            [
                                ft.Icon(
                                    ft.Icons.SCHEMA_OUTLINED,
                                    size=56,
                                    color=ft.Colors.GREY_400,
                                ),
                                ft.Text(
                                    "Selecciona un esquema pendiente del menú derecho o crea uno nuevo.",
                                    size=15,
                                    color=ft.Colors.GREY_600,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                        ),
                    )
                )
                page.update()
                return

            folio_str = f"{int(esq.get('folio_esquema', 0)):05d}"
            es_creador = str(esq.get("id_usuario_creador")) == str(sesion.id_usuario)
            esta_bloqueado = bool(esq.get("bloqueado"))
            puede_editar = (not esta_bloqueado) or es_creador

            controles_acciones_sup = [
                ft.FilledButton(
                    "Editar",
                    icon=ft.Icons.EDIT_NOTE_ROUNDED,
                    disabled=not puede_editar,
                    bgcolor=ft.Colors.GREEN_900 if puede_editar else ft.Colors.GREY_300,
                    color=ft.Colors.WHITE,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                    on_click=lambda _: pantalla_crear_esquema(),
                )
            ]

            if es_creador:
                controles_acciones_sup.append(
                    ft.IconButton(
                        icon=(
                            ft.Icons.LOCK_ROUNDED
                            if esta_bloqueado
                            else ft.Icons.LOCK_OPEN_ROUNDED
                        ),
                        icon_color=(
                            ft.Colors.AMBER_900
                            if esta_bloqueado
                            else ft.Colors.GREEN_900
                        ),
                        tooltip=(
                            "Desbloquear esquema (PIN requerido)"
                            if esta_bloqueado
                            else "Bloquear esquema (PIN requerido)"
                        ),
                        on_click=lambda _, item=esq: abrir_dialogo_pin_bloqueo(item),
                    )
                )

            encabezado_detalle = ft.Row(
                controls=[
                    ft.Column(
                        [
                            ft.Text(
                                f"ESQUEMA PENDIENTE #{folio_str}",
                                size=22,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.GREEN_900,
                            ),
                            ft.Text(
                                f"Creado por: {esq.get('creador', 'Sin especificar')}  |  "
                                f"Estado: {'BLOQUEADO' if esta_bloqueado else 'DISPONIBLE PARA EDICIÓN'}",
                                size=13,
                                color=ft.Colors.GREY_700,
                            ),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                    ft.Row(controls=controles_acciones_sup, spacing=10),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )

            cuerpo_detalle = ft.ListView(
                expand=True,
                spacing=12,
                controls=[
                    ft.Container(
                        bgcolor=ft.Colors.GREEN_50,
                        padding=14,
                        border_radius=8,
                        content=ft.Column(
                            [
                                ft.Text(
                                    "Parámetros y Configuración de la Batería",
                                    weight=ft.FontWeight.BOLD,
                                    size=15,
                                    color=ft.Colors.GREEN_900,
                                ),
                                ft.Text(
                                    str(
                                        esq.get("resumen_parametros")
                                        or "Sin parámetros técnicos registrados."
                                    ),
                                    size=13,
                                ),
                            ],
                            spacing=6,
                        ),
                    ),
                    ft.Container(
                        border=ft.Border.all(1, ft.Colors.GREY_300),
                        padding=14,
                        border_radius=8,
                        content=ft.Column(
                            [
                                ft.Text(
                                    "Celdas Asignadas y Conexiones",
                                    weight=ft.FontWeight.BOLD,
                                    size=15,
                                    color=ft.Colors.GREEN_900,
                                ),
                                ft.Text(
                                    str(
                                        esq.get("resumen_celdas")
                                        or "Detalle de celdas pendiente de Fase 5."
                                    ),
                                    size=13,
                                ),
                            ],
                            spacing=6,
                        ),
                    ),
                    ft.Container(
                        border=ft.Border.all(1, ft.Colors.GREY_300),
                        padding=14,
                        border_radius=8,
                        content=ft.Column(
                            [
                                ft.Text(
                                    "Materiales Asignados (Inventario TRONIX)",
                                    weight=ft.FontWeight.BOLD,
                                    size=15,
                                    color=ft.Colors.GREEN_900,
                                ),
                                ft.Text(
                                    str(
                                        esq.get("resumen_materiales")
                                        or "Detalle de materiales pendiente de Fase 6."
                                    ),
                                    size=13,
                                ),
                            ],
                            spacing=6,
                        ),
                    ),
                ],
            )

            panel_detalle_izq.controls.extend(
                [encabezado_detalle, ft.Divider(), cuerpo_detalle]
            )
            page.update()

        def cargar_esquemas_pendientes(id_mantener=None):
            lista_esquemas_der.controls.clear()
            esquemas = []

            if verificar_tabla_esquemas_existe():
                esquemas = ejecutar_consulta(
                    """
                    SELECT
                        eb.*,
                        u.nombre_completo AS creador
                    FROM celdas.esquemas_bateria eb
                    JOIN public.usuarios_sistema u
                        ON u.id_usuario = eb.id_usuario_creador
                    WHERE UPPER(eb.estado) = 'PENDIENTE'
                    ORDER BY eb.fecha_creacion DESC;
                    """,
                    retorno=True,
                )

            if esquemas and len(esquemas) > 0:
                if id_mantener is not None:
                    encontrado = next(
                        (
                            item
                            for item in esquemas
                            if str(item["id_esquema"]) == str(id_mantener)
                        ),
                        None,
                    )
                    esquema_seleccionado["data"] = encontrado or esquemas[0]
                elif esquema_seleccionado["data"] is None:
                    esquema_seleccionado["data"] = esquemas[0]

                for esq in esquemas:
                    seleccionado = (
                        esquema_seleccionado["data"] is not None
                        and str(esq["id_esquema"])
                        == str(esquema_seleccionado["data"]["id_esquema"])
                    )
                    folio_txt = f"Esquema #{int(esq['folio_esquema']):05d}"
                    esta_bloq = bool(esq.get("bloqueado"))

                    def seleccionar_item(evt, item=esq):
                        esquema_seleccionado["data"] = item
                        cargar_esquemas_pendientes(id_mantener=item["id_esquema"])

                    lista_esquemas_der.controls.append(
                        ft.Container(
                            bgcolor=(
                                ft.Colors.GREEN_100
                                if seleccionado
                                else ft.Colors.WHITE
                            ),
                            border=ft.Border.all(
                                1,
                                ft.Colors.GREEN_800
                                if seleccionado
                                else ft.Colors.GREY_300,
                            ),
                            border_radius=8,
                            padding=ft.Padding(left=10, right=10, top=8, bottom=8),
                            on_click=seleccionar_item,
                            content=ft.Row(
                                controls=[
                                    ft.Column(
                                        [
                                            ft.Text(
                                                folio_txt,
                                                weight=ft.FontWeight.BOLD,
                                                size=13,
                                                color=ft.Colors.GREEN_900,
                                            ),
                                            ft.Text(
                                                str(esq.get("creador", "")),
                                                size=11,
                                                color=ft.Colors.GREY_700,
                                            ),
                                        ],
                                        spacing=2,
                                        expand=True,
                                    ),
                                    ft.Icon(
                                        ft.Icons.LOCK_ROUNDED,
                                        size=18,
                                        color=ft.Colors.AMBER_900,
                                        visible=esta_bloq,
                                        tooltip="Esquema bloqueado por su creador",
                                    ),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        )
                    )
            else:
                esquema_seleccionado["data"] = None
                lista_esquemas_der.controls.append(
                    ft.Container(
                        padding=20,
                        alignment=ft.Alignment(0, 0),
                        content=ft.Text(
                            "No hay esquemas pendientes.",
                            size=13,
                            italic=True,
                            color=ft.Colors.GREY_600,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    )
                )

            renderizar_detalle_izquierdo()

        panel_izquierdo_contenedor = ft.Container(
            content=panel_detalle_izq,
            padding=20,
            expand=True,
        )

        menu_derecho = ft.Container(
            width=280,
            bgcolor=ft.Colors.GREY_50,
            border=ft.Border.only(left=ft.BorderSide(1, ft.Colors.GREY_300)),
            padding=12,
            content=ft.Column(
                expand=True,
                spacing=10,
                controls=[
                    ft.Text(
                        "ESQUEMAS PENDIENTES",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.GREEN_900,
                    ),
                    ft.Divider(height=1),
                    lista_esquemas_der,
                    ft.Divider(height=1),
                    ft.FilledButton(
                        "Crear Esquema",
                        icon=ft.Icons.ADD_ROUNDED,
                        width=256,
                        height=46,
                        bgcolor=ft.Colors.GREEN_900,
                        color=ft.Colors.WHITE,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=8)
                        ),
                        on_click=lambda _: pantalla_crear_esquema(),
                    ),
                ],
            ),
        )

        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_menu,
                ),
                title=ft.Text(
                    "ESQUEMAS DE BATERÍAS",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Container(
                        content=ft.Image(src="Tronix_1.png", height=50),
                        padding=ft.Padding.only(right=15),
                    )
                ],
            ),
            ft.Row(
                controls=[panel_izquierdo_contenedor, menu_derecho],
                expand=True,
                spacing=0,
            ),
        )

        cargar_esquemas_pendientes()
        page.update()



    def pantalla_crear_esquema(e=None):
        page.controls.clear()
        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_ver_esquemas,
                ),
                title=ft.Text(
                    "CREAR ESQUEMA DE BATERÍA",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Container(
                        content=ft.Image(src="Tronix_1.png", height=50),
                        padding=ft.Padding.only(right=15),
                    )
                ],
            ),
            ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(
                    "PENDIENTE",
                    size=36,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREY_600,
                ),
            ),
        )
        page.update()



    pantalla_bienvenida()
    page.run_task(inicializar_escala_arranque)

if __name__ == "__main__":
    ft.run(main, assets_dir=os.path.join(BASE_DIR, "Recursos"))