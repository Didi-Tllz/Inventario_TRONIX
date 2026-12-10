import flet as ft
import psycopg2
from psycopg2 import extras
import hashlib
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
import os
import sys
from dotenv import load_dotenv
BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
load_dotenv(dotenv_path=os.path.join(BASE_DIR, ".env"))
import asyncio
from datetime import datetime
import subprocess
from decimal import Decimal, InvalidOperation
import time

ARGON2_HASHER = PasswordHasher()

def generar_hash_credencial(credencial):
    """Genera un hash Argon2id para una contraseña o PIN."""
    return ARGON2_HASHER.hash(str(credencial))


def verificar_hash_credencial(hash_guardado, credencial):
    """Verifica una credencial contra un hash Argon2id."""
    try:
        return ARGON2_HASHER.verify(
            str(hash_guardado),
            str(credencial)
        )
    except (VerifyMismatchError, VerificationError, ValueError):
        return False

TITULOS_TABLAS = {
    "usuarios_sistema": "Usuarios del sistema",
    "familias_producto": "Familias de productos",
    "familia_caracteristicas": "Características por familia",
    "caracteristicas_producto": "Características generales",
    "diccionario_tokens": "Diccionario de tokens",
    "patrones_token": "Patrones de interpretación",
    "reglas_calculo_caracteristica": "Reglas de cálculos",
    "reglas_id_familia": "Interpretación de ID por familia",
    "token_componentes": "Separación de Tokens",
    "token_familia": "Interpretación de tokens por familia",
    "quimicas_inventario": "Químicas",
    "ubicaciones_inventario": "Ubicaciones del Inventario",
    "almacenes_inventario": "Almacenes",
    "configuracion_minimos_stock": "Alertas de mínimos de stock",
    "configuracion_minimos_tipos": "Tipos asociados a las alertas",
    "exclusiones_alertas_producto": "Exclusiones de alertas",
    "celdas.catalogo_quimicas": "Químicas de Celdas",
    "celdas.catalogo_tam": "Tamaños de Celdas",
    "celdas.celdas_inventario": "Inventario de Celdas"
}


ETIQUETAS_COLUMNAS = {
    "username": "USUARIO",
    "codigo_tarjeta": "CÓDIGO TARJETA",
    "nombre_completo": "NOMBRE COMPLETO",
    "area": "ÁREA",
    "rol": "ROL",
    "activo": "ESTADO",

    "codigo_familia": "TOKEN FAMILIA",
    "nombre_familia": "FAMILIA",
    "descripcion": "DESCRIPCIÓN",
    "unidad": "UNIDAD MEDIDA",

    "codigo_caracteristica": "CARACTERÍSTICA",
    "nombre_caracteristica": "NOMBRE CARACTERÍSTICA",
    "tipo_dato": "TIPO DATO",

    "familia": "FAMILIA",
    "caracteristica": "NOMBRE CARACTERÍSTICA",
    "prioridad": "PRIORIDAD",
    "obligatorio": "OBLIGATORIO",

    "nombre_quimica": "QUÍMICA",

    "nombre_ubicacion": "UBICACIÓN",

    "nombre_almacen": "ALMACÉN",

    "propiedad_origen": "CARACTERÍSTICA LEÍDA",
    "operacion": "OPERACIÓN",
    "factor": "FACTOR",
    "propiedad_destino": "CARACTERÍSTICA DESTINO",

    "codigo_token": "TOKEN",
    "nombre_mostrado": "SIGNIFICADO",
    "tipo_token": "CARACTERÍSTICA",  

    "nombre_patron": "NOMBRE CARACTERÍSTICA",
    "expresion_regular": "EXPRESIÓN",
    "sufijo_unidad": "SUFIJO UNIDAD",

    "propiedad": "NOMBRE CARACTERÍSTICA",
    "permite_valor_libre": "VALOR LIBRE",

    "codigo_compuesto": "TOKEN COMPUESTO",
    "codigo_componente": "SIGNIFICADO",

    "interpretacion": "CARACTERÍSTICA",

    "tipos": "TIPO",
    "quimica": "QUÍMICA",
    "stock_minimo_critico": "STOCK CRÍTICO",
    "stock_minimo_alerta": "STOCK ALERTA",

    "producto": "PRODUCTO",

    "acciones": "ACCIONES",
    "ubicacion": "UBICACIÓN",
    "tipo_interpretacion": "TIPO INTERPRETACIÓN",
    "critico": "STOCK CRÍTICO",
    "alerta": "STOCK ALERTA",

    "codigo_tamano": "TAMAÑO",
    "quimica_celda": "QUÍMICA"
}


def obtener_etiqueta_columna(tabla, columna, pk, metadatos=None):
    if columna == pk:
        return "ID"

    if columna in ETIQUETAS_COLUMNAS:
        return ETIQUETAS_COLUMNAS[columna]

    if metadatos and tabla in metadatos:
        campo = next(
            (
                c for c in metadatos[tabla]["campos"]
                if c["col"] == columna
            ),
            None
        )
        if campo:
            return campo["label"]

    return columna.replace("_", " ").strip().title()


DB_PARAMS = {
    "host": os.getenv("TRONIX_DB_HOST"),
    "database": os.getenv("TRONIX_DB_NAME"),
    "user": os.getenv("TRONIX_DB_USER"),
    "password": os.getenv("TRONIX_DB_PASSWORD"),
    "port": os.getenv("TRONIX_DB_PORT")
}

def ejecutar_consulta(query, params=None, retorno=False):
    conn = None
    resultado = []
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor(cursor_factory=extras.RealDictCursor)

        es_escritura = any(keyword in query.upper() for keyword in ["INSERT", "UPDATE", "DELETE", "CERRAR"])
        if es_escritura and sesion and sesion.id_usuario:
            cur.execute(
                "SELECT set_config('tronix.usuario_id', %s, true);",
                (str(sesion.id_usuario),)
            )
        cur.execute(query, params)
        if retorno:
            resultado = cur.fetchall()
        if es_escritura and sesion and sesion.id_usuario:
            conn.commit() 
        else:
            conn.commit()
        cur.close()
    except Exception as e:
        print(
            "Error crítico en pasarela de datos SQL:",
            type(e).__name__
        )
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
                (str(sesion.id_usuario),)
            )

        resultado = funcion_transaccion(cur)

        conn.commit()
        return resultado

    except Exception as e:
        if conn:
            conn.rollback()

        print(
            "ERROR EN TRANSACCIÓN:",
            type(e).__name__
        )
        raise

    finally:
        if cur:
            cur.close()

        if conn:
            conn.close()



def generar_pdf_solicitud(datos_ticket, lista_productos):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    carpeta_solicitudes = os.path.join(BASE_DIR, "Solicitudes")
    if not os.path.exists(carpeta_solicitudes):
        os.makedirs(carpeta_solicitudes)

    nombre_archivo = os.path.join(carpeta_solicitudes, f"Solicitud_{datos_ticket['folio']}.pdf")
    doc = SimpleDocTemplate(
        nombre_archivo,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    story = []

    styles = getSampleStyleSheet()
    style_normal = styles['Normal']
    style_empresa = ParagraphStyle(
        'NombreCorp', parent=style_normal,
        fontName='Helvetica-Bold', fontSize=20, alignment=1
    )
    style_titulo = ParagraphStyle(
        'TituloCorp', parent=style_normal,
        fontName='Helvetica', fontSize=14, alignment=1
    )
    style_bloque_folio = ParagraphStyle(
        'BloqueFolio', parent=style_normal,
        fontName='Helvetica', fontSize=12, alignment=2
    )
    style_campo = ParagraphStyle(
        'CampoCorp', parent=style_normal,
        fontName='Helvetica', fontSize=10, leading=14
    )
    style_tabla_header = ParagraphStyle(
        'TabHeader', parent=style_normal,
        fontName='Helvetica-Bold', fontSize=10, alignment=1
    )
    style_tabla_centro = ParagraphStyle(
        'TabCentro', parent=style_normal,
        fontName='Helvetica', fontSize=10, alignment=1
    )
    style_tabla_izq = ParagraphStyle(
        'TabIzq', parent=style_normal,
        fontName='Helvetica', fontSize=10, alignment=0
    )
    style_firma = ParagraphStyle(
        'FirmaStyle', parent=style_normal,
        fontName='Helvetica-Bold', fontSize=10, alignment=1
    )

    logo = Image(
        os.path.join(BASE_DIR, "Recursos", "Tronix_1.png"),
        width=80,
        height=65
    )

    header_data = [
        [
            logo,
            [
                Paragraph("<b>TRONIX TECHNOLOGY</b>", style_empresa),
                Spacer(4, 20),
                Paragraph(
                    f"Solicitud de materiales de Almacén {datos_ticket.get('almacen', 'TXT-Z01')}",
                    style_titulo
                )
            ],
            Paragraph(
                f"Folio: <font color='#FA3907'><b>{datos_ticket['folio']}</b></font>",
                style_bloque_folio
            )
        ]
    ]

    header_table = Table(header_data, colWidths=[120, 300, 120])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 20))

    info_data = [
        [
            Paragraph(
                f"Fecha de Solicitud: &nbsp;&nbsp;<u>{datos_ticket['fecha']}</u>",
                style_campo
            ),
            ""
        ],
        [
            Paragraph(
                f"Solicitante: &nbsp;&nbsp;<u>{datos_ticket['solicitante']}</u>",
                style_campo
            ),
            ""
        ],
        [
            Paragraph(
                f"Departamento: &nbsp;&nbsp;<u>{datos_ticket['departamento']}</u>",
                style_campo
            ),
            ""
        ],
        [
            Paragraph(
                f"Para utilizarse en: &nbsp;&nbsp;<u>{datos_ticket['destino']}</u>",
                style_campo
            ),
            ""
        ],
        [
            Paragraph(
                f"Acción: &nbsp;&nbsp;<u><font color='{'#1565C0' if datos_ticket['accion'].upper() == 'AÑADIR' else '#EF6C00'}'><b>{datos_ticket['accion']}</b></font></u>",
                style_campo
            )
        ]
    ]

    info_table = Table(info_data, colWidths=[380, 160])
    info_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))

    tabla_articulos = [[
        Paragraph("Cantidad", style_tabla_header),
        Paragraph("Ubicación", style_tabla_header),
        Paragraph("Descripción", style_tabla_header),
        Paragraph("Observaciones", style_tabla_header)
    ]]

    observacion_impresa = False

    for item in lista_productos:
        cod = item["codigo"]

        conteo_texto = f"{float(item['conteo']):g} {item['unidad']}"
        ub_texto = str(item["ubicacion"])
        quimica = str(item.get("quimica", "")).strip()

        desc_texto = (
            f"<b>ID:</b> {cod}<br/>"
            f"<b>Familia:</b> {item['familia']}<br/>"
            + (
                f"<b>Química:</b> {quimica}<br/>"
                if quimica.upper() != "NO_ESPECIFICADA"
                else ""
            )
            + f"{item['especif']}"
        ).replace('\n', '<br/>')

        if not observacion_impresa:
            texto_capturado = (
                datos_ticket.get('observaciones', '').strip()
                if datos_ticket.get('observaciones')
                else ""
            )

            obs_texto = (
                texto_capturado
                if texto_capturado
                else "Sin ninguna observación"
            )

            observacion_impresa = True
        else:
            obs_texto = ""

        tabla_articulos.append([
            Paragraph(conteo_texto, style_tabla_centro),
            Paragraph(ub_texto, style_tabla_centro),
            Paragraph(desc_texto, style_tabla_izq),
            Paragraph(obs_texto, style_tabla_izq)
        ])

    ultima_fila = len(tabla_articulos) - 1

    art_table = Table(
        tabla_articulos,
        colWidths=[65, 85, 230, 160]
    )
    art_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('LINEBEFORE', (1, 0), (1, -1), 0.5, colors.black),
        ('LINEBEFORE', (2, 0), (2, -1), 0.5, colors.black),
        ('LINEBEFORE', (3, 0), (3, -1), 0.5, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('SPAN', (3, 1), (3, ultima_fila)),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    story.append(art_table)
    story.append(Spacer(1, 50))

    firmas_data = [
        [Paragraph("Firma del solicitante:", style_firma)],
        [Spacer(1, 35)],
        [Paragraph(
            "________________________________________",
            style_firma
        )]
    ]

    firmas_table = Table(firmas_data, colWidths=[540])
    firmas_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    story.append(firmas_table)
    doc.build(story)

    return nombre_archivo



class SesionSistema:
    def __init__(self):
        self.id_usuario = None
        self.username = None
        self.nombre_completo = None
        self.rol = None
        self.area = None
        self.ultimo_id_notif_visto = 0
    def abrir_sesion(self, datos_usuario):
        self.id_usuario = datos_usuario["id_usuario"]
        self.username = datos_usuario["username"]
        self.nombre_completo = datos_usuario["nombre_completo"]
        self.rol = datos_usuario["rol"].upper()
        self.area = datos_usuario["area"]
        query_operaciones_pendientes = """
            INSERT INTO public.notificaciones_sistema
                (id_operacion, tipo_alerta, mensaje_corto, leida, fecha_hora)
            SELECT
                oi.id_operacion,
                'OPERACION_PENDIENTE',
                FORMAT(
                    'La operación con folio %s del usuario %s permanece como iniciada. Favor de cancelarla.',
                    oi.folio_ticket,
                    COALESCE(oi.usuario, 'SIN USUARIO')
                ),
                FALSE,
                CURRENT_TIMESTAMP
            FROM public.operaciones_inventario oi
            WHERE oi.estado = 'INICIADA'
            ON CONFLICT (id_operacion)
            WHERE tipo_alerta = 'OPERACION_PENDIENTE'
              AND id_operacion IS NOT NULL
            DO UPDATE SET
                leida = FALSE,
                fecha_hora = CURRENT_TIMESTAMP,
                mensaje_corto = EXCLUDED.mensaje_corto;
        """

        ejecutar_consulta(query_operaciones_pendientes)
    def cerrar_sesion(self):
        self.__init__()

sesion = SesionSistema()



def main(page: ft.Page):
    BASE_WIDTH = 1500
    BASE_HEIGHT = 900

    import platform
    page.title = "Inventario TRONIX"
    if platform.system() == "Windows":
        page.window.icon = os.path.join(BASE_DIR, "Recursos", "IconoTronix.ico")
    else:
        page.window.icon = os.path.join(BASE_DIR, "Recursos", "IconoTronix.png")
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
        """Retorna ('OK', '') o ('TEMPORAL', msg) o ('PERMANENTE', msg) según la hora de PostgreSQL."""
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
            retorno=True
        )
        if not res:
            return "OK", ""
        row = res[0]
        if row.get("bloqueo_permanente"):
            return "PERMANENTE", "Cuenta bloqueada por múltiples intentos fallidos. Solicite el PIN de seguridad de un administrador."
        seg = row.get("segundos_restantes")
        if seg is not None and float(seg) > 0:
            seg_int = int(float(seg)) + 1
            mins, secs = divmod(seg_int, 60)
            return "TEMPORAL", f"Cuenta bloqueada temporalmente. Intente de nuevo en {mins}m {secs:02d}s."
        return "OK", ""

    def registrar_fallo_acceso(id_usuario, nombre_usuario):
        """Incrementa intentos fallidos y aplica bloqueo de 5 min (3er fallo) o permanente (6to fallo)."""
        res = ejecutar_consulta(
            """
            UPDATE public.usuarios_sistema
            SET intentos_fallidos = intentos_fallidos + 1
            WHERE id_usuario = %s
            RETURNING intentos_fallidos;
            """,
            (id_usuario,),
            retorno=True
        )
        intentos = int(res[0]["intentos_fallidos"]) if res else 1
        if intentos == 3:
            ejecutar_consulta(
                """
                UPDATE public.usuarios_sistema
                SET bloqueado_hasta = CURRENT_TIMESTAMP + INTERVAL '5 minutes'
                WHERE id_usuario = %s;
                """,
                (id_usuario,)
            )
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (f"Bloqueo temporal (5 min): El usuario {nombre_usuario} alcanzó sus 3 primeros intentos fallidos de acceso.",)
            )
            return "TEMPORAL", "Has fallado 3 veces seguidas. Tu usuario queda bloqueado durante 5 minutos."

        elif intentos >= 6:
            ejecutar_consulta(
                """
                UPDATE public.usuarios_sistema
                SET bloqueo_permanente = TRUE,
                    bloqueado_hasta = NULL
                WHERE id_usuario = %s;
                """,
                (id_usuario,)
            )
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (f"Bloqueo de seguridad: El usuario {nombre_usuario} bloqueó su cuenta por intentos fallidos y requiere PIN de administrador.",)
            )
            return "PERMANENTE", "Has fallado 3 veces más. Tu cuenta quedó bloqueada hasta que un administrador ingrese su PIN de seguridad."
        restantes = 3 - (intentos % 3)
        return "FALLO", f"Credencial incorrecta. Intentos restantes antes del bloqueo: {restantes}."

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
            (id_usuario,)
        )

    def abrir_dialogo_desbloqueo_admin(id_usuario_bloqueado, callback_desbloqueado):
        tf_pin_admin_unlock = ft.TextField(
            label="PIN de Seguridad de Administrador",
            password=True,
            can_reveal_password=True,
            width=320,
            autofocus=True,
            prefix_icon=ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED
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
                retorno=True
            )
            admin_autorizador = next(
                (a for a in (admins or []) if verificar_hash_credencial(a["pin_admin_hash"], pin_ingresado)),
                None
            )
            if not admin_autorizador:
                txt_err_unlock.value = "PIN de seguridad de administrador incorrecto."
                tf_pin_admin_unlock.value = ""
                page.update()
                return

            res_desbloq = ejecutar_consulta(
                "SELECT nombre_completo FROM public.usuarios_sistema WHERE id_usuario = %s;",
                (id_usuario_bloqueado,),
                retorno=True
            )
            nombre_desbloqueado = res_desbloq[0]["nombre_completo"] if res_desbloq else f"ID {id_usuario_bloqueado}"

            reiniciar_intentos_acceso(id_usuario_bloqueado)
            ejecutar_consulta(
                """
                INSERT INTO public.notificaciones_sistema (tipo_alerta, mensaje_corto)
                VALUES ('INFO', %s);
                """,
                (f"Cuenta desbloqueada: Un administrador desbloqueó al usuario {nombre_desbloqueado}.",)
            )

            dlg_unlock.open = False
            page.update()
            callback_desbloqueado()

        dlg_unlock = ft.AlertDialog(
            modal=True,
            title=ft.Text("Desbloquear Cuenta de Usuario", weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_900),
            content=ft.Container(
                width=340,
                height=140,
                content=ft.Column(
                    [
                        ft.Text("Ingrese el PIN de autorización de un administrador:", size=13),
                        tf_pin_admin_unlock,
                        txt_err_unlock
                    ],
                    spacing=10
                )
            ),
            actions=[
                ft.FilledButton("Desbloquear", bgcolor=ft.Colors.GREEN_700, on_click=validar_desbloqueo),
                ft.TextButton("Cancelar", on_click=lambda _: setattr(dlg_unlock, "open", False) or page.update())
            ]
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
                        "INVENTARIO TRONIX",
                        size=100,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                        font_family="fuente_logo"
                    ),
                    ft.Container(height=20),
                    ft.Image(src="Tronix_2.png", height=260),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True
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
            width=320,
            autofocus=True,
            prefix_icon=ft.Icons.CREDIT_CARD,
            text_align=ft.TextAlign.CENTER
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
                      bgcolor=ft.Colors.BLUE_50, color=ft.Colors.BLUE_900, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)))
        )
        page.update()

    def pantalla_verificar_pin(e=None):
        page.controls.clear()
        
        if not usuario_tarjeta_cache:
            pantalla_identificacion()
            return

        pass_input = ft.TextField(
            label="PIN de Tarjeta", 
            password=True, 
            can_reveal_password=True, 
            width=280, 
            autofocus=True,
            prefix_icon=ft.Icons.LOCK_ROUNDED,
            text_align=ft.TextAlign.CENTER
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
                            bgcolor=ft.Colors.BLUE_50, 
                            color=ft.Colors.BLUE_900, 
                            shape=ft.RoundedRectangleBorder(radius=12)
                        )
                    ),
                    ft.FilledButton(
                        "Ingresar", on_click=validar_pin_hash
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER, spacing=20
            )
        )
        page.update()

    def pantalla_login_manual(e=None):
        page.controls.clear()

        user_input = ft.TextField(label="Nombre de Usuario", width=280, prefix_icon=ft.Icons.PERSON_ROUNDED)
        pass_input = ft.TextField(label="Contraseña", password=True, can_reveal_password=True, width=280, prefix_icon=ft.Icons.PASSWORD_ROUNDED)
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
                            bgcolor=ft.Colors.BLUE_50, 
                            color=ft.Colors.BLUE_900, 
                            shape=ft.RoundedRectangleBorder(radius=12)
                        )
                    ),
                    ft.FilledButton(
                        "Ingresar", 
                        on_click=validar_credenciales_web
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER, spacing=20
            )
        )
        page.update()

    def pantalla_menu(e=None):
        page.controls.clear()
        dialogo_restriccion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Acceso Denegado", weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
            content=ft.Text("Sección restringida: Solo los usuarios con rol de ADMINISTRADOR tienen acceso."),
            actions=[
                ft.TextButton("Entendido", on_click=lambda _: setattr(dialogo_restriccion, 'open', False) or page.update())
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )
        page.overlay.append(dialogo_restriccion)


        def verificar_permiso_auditoria(evt):
            if sesion.rol == "ADMINISTRADOR":
                pantalla_auditoria()
            else:
                dialogo_restriccion.open = True
                page.update()

        def verificar_permiso_notificaciones(evt):
            if sesion.rol == "ADMINISTRADOR":
                pantalla_notificaciones()
            else:
                dialogo_restriccion.open = True
                page.update()

        punto_notificacion = ft.Container(
            width=11,
            height=11,
            border_radius=6,
            border=ft.Border.all(1.5, ft.Colors.WHITE),
            visible=False,
            opacity=1.0,
            animate_opacity=ft.Animation(450, ft.AnimationCurve.EASE_IN_OUT),
            right=8,
            top=8
        )

        hay_notif_nueva = False

        if sesion.rol == "ADMINISTRADOR":
            res_notif = ejecutar_consulta(
                """
                SELECT
                    COUNT(*) AS total,
                    COALESCE(MAX(id_notificacion), 0) AS max_id
                FROM public.notificaciones_sistema
                WHERE leida = FALSE;
                """,
                retorno=True
            )
            if res_notif and len(res_notif) > 0:
                total_no_leidas = int(res_notif[0].get("total", 0))
                max_id_no_leida = int(res_notif[0].get("max_id", 0))

                if total_no_leidas > 0:
                    punto_notificacion.visible = True
                    if max_id_no_leida > sesion.ultimo_id_notif_visto:
                        punto_notificacion.bgcolor = ft.Colors.LIGHT_BLUE_400
                        hay_notif_nueva = True
                    else:
                        punto_notificacion.bgcolor = ft.Colors.LIGHT_BLUE_400

        async def titilar_punto_notificacion():
            try:
                while punto_notificacion.visible and hay_notif_nueva and punto_notificacion.page is not None:
                    punto_notificacion.opacity = 0.2 if punto_notificacion.opacity == 1.0 else 1.0
                    page.update()
                    await asyncio.sleep(0.6)
            except RuntimeError:
                pass

        boton_campana_con_indicador = ft.Stack(
            controls=[
                ft.IconButton(
                    icon=ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED,
                    icon_color=ft.Colors.BLUE_800,
                    tooltip="Muro de novedades",
                    on_click=verificar_permiso_notificaciones
                ),
                punto_notificacion
            ],
            width=42,
            height=42
        )

        page.add(
            ft.AppBar(
                leading=ft.TextButton(content=ft.Text("Salir", color=ft.Colors.BLACK, size=16), on_click=pantalla_identificacion),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Row(
                        controls=[
                            boton_campana_con_indicador,
                            ft.IconButton(
                                icon=ft.Icons.BACKUP_TABLE_OUTLINED, 
                                icon_color=ft.Colors.BLUE_800, 
                                tooltip="Auditoría del sistema", 
                                on_click=verificar_permiso_auditoria
                            ),
                            ft.Image(src="Tronix_1.png", height=50),
                            ft.Container(width=10)
                        ],
                        spacing=15
                    )
                ]
            ),
            ft.Container(
                content=ft.Text(
                    "INVENTARIO TRONIX",
                    size=60,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                ),
                padding=ft.Padding.only(top=10),
                alignment=ft.Alignment(0, 0)
            ),
            ft.Column(
                controls=[
                    ft.Text(f"¡Bienvenido, {sesion.nombre_completo}!", size=46, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Text(f"Rol: {sesion.rol}  |  Área: {sesion.area}", size=16, color=ft.Colors.GREY_700, font_family="Helvetica"),
                    ft.Container(height=40), 
                    ft.Text("¿Qué acción desea realizar el día de hoy?", size=22, weight=ft.FontWeight.W_400),
                    ft.Container(height=25), 
                    ft.Row(
                        controls=[
                            ft.FilledButton(
                                "Revisar Inventario Actual", 
                                on_click=pantalla_inventario,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor="#346294", 
                                    color=ft.Colors.WHITE,  
                                    shape=ft.RoundedRectangleBorder(radius=8)
                                )
                            ), 
                            ft.FilledButton(
                                "Añadir Producto", 
                                on_click=pantalla_add_producto,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor="#346294", 
                                    color=ft.Colors.WHITE,  
                                    shape=ft.RoundedRectangleBorder(radius=8)
                                )
                            ),
                            ft.FilledButton(
                                "Retirar Producto",
                                on_click=pantalla_ret_producto,
                                height=55,
                                width=260,
                                style=ft.ButtonStyle(
                                    bgcolor="#346294", 
                                    color=ft.Colors.WHITE,   
                                    shape=ft.RoundedRectangleBorder(radius=8)
                                )
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER, spacing=30
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True 
            )
        )
        page.update()
        if hay_notif_nueva:
            page.run_task(titilar_punto_notificacion)

    async def desvanecer_resaltado(fila):
        await asyncio.sleep(1.5)
        fila.bgcolor = None
        fila.border = None
        fila.border_radius = 0
        page.update()
        


    def pantalla_inventario(e=None):
        page.controls.clear()
        contenedor_tabla = ft.Column(expand=True)
        
        buscador_input = ft.TextField(
            label="Buscar por ID de producto", 
            width=300, 
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            hint_text="Ej. BMS-HI-16S30A-CS",
            hint_style=ft.TextStyle(color=ft.Colors.GREY_400), 
            on_submit=lambda _: actualizar_tabla_inventario()
        )

        def actualizar_tabla_inventario():
            categoria_seleccionada = dropdown_categorias.value
            texto_busqueda = buscador_input.value.strip().upper()
            query = """
                SELECT
                    v.*,
                    f.unidad,
                    q.id_quimica,
                    p.id_producto AS id_producto
                FROM public.vista_inventario_actual v
                LEFT JOIN public.familias_producto f
                    ON f.nombre_familia = v.familia
                LEFT JOIN public.quimicas_inventario q
                    ON q.nombre_quimica = v.quimica
                LEFT JOIN public.productos p
                    ON p.id_codigo = v.id
                WHERE 1=1
            """
            params = []
            
            if texto_busqueda:
                query += ' AND UPPER(id) LIKE %s'
                params.append(f"%{texto_busqueda}%")
                
            if categoria_seleccionada != "Todos":
                query += ' AND familia = %s'
                params.append(categoria_seleccionada)

            query += ' ORDER BY id ASC, quimica ASC, ubicacion ASC;'
            productos = ejecutar_consulta(query, tuple(params) if params else None, retorno=True)
            w_id, w_fam, w_tipo, w_esp, w_ub, w_stk, w_est = 250, 140, 140, 300, 120, 120, 110

            cabecera_fija = ft.Container(
                bgcolor=ft.Colors.BLUE_50,
                padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("ID Código", width=w_id, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Familia", width=w_fam, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Tipo", width=w_tipo, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Especificaciones", width=w_esp, weight=ft.FontWeight.BOLD, size=14, expand=True),
                        ft.Text("Ubicación", width=w_ub, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Stock", width=w_stk, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Estado", width=w_est, weight=ft.FontWeight.BOLD, size=14, text_align=ft.TextAlign.CENTER),
                    ]
                )
            )

            controles_renglones = []
            
            if productos and len(productos) > 0:
                for prod in productos:
                    cant_disponible_txt = str(prod.get("cantidad_disponible", "0 pza(s)"))
                    
                    texto_especif = str(prod.get("especificaciones", "")).replace(" | ", "\n")

                    lineas_especif = [
                        linea for linea in texto_especif.splitlines()
                        if not (
                            linea.strip().upper() == "QUÍMICA: NO_ESPECIFICADA"
                            or linea.strip().upper() == "QUIMICA: NO_ESPECIFICADA"
                        )
                    ]

                    texto_especif = "\n".join(lineas_especif).strip()
                    if not texto_especif:
                        texto_especif = "Sin especificaciones"

                    v_estado = str(prod.get("estado", "NORMAL")).upper()
                    color_tag = ft.Colors.GREEN_700
                    if v_estado == "CRÍTICO":
                        color_tag = ft.Colors.RED_700
                    elif v_estado == "ALERTA":
                        color_tag = ft.Colors.AMBER_800
                    elif v_estado == "EXCLUIDO":
                        color_tag = ft.Colors.PURPLE_700

                    fila_datos = ft.Container(
                        padding=ft.Padding(left=15, right=15, top=10, bottom=10),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(str(prod.get("id", "")), width=w_id, weight=ft.FontWeight.W_500),
                                ft.Text(str(prod.get("familia", "")), width=w_fam),
                                ft.Text(str(prod.get("tipo", "") if prod.get("tipo") else ""), width=w_tipo),
                                ft.Text(texto_especif, max_lines=None, expand=True, size=13), 
                                ft.Text(str(prod.get("ubicacion", "SIN ASIGNAR")), width=w_ub),
                                ft.Text(
                                    cant_disponible_txt,
                                    width=w_stk,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.BLUE_900
                                ),
                                ft.Container(
                                    content=ft.Text(v_estado, size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                                    bgcolor=color_tag,
                                    padding=ft.Padding.only(left=8, right=8, top=4, bottom=4),
                                    border_radius=4,
                                    width=w_est,
                                    alignment=ft.Alignment(0, 0)
                                )
                            ]
                        )
                    )
                    controles_renglones.append(fila_datos)
                    controles_renglones.append(ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_300))
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text("No se encontraron registros activos en el almacén.", size=15, color=ft.Colors.GREY_600), 
                        padding=30,
                        alignment=ft.Alignment(0, 0)
                    )
                )

            contenedor_tabla.controls.clear()
            contenedor_tabla.controls.extend([
                cabecera_fija,
                ft.Container(height=5),
                ft.ListView(controls=controles_renglones, expand=True, spacing=5) 
            ])
            page.update()

        def al_cambiar_categoria(evt):
            buscador_input.value = ""
            actualizar_tabla_inventario()

        query_familias = "SELECT nombre_familia FROM public.familias_producto WHERE activo = TRUE ORDER BY nombre_familia ASC;"
        res_familias = ejecutar_consulta(query_familias, retorno=True)
        
        opciones_dropdown = [ft.dropdown.Option("Todos")]
        if res_familias:
            for fam in res_familias:
                opciones_dropdown.append(ft.dropdown.Option(str(fam.get("nombre_familia", ""))))

        dropdown_categorias = ft.Dropdown(
            value="Todos",
            label="Filtrar por Familia",
            width=240,
            options=opciones_dropdown,
            on_select=al_cambiar_categoria  
        )

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=pantalla_menu),
                title=ft.Text("REVISAR INVENTARIO", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Row([
                        ft.Image(src="Tronix_1.png", height=50),
                        ft.Container(width=15) 
                    ])
                ]
            ),

            ft.Row(
                controls=[
                    dropdown_categorias,
                    buscador_input,
                    ft.Button(
                        "Ver Historial", icon=ft.Icons.HISTORY_ROUNDED, on_click=lambda _: pantalla_historial(),
                        bgcolor=ft.Colors.BLUE_50, color=ft.Colors.BLUE_800, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))
                    ),
                    ft.Button(
                        "Ver Alertas", 
                        icon=ft.Icons.WARNING_AMBER_ROUNDED, on_click=lambda _: pantalla_alertas(),
                        bgcolor=ft.Colors.BLUE_50, color=ft.Colors.ORANGE_800, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=20
            ),
            ft.Divider(),
            contenedor_tabla
        )
        actualizar_tabla_inventario()
        page.update()


    def pantalla_historial(
        e=None,
        viene_de_notif=False,
        id_operacion_objetivo=None
    ):
        page.controls.clear()
        contenedor_tabla_historial = ft.Column(expand=True)
        lista_historial_ref = ft.Ref[ft.ListView]()
       
        buscador_historial = ft.TextField(
            label=ft.Text("Buscar por ID, Usuario o Fecha (AAAA-MM-DD)", size=13), 
            width=380, 
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            hint_text="Ej. 2026-10-21",
            hint_style=ft.TextStyle(color=ft.Colors.GREY_400), 
            on_submit=lambda _: actualizar_tabla_historial()
        )

        def abrir_pdf_ticket(evt, reg_ticket):
            id_numerico = int(reg_ticket) if str(reg_ticket).isdigit() else 1
            id_con_ceros = f"{id_numerico:05d}"
            
            ruta_pdf = os.path.join(BASE_DIR, "Solicitudes", f"Solicitud_{id_con_ceros}.pdf")
            
            if os.path.exists(ruta_pdf):
                if hasattr(os, 'startfile'):
                    os.startfile(ruta_pdf)
                else:
                    subprocess.run(["xdg-open", ruta_pdf], check=True)
            else:
                dialogo_error_pdf = ft.AlertDialog(
                    title=ft.Text("Documento no encontrado", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD),
                    content=ft.Text(f"El archivo físico no se encuentra en la ruta unificada: {ruta_pdf}"),
                    actions=[ft.TextButton("Entendido", on_click=lambda _: setattr(dialogo_error_pdf, 'open', False) or page.update())]
                )
                page.dialog = dialogo_error_pdf
                dialogo_error_pdf.open = True
                page.update()




        def actualizar_tabla_historial():
            tipo_movimiento = dropdown_filtro_mov.value
            producto_seleccionado = dropdown_filtro_prod.value
            texto_busqueda = buscador_historial.value.strip().upper()
            query = 'SELECT * FROM public.vista_movimientos_historial WHERE 1=1'
            params = []
            
            if texto_busqueda:
                query += ' AND (UPPER(id) LIKE %s OR UPPER(usuario) LIKE %s OR CAST(fecha AS TEXT) LIKE %s)'
                params.extend([f"%{texto_busqueda}%", f"%{texto_busqueda}%", f"%{texto_busqueda}%"])
            if tipo_movimiento != "Todos":
                query += ' AND UPPER(accion) = %s'
                params.append(tipo_movimiento.upper())
            if producto_seleccionado != "Todos":
                query += ' AND familia = %s'
                params.append(producto_seleccionado)
                
            query += ' ORDER BY fecha DESC, hora DESC, ticket DESC;'
            movimientos = ejecutar_consulta(
                query,
                tuple(params) if params else None,
                retorno=True
            )

            controles_renglones = []
            filas_lote_objetivo = []
            scroll_programado = False
            
            w_id, w_fam, w_tipo, w_esp, w_acc, w_cant, w_user, w_fec, w_hr, w_pdf = 180, 130, 110, 240, 100, 110, 130, 110, 90, 80

            if movimientos and len(movimientos) > 0:
                for mov in movimientos:
                    v_id = str(mov.get("id", ""))
                    v_fam = str(mov.get("familia", ""))
                    v_tipo = str(mov.get("tipo", ""))
                    v_acc = str(mov.get("accion", "AÑADIR")).upper()
                    v_cant = float(mov.get("cantidad", 0.00))
                    v_user = str(mov.get("usuario", ""))
                    v_ticket = str(mov.get("ticket", "00000000"))
                    f_obj = mov.get('fecha')
                    h_obj = mov.get('hora')
                    f_str = f_obj.strftime("%Y-%m-%d") if hasattr(f_obj, 'strftime') else str(f_obj)
                    h_str = h_obj.strftime("%H:%M:%S") if hasattr(h_obj, 'strftime') else str(h_obj)
                    texto_especif = str(mov.get("especificaciones", "")).replace(" | ", "\n")

                    lineas_especif = [
                        linea for linea in texto_especif.splitlines()
                        if not (
                            linea.strip().upper() == "QUÍMICA: NO_ESPECIFICADA"
                            or linea.strip().upper() == "QUIMICA: NO_ESPECIFICADA"
                        )
                    ]

                    texto_especif = "\n".join(lineas_especif).strip()
                    texto_especif += f"\nUbicación: {mov.get('ubicacion', 'SIN ASIGNAR')}"

                    if not texto_especif.strip():
                        texto_especif = "Sin especificaciones"

                    texto_cant = f"{v_cant:g} {mov.get('unidad', 'pza(s)')}"

                    estado_operacion = str(
                        mov.get("estado_operacion", "CONFIRMADA")
                    ).upper()

                    id_operacion_mov = mov.get("id_operacion")


                    es_objetivo_lote = (
                        id_operacion_objetivo is not None
                        and str(id_operacion_mov) == str(id_operacion_objetivo)
                    )

                    es_primer_objetivo = es_objetivo_lote and not scroll_programado

                    if es_objetivo_lote:
                        scroll_programado = True

                    fila_historial = ft.Container(
                        key=(
                            ft.ScrollKey("objetivo_lote_historial")
                            if es_primer_objetivo
                            else None
                        ),
                        bgcolor=(
                            ft.Colors.BLUE_50
                            if es_objetivo_lote
                            else (
                                ft.Colors.ORANGE_50
                                if estado_operacion == "CANCELADA"
                                else None
                            )
                        ),
                        border_radius=2 if es_objetivo_lote else 0,
                        animate=ft.Animation(
                            1000,
                            ft.AnimationCurve.EASE_IN_OUT
                        ),
                        padding=ft.Padding(left=10, right=10, top=8, bottom=8),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(v_id, width=w_id, weight=ft.FontWeight.W_500),
                                ft.Text(v_fam, width=w_fam),
                                ft.Text(v_tipo if v_tipo else "", width=w_tipo),
                                ft.Text(texto_especif, width=w_esp, max_lines=None, expand=True, size=13), 
                                ft.Text(v_acc, width=w_acc, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_700 if v_acc == "AÑADIR" else ft.Colors.RED_700),
                                ft.Text(texto_cant, width=w_cant, weight=ft.FontWeight.W_500),
                                ft.Text(v_user, width=w_user),
                                ft.Text(f_str, width=w_fec),
                                ft.Text(h_str[:5], width=w_hr),
                                (
                                    ft.IconButton(
                                        icon=ft.Icons.PICTURE_AS_PDF_ROUNDED,
                                        icon_color=ft.Colors.RED_700,
                                        width=w_pdf,
                                        tooltip=f"Ver Solicitud #{v_ticket}",
                                        on_click=lambda e, t=str(mov.get("ticket", "00000000")): abrir_pdf_ticket(e, t)
                                    )
                                    if estado_operacion == "CONFIRMADA"
                                    else ft.Container(width=w_pdf)
                                )
                            ]
                        )
                    )
                    controles_renglones.append(fila_historial)

                    if es_objetivo_lote:
                        filas_lote_objetivo.append(fila_historial)

                    controles_renglones.append(
                        ft.Divider(
                            height=1,
                            thickness=1,
                            color=ft.Colors.GREY_300
                        )
                    )
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text("No se registran movimientos bajo este filtro.", size=15, color=ft.Colors.GREY_600), 
                        padding=30,
                        alignment=ft.Alignment(0, 0)
                    )
                )

            cabecera_fija_hist = ft.Container(
                bgcolor=ft.Colors.BLUE_50, padding=ft.Padding(left=10, right=10, top=12, bottom=12), border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("ID Código", width=w_id, weight=ft.FontWeight.BOLD), 
                        ft.Text("Familia", width=w_fam, weight=ft.FontWeight.BOLD),
                        ft.Text("Tipo", width=w_tipo, weight=ft.FontWeight.BOLD), 
                        ft.Text("Especificaciones", width=w_esp, weight=ft.FontWeight.BOLD, expand=True),
                        ft.Text("Acción", width=w_acc, weight=ft.FontWeight.BOLD), 
                        ft.Text("Cantidad", width=w_cant, weight=ft.FontWeight.BOLD),
                        ft.Text("Usuario", width=w_user, weight=ft.FontWeight.BOLD), 
                        ft.Text("Fecha", width=w_fec, weight=ft.FontWeight.BOLD),
                        ft.Text("Hora", width=w_hr, weight=ft.FontWeight.BOLD), 
                        ft.Text("Recibo", width=w_pdf, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
                    ]
                )
            )
            contenedor_tabla_historial.controls.clear()

            contenedor_tabla_historial.controls.extend([
                cabecera_fija_hist,
                ft.Container(height=5),
                ft.ListView(
                    ref=lista_historial_ref,
                    controls=controles_renglones,
                    expand=True,
                    spacing=5,
                    build_controls_on_demand=False,
                    cache_extent=3000
                )
            ])

            page.update()

            if filas_lote_objetivo:

                async def desplazar_a_lote():
                    lista = lista_historial_ref.current

                    if lista is not None:
                        await lista.scroll_to(
                            scroll_key="objetivo_lote_historial",
                            duration=500,
                            curve=ft.AnimationCurve.EASE_IN_OUT
                        )

                page.run_task(desplazar_a_lote)

                for fila in filas_lote_objetivo:
                    page.run_task(desvanecer_resaltado, fila)

        def al_cambiar_filtros_historial(evt):
            buscador_historial.value = ""
            actualizar_tabla_historial()

        dropdown_filtro_mov = ft.Dropdown(
            value="Todos", label="Filtrar por Acción", width=180,
            options=[ft.dropdown.Option("Todos"), ft.dropdown.Option("Añadir"), ft.dropdown.Option("Retirar")],
            on_select=al_cambiar_filtros_historial
        )

        query_cats = "SELECT nombre_familia FROM public.familias_producto WHERE activo = TRUE ORDER BY nombre_familia ASC;"
        res_cats = ejecutar_consulta(query_cats, retorno=True)
        opciones_prod = [ft.dropdown.Option("Todos")]
        if res_cats:
            for c in res_cats: 
                opciones_prod.append(ft.dropdown.Option(str(c.get("nombre_familia", ""))))

        dropdown_filtro_prod = ft.Dropdown(
            value="Todos", label="Filtrar por Familia", width=220,
            options=opciones_prod, on_select=al_cambiar_filtros_historial
        )

        def regresar_historial(evt):
            if viene_de_notif:
                pantalla_notificaciones()
            else:
                pantalla_inventario()
            page.update()

        def regresar_historial(evt):
            if viene_de_notif:
                pantalla_notificaciones()
            else:
                pantalla_inventario()      
            page.update()

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=regresar_historial),
                title=ft.Text("HISTORIAL DE MOVIMIENTOS", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[ft.Container(content=ft.Image(src="Tronix_1.png", height=50), padding=ft.Padding.only(right=15))]
            ),
            ft.Row(
                controls=[dropdown_filtro_mov, dropdown_filtro_prod, buscador_historial],
                alignment=ft.MainAxisAlignment.CENTER, 
                spacing=20
            ),
            ft.Divider(),
            contenedor_tabla_historial
        )

        actualizar_tabla_historial()
        page.update()


    def pantalla_alertas(
        e=None,
        viene_de_notif=False,
        id_producto_objetivo=None,
        id_quimica_objetivo=None,
        id_notificacion_objetivo=None
    ):

        inicio_medicion_alertas = time.perf_counter()
        page.controls.clear()
        
        contenedor_tabla_alertas = ft.Column(expand=True)
        lista_alertas_ref = ft.Ref[ft.ListView]()
        
        buscador_alertas = ft.TextField(
            label="Buscar por ID de producto", 
            width=300, 
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            hint_text="Ej. BMS-HI-16S30A-CS",
            hint_style=ft.TextStyle(color=ft.Colors.GREY_400), 
            on_submit=lambda _: actualizar_tabla_alertas()
        )

        quimica_objetivo = None

        if id_quimica_objetivo is not None:
            resultado_quimica = ejecutar_consulta(
                """
                SELECT nombre_quimica
                FROM public.quimicas_inventario
                WHERE id_quimica = %s;
                """,
                (id_quimica_objetivo,),
                retorno=True
            )

            if resultado_quimica:
                quimica_objetivo = resultado_quimica[0].get("nombre_quimica")


        def actualizar_tabla_alertas():

            texto_busqueda = buscador_alertas.value.strip().upper()

            query = """
                SELECT
                    v.*,
                    f.unidad,
                    q.id_quimica,
                    p.id_producto AS id_producto
                FROM public.vista_alertas_stock v
                LEFT JOIN public.familias_producto f
                    ON f.nombre_familia = v.familia
                LEFT JOIN public.quimicas_inventario q
                    ON q.nombre_quimica = v.quimica
                LEFT JOIN public.productos p
                    ON p.id_codigo = v.id
                WHERE 1=1
            """
            params = []
            
            if texto_busqueda:
                query += ' AND UPPER(id) LIKE %s'
                params.append(f"%{texto_busqueda}%")

            query += ' ORDER BY estado ASC, id ASC;'
            alertas = ejecutar_consulta(query, tuple(params) if params else None, retorno=True)

            w_id, w_fam, w_tipo, w_esp, w_ub, w_stk, w_est = 250, 140, 140, 400, 120, 120, 110

            cabecera_fija_alertas = ft.Container(
                bgcolor=ft.Colors.BLUE_50,
                padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("ID Código", width=w_id, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Familia", width=w_fam, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Tipo", width=w_tipo, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Especificaciones", width=w_esp, weight=ft.FontWeight.BOLD, size=14, expand=True),
                        ft.Text("Ubicación", width=w_ub, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Stock", width=w_stk, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Estado", width=w_est, weight=ft.FontWeight.BOLD, size=14, text_align=ft.TextAlign.CENTER),
                    ]
                )
            )

            controles_renglones = []

            mediciones_alertas = {
                "alturas": {},
                "indice_objetivo": None,
                "scroll_realizado": False
            }

            async def desplazar_a_alerta(offset):
                lista = lista_alertas_ref.current

                if lista is not None:
                    await lista.scroll_to(
                        offset=offset,
                        duration=500,
                        curve=ft.AnimationCurve.EASE_IN_OUT
                    )

            def registrar_altura_fila(e, indice_fila):
                mediciones_alertas["alturas"][indice_fila] = e.height

                indice_objetivo = mediciones_alertas["indice_objetivo"]

                if indice_objetivo is None:
                    return

                if mediciones_alertas["scroll_realizado"]:
                    return

                if not all(
                    i in mediciones_alertas["alturas"]
                    for i in range(indice_objetivo)
                ):
                    return

                altura_filas = sum(
                    mediciones_alertas["alturas"][i]
                    for i in range(indice_objetivo)
                )

                altura_divisores = indice_objetivo * 1
                espacio_lista = (indice_objetivo * 2) * 5

                offset = altura_filas + altura_divisores + espacio_lista

                mediciones_alertas["scroll_realizado"] = True

                page.run_task(desplazar_a_alerta, offset)
            
            if alertas and len(alertas) > 0:
                for alerte in alertas:
                    es_objetivo = (
                        viene_de_notif
                        and id_producto_objetivo is not None
                        and id_quimica_objetivo is not None
                        and str(alerte.get("id_producto")) == str(id_producto_objetivo)
                        and str(alerte.get("id_quimica")) == str(id_quimica_objetivo)
                    )
                    cant_disponible = float(alerte.get("cantidad", 0.00))
                    v_unidad_alerta = "m" if str(alerte.get("unidad", "")).upper() == "METRO" else "pza(s)"
                    texto_especif = str(alerte.get("especificaciones", "")).replace(" | ", "\n")
                    lineas_especif = [
                        linea for linea in texto_especif.splitlines()
                        if not (
                            linea.strip().upper() == "QUÍMICA: NO_ESPECIFICADA"
                            or linea.strip().upper() == "QUIMICA: NO_ESPECIFICADA"
                        )
                    ]
                    texto_especif = "\n".join(lineas_especif).strip()
                    if not texto_especif:
                        texto_especif = "Sin especificaciones"
                    v_estado = str(alerte.get("estado", "ALERTA")).upper()
                    color_tag = ft.Colors.RED_700 if v_estado == "CRÍTICO" else ft.Colors.AMBER_800

                    numero_fila = len(controles_renglones) // 2

                    if es_objetivo:
                        mediciones_alertas["indice_objetivo"] = numero_fila

                    fila_datos = ft.Container(
                        on_size_change=lambda e, indice=numero_fila: registrar_altura_fila(e, indice),
                        key=ft.ScrollKey("objetivo_alertas") if es_objetivo else None,
                        bgcolor=ft.Colors.BLUE_50 if es_objetivo else None,
                        border_radius=2 if es_objetivo else 0,
                        animate=ft.Animation(1000, ft.AnimationCurve.EASE_IN_OUT),
                        padding=ft.Padding(left=15, right=15, top=10, bottom=10),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(str(alerte.get("id", "")), width=w_id, weight=ft.FontWeight.W_500),
                                ft.Text(str(alerte.get("familia", "")), width=w_fam),
                                ft.Text(str(alerte.get("tipo", "") if alerte.get("tipo") else ""), width=w_tipo),
                                ft.Text(texto_especif, max_lines=None, expand=True, size=13), 
                                ft.Text(str(alerte.get("ubicacion", "SIN ASIGNAR")), width=w_ub),
                                ft.Text(
                                    f"{cant_disponible:g} {v_unidad_alerta}", 
                                    width=w_stk,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.RED_900
                                ),
                                ft.Container(
                                    content=ft.Text(v_estado, size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                                    bgcolor=color_tag,
                                    padding=ft.Padding.only(left=8, right=8, top=4, bottom=4),
                                    border_radius=4,
                                    width=w_est,
                                    alignment=ft.Alignment(0, 0)
                                )
                            ]
                        )
                    )

                    controles_renglones.append(fila_datos)
                    if es_objetivo:
                        page.run_task(
                            desvanecer_resaltado,
                            fila_datos
                        )
                    controles_renglones.append(ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_300))
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text("Almacén seguro: No hay productos en desabasto o alerta mínima.", size=15, color=ft.Colors.GREY_600), 
                        padding=40,
                        alignment=ft.Alignment(0, 0)
                    )
                )

            contenedor_tabla_alertas.controls.clear()
            contenedor_tabla_alertas.controls.extend([
                cabecera_fija_alertas,
                ft.Container(height=5),
                ft.ListView(
                    ref=lista_alertas_ref,
                    controls=controles_renglones,
                    expand=True,
                    spacing=5,
                    build_controls_on_demand=False,
                    cache_extent=3000
                )
            ])
            page.update()


        def regresar_alertas(evt):
            if viene_de_notif:
                pantalla_notificaciones() 
            else:
                pantalla_inventario()   
            page.update()

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=regresar_alertas),
                title=ft.Text("ALERTAS DE BAJO STOCK", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[ft.Container(content=ft.Image(src="Tronix_1.png", height=50), padding=ft.Padding.only(right=15))]
            ),
            ft.Row(
                controls=[buscador_alertas],
                alignment=ft.MainAxisAlignment.CENTER
            ),
            ft.Divider(),
            contenedor_tabla_alertas
        )
        actualizar_tabla_alertas()
        page.update()


    def pantalla_add_producto(e=None):
        page.controls.clear()
        lote_temporal_escaneo = {}

        dialogo_formulario = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formulario de Captura"),
            content=ft.Text("Cargando campos técnicos...")
        )
        
        dialogo_confirmacion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmación de Operación"),
            content=ft.Text("Procesando solicitud...")
        )
        
        def cerrar_dialogo_simple(evt):
            dialogo_formulario.open = False
            dialogo_confirmacion.open = False
            page.update()
            page.run_task(input_codigo.focus)

        usuario_txt = ft.Text(f"Usuario: {sesion.nombre_completo}", size=16, weight=ft.FontWeight.W_500)
        
        dropdown_filtro_rejilla = ft.Dropdown(
            value="Todos", label="Categoría de Producto", width=220,
            options=[ft.dropdown.Option("Todos")],
            on_select=lambda _: renderizar_rejilla_operativa()
        )

        input_codigo = ft.TextField(
            label="Escanear o digitar ID", width=380, autofocus=True,
            prefix_icon=ft.Icons.BARCODE_READER, text_align=ft.TextAlign.LEFT
        )
        input_cantidad = ft.TextField(label="Cantidad", value="1", width=100, text_align=ft.TextAlign.CENTER)
        
        input_destino_uso = ft.TextField(label="Para utilizarse en:", width=340, prefix_icon=ft.Icons.SETTINGS, hint_text="Razón o proyecto de destino")
        input_observaciones = ft.TextField(label="Observaciones generales:", width=340, multiline=True, min_lines=2, max_lines=3, prefix_icon=ft.Icons.COMMENT, hint_text="De los productos o del movimiento")

        alerta_error_add = ft.Text("", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.BOLD)
        panel_tabla_add = ft.Column(expand=True)
        lista_add_ref = ft.Ref[ft.ListView]()
        

        input_cantidad.on_submit = lambda _: page.run_task(input_codigo.focus)
        input_codigo.on_submit = lambda _: registrar_escaneo_producto()

        res_q_db = ejecutar_consulta("SELECT nombre_quimica FROM public.quimicas_inventario WHERE activo=True ORDER BY nombre_quimica ASC;", retorno=True)
        res_u_db = ejecutar_consulta("SELECT nombre_ubicacion FROM public.ubicaciones_inventario WHERE activo=True ORDER BY nombre_ubicacion ASC;", retorno=True)

        dropdown_edit_q = ft.Dropdown(
            label="Química de las Celdas", width=340,
            options=[ft.dropdown.Option(str(q["nombre_quimica"])) for q in res_q_db] + [ft.dropdown.Option("OTRA")]
        )
        dropdown_edit_u = ft.Dropdown(
            label="Ubicación Física en Almacén", width=340,
            options=[ft.dropdown.Option(str(u["nombre_ubicacion"])) for u in res_u_db] + [ft.dropdown.Option("OTRA")]
        )
        input_edit_cantidad = ft.TextField(
            label="Cantidad",
            width=340,
            text_align=ft.TextAlign.CENTER
        )

        mensaje_error_cantidad = ft.Text(
            "",
            color=ft.Colors.RED_700,
            size=12
        )
        
        def abrir_dialogo_editar(codigo_clave):
            item = lote_temporal_escaneo[codigo_clave]
            v_fam_nombre = item["familia"]
            query_validador_q = """
                SELECT 1 
                FROM public.familia_caracteristicas fc
                JOIN public.familias_producto f ON f.id_familia = fc.id_familia
                JOIN public.caracteristicas_producto c ON c.id_caracteristica = fc.id_caracteristica
                WHERE f.nombre_familia = %s 
                  AND c.codigo_caracteristica = 'QUIMICA'
                  AND fc.activo = TRUE 
                  AND f.activo = TRUE 
                  AND c.activo = TRUE 
                LIMIT 1;
            """
            res_regla_q = ejecutar_consulta(query_validador_q, (v_fam_nombre,), retorno=True)

            if res_regla_q and len(res_regla_q) > 0:
                dropdown_edit_q.value = item["quimica"]
                dropdown_edit_q.disabled = False  
            else:
                dropdown_edit_q.value = "NO_ESPECIFICADA" 
                dropdown_edit_q.disabled = True   
            
            dropdown_edit_u.value = item["ubicacion"]
            input_edit_cantidad.value = f"{item['conteo']:g}"
            input_edit_cantidad.error_text = None
            
            def guardar_cambios_item(_):
                try:
                    v_nueva_cant = float(input_edit_cantidad.value.strip())

                    if v_nueva_cant <= 0:
                        mensaje_error_cantidad.value = "La cantidad debe ser mayor a 0"
                        dialogo_formulario.update()
                        return

                    if item.get("unidad") == "pza(s)" and not v_nueva_cant.is_integer():
                        mensaje_error_cantidad.value = f"El producto '{item['familia']}' no permite decimales."
                        dialogo_formulario.update()
                        return

                except (ValueError, AttributeError):
                    mensaje_error_cantidad.value = "Ingrese una cantidad numérica válida."
                    dialogo_formulario.update()
                    return

                v_error_edicion = None
                
                codigo_real = item["codigo"]
                nueva_quimica = dropdown_edit_q.value
                nueva_ubicacion = dropdown_edit_u.value

                if nueva_quimica == "OTRA":
                    v_error_edicion = "QUIMICA"
                    alerta_error_add.value = (
                        f"El registro {codigo_real} debe tener una química válida. "
                        "Alerta enviada al administrador para su registro."
                    )
                    ejecutar_consulta(
                        """
                        INSERT INTO public.notificaciones_sistema
                            (tipo_alerta, mensaje_corto)
                        VALUES ('DESCONOCIDO', %s);
                        """,
                        (
                            f"Registro de química pendiente: Debe registrarse "
                            f"antes de dar de alta el ID {codigo_real}.",
                        )
                    )

                elif nueva_ubicacion == "OTRA":
                    v_error_edicion = "UBICACION"
                    alerta_error_add.value = (
                        f"El registro {codigo_real} debe tener una ubicación válida. "
                        "Alerta enviada al administrador para su registro."
                    )
                    ejecutar_consulta(
                        """
                        INSERT INTO public.notificaciones_sistema
                            (tipo_alerta, mensaje_corto)
                        VALUES ('DESCONOCIDO', %s);
                        """,
                        (
                            f"Registro de ubicación pendiente: Debe registrarse "
                            f"antes de dar de alta el ID {codigo_real}.",
                        )
                    )

                nueva_cant = (
                    int(v_nueva_cant)
                    if item.get("unidad") == "pza(s)"
                    else v_nueva_cant
                )

                clave_duplicada = next(
                    (
                        clave
                        for clave, otro_item in lote_temporal_escaneo.items()
                        if clave != codigo_clave
                        and otro_item["codigo"] == codigo_real
                        and otro_item["quimica"] == nueva_quimica
                        and otro_item["ubicacion"] == nueva_ubicacion
                    ),
                    None
                )

                if clave_duplicada is not None:
                    item_existente = lote_temporal_escaneo[clave_duplicada]

                    item_existente["conteo"] += nueva_cant

                    if v_error_edicion is not None:
                        item_existente["error_tipo"] = v_error_edicion

                    del lote_temporal_escaneo[codigo_clave]

                else:
                    item["quimica"] = nueva_quimica
                    item["ubicacion"] = nueva_ubicacion
                    item["conteo"] = nueva_cant
                    item["error_tipo"] = v_error_edicion
                
                dialogo_formulario.open = False
                renderizar_rejilla_operativa() 
                page.update()
                page.run_task(input_codigo.focus)

            dialogo_formulario.title = ft.Text("Modificar especificaciones del registro", weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_900)
            dialogo_formulario.content = ft.Container(
                width=360, height=240, 
                content=ft.Column(
                    [
                        dropdown_edit_q,
                        dropdown_edit_u,
                        input_edit_cantidad,
                        mensaje_error_cantidad
                    ],
                    spacing=12
                )
            )
            dialogo_formulario.actions = [
                ft.TextButton("Guardar", on_click=guardar_cambios_item), 
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple)
            ]
            page.show_dialog(dialogo_formulario)

        def abrir_dialogo_eliminar(codigo_clave):
            item = lote_temporal_escaneo[codigo_clave]
            codigo_producto = item["codigo"]

            def ejecutar_borrado_ram(_):
                if codigo_clave in lote_temporal_escaneo:
                    del lote_temporal_escaneo[codigo_clave]
                dialogo_confirmacion.open = False
                renderizar_rejilla_operativa()
                page.run_task(input_codigo.focus)

            dialogo_confirmacion.title = ft.Text("¿Seguro que desea eliminar este registro?", weight=ft.FontWeight.BOLD)
            dialogo_confirmacion.content = ft.Text(f"El artículo '{codigo_producto}' se removerá por completo del lote actual de ingreso.")
            dialogo_confirmacion.actions = [
                ft.TextButton("Eliminar registro", on_click=ejecutar_borrado_ram, style=ft.ButtonStyle(bgcolor=ft.Colors.RED_100, color=ft.Colors.RED_900)),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple)
            ]
            page.show_dialog(dialogo_confirmacion)

        def lanzar_alerta_cancelacion():
            dialogo_confirmacion.title = ft.Text("¿Seguro que desea regresar a la ventana anterior?", weight=ft.FontWeight.BOLD)
            dialogo_confirmacion.content = ft.Text("Al volver al menú central se perderán los códigos escaneados en esta sesión.")
            dialogo_confirmacion.actions = [
                ft.TextButton("Salir al menú", on_click=lambda _: setattr(dialogo_confirmacion, 'open', False) or pantalla_menu(),),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple)
            ]
            page.show_dialog(dialogo_confirmacion)



        def registrar_escaneo_producto():
            alerta_error_add.value = ""
            v_codigo = input_codigo.value.strip().upper()
            v_cantidad_str = input_cantidad.value.strip()

            if not v_codigo:
                return

            try:
                v_cantidad = float(v_cantidad_str)
                if v_cantidad <= 0:
                    raise ValueError
            except ValueError:
                alerta_error_add.value = "Ingrese una cantidad superior a 0."
                page.update()
                page.run_task(input_codigo.focus)
                return

            v_cantidad = float(v_cantidad_str)

            res_parser = ejecutar_consulta(
                """
                SELECT posicion, tipo_resultado, valor_interpretado,
                    valor_original, codigo_caracteristica
                FROM public.interpretar_id_producto_con_calculos(%s);
                """,
                (v_codigo,),
                retorno=True
            )

            def generar_clave_linea():
                numero = 1
                while f"linea_{numero}" in lote_temporal_escaneo:
                    numero += 1
                return f"linea_{numero}"

            def buscar_linea_existente(quimica, ubicacion):
                for clave, item in lote_temporal_escaneo.items():
                    if (
                        item.get("codigo") == v_codigo
                        and item.get("quimica") == quimica
                        and item.get("ubicacion") == ubicacion
                    ):
                        return clave
                return None

            if not res_parser or len(res_parser) == 0:
                v_error_tipo = "FAMILIA"

                alerta_error_add.value = (
                    f"El registro {v_codigo} no tiene una familia válida. "
                    "Alerta enviada al administrador para su registro."
                )

                msg_muro = (
                    f"Registro de familia pendiente: Debe registrarse "
                    f"antes de dar de alta el ID {v_codigo}."
                )

                ejecutar_consulta(
                    """
                    INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                    VALUES ('DESCONOCIDO', %s);
                    """,
                    (msg_muro,)
                )

                def_q = "NO_ESPECIFICADA"
                def_u = "X-01-A"

                clave_existente = buscar_linea_existente(def_q, def_u)

                if clave_existente:
                    lote_temporal_escaneo[clave_existente]["conteo"] += v_cantidad
                    clave_destino = clave_existente
                else:
                    clave_nueva = generar_clave_linea()
                    clave_destino = clave_nueva

                    lote_temporal_escaneo[clave_nueva] = {
                        "codigo": v_codigo,
                        "familia": "Familia No Registrada",
                        "especif": "Producto de Catálogo Nuevo",
                        "quimica": def_q,
                        "ubicacion": def_u,
                        "conteo": v_cantidad,
                        "stock_actual": 0.0,
                        "unidad": "pza(s)",
                        "error_tipo": v_error_tipo
                    }

                renderizar_rejilla_operativa(clave_scroll=clave_destino)
                input_codigo.value = ""
                page.update()
                page.run_task(input_codigo.focus)
                return

            v_familia = next(
                (
                    r["valor_interpretado"]
                    for r in res_parser
                    if r["posicion"] == 1
                ),
                "Desconocido"
            )

            v_caract_no_relacionadas = [
                r for r in res_parser
                if str(r.get("tipo_resultado", "")).upper()
                == "CARACTERISTICA_NO_RELACIONADA"
            ]

            especif_reales = []

            for r in res_parser:
                if (
                    r["tipo_resultado"] not in ["PRODUCTO", "DESCONOCIDO"]
                    and r["valor_interpretado"]
                ):
                    if str(r["tipo_resultado"]).upper() == "CARACTERISTICA_NO_RELACIONADA":
                        tag_comercial = (
                            f"No permitida "
                            f"({r.get('codigo_caracteristica', 'SIN CÓDIGO')})"
                        )
                    else:
                        tag_comercial = str(
                            r["tipo_resultado"]
                        ).strip().capitalize()

                    especif_reales.append(
                        f"{tag_comercial}: {r['valor_interpretado']}"
                    )

            texto_especif = (
                "\n".join(especif_reales)
                if especif_reales
                else "Producto de Catálogo Nuevo"
            )

            res_existente = ejecutar_consulta(
                """
                SELECT i.quimica, i.ubicacion, i.cantidad_disponible
                FROM public.inventario i
                JOIN public.productos p
                    ON p.id_producto = i.id_producto
                WHERE p.id_codigo = %s
                ORDER BY i.ubicacion ASC, i.quimica ASC
                LIMIT 1;
                """,
                (v_codigo,),
                retorno=True
            )

            if res_existente and len(res_existente) > 0:
                def_q = str(res_existente[0]["quimica"]).strip()
                def_u = str(res_existente[0]["ubicacion"]).strip()
                def_stock = float(res_existente[0]["cantidad_disponible"])
            else:
                def_q = "NO_ESPECIFICADA"
                def_u = "X-01-A"
                def_stock = 0.0

            query_unidad = """
                SELECT unidad
                FROM public.familias_producto
                WHERE nombre_familia = %s
                AND activo = TRUE
                LIMIT 1;
            """

            res_u_medida = ejecutar_consulta(
                query_unidad,
                (v_familia,),
                retorno=True
            )

            if (
                res_u_medida
                and len(res_u_medida) > 0
                and res_u_medida[0]["unidad"] == "METRO"
            ):
                v_unidad_comercial = "m"
            else:
                v_unidad_comercial = "pza(s)"

            if v_unidad_comercial == "pza(s)" and not v_cantidad.is_integer():
                alerta_error_add.value = (
                    f"El producto '{v_familia}' no permite valores decimales."
                )
                page.update()
                return

            v_error_tipo = None

            if v_caract_no_relacionadas:
                v_error_tipo = "CARACTERISTICA_NO_RELACIONADA"

                caracteristicas_rechazadas = sorted({
                    str(r.get("codigo_caracteristica", "DESCONOCIDA"))
                    for r in v_caract_no_relacionadas
                })

                texto_caracteristicas = ", ".join(
                    caracteristicas_rechazadas
                )

                alerta_error_add.value = (
                    f"El ID {v_codigo} contiene características no habilitadas "
                    f"para la familia {v_familia}: {texto_caracteristicas}. "
                    "Debe configurarse su relación en familia_caracteristicas. "
                    "Alerta enviada al administrador."
                )

                msg_muro = (
                    f"Característica no relacionada: El ID {v_codigo}, "
                    f"de la familia {v_familia}, contiene la(s) característica(s) "
                    f"{texto_caracteristicas}. Debe habilitarse su relación "
                    "en familia_caracteristicas antes de registrar el producto."
                )

                ejecutar_consulta(
                    """
                    INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                    VALUES ('DESCONOCIDO', %s);
                    """,
                    (msg_muro,)
                )

            elif str(v_familia).upper() == "FAMILIA NO REGISTRADA":
                v_error_tipo = "FAMILIA"

                alerta_error_add.value = (
                    f"El registro {v_codigo} no tiene una familia válida. "
                    "Alerta enviada al administrador para su registro."
                )

                msg_muro = (
                    f"Registro de familia pendiente: Debe registrarse "
                    f"antes de dar de alta el ID {v_codigo}."
                )

                ejecutar_consulta(
                    """
                    INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                    VALUES ('DESCONOCIDO', %s);
                    """,
                    (msg_muro,)
                )

            else:
                for r in res_parser:
                    v_tipo_res = str(
                        r.get("tipo_resultado", "")
                    ).upper()

                    v_orig_val = str(r.get("valor_original", ""))
                    v_inter_val = str(r.get("valor_interpretado", ""))
                    v_cod_caract = r.get("codigo_caracteristica")

                    if v_tipo_res == "DESCONOCIDO" and v_orig_val == v_inter_val:
                        v_error_tipo = "CARACTERISTICA_NUEVA"

                        alerta_error_add.value = (
                            f"El registro {v_codigo} no tiene una característica "
                            "válida. Alerta enviada al administrador para su registro."
                        )

                        msg_muro = (
                            f"Registro de característica pendiente: Debe registrarse "
                            f"antes de dar de alta el ID {v_codigo}."
                        )

                        ejecutar_consulta(
                            """
                            INSERT INTO public.notificaciones_sistema
                            (tipo_alerta, mensaje_corto)
                            VALUES ('DESCONOCIDO', %s);
                            """,
                            (msg_muro,)
                        )
                        break

                    elif v_cod_caract and not v_inter_val and v_tipo_res != "PRODUCTO":
                        v_error_tipo = "REGLA"

                        alerta_error_add.value = (
                            f"El registro {v_codigo} no tiene permitida la "
                            "característica para esa familia. "
                            "Alerta enviada al administrador para su registro."
                        )

                        msg_muro = (
                            f"Registro de regla pendiente: Debe registrarse "
                            f"antes de dar de alta el ID {v_codigo}."
                        )

                        ejecutar_consulta(
                            """
                            INSERT INTO public.notificaciones_sistema
                            (tipo_alerta, mensaje_corto)
                            VALUES ('DESCONOCIDO', %s);
                            """,
                            (msg_muro,)
                        )
                        break

            query_req_q = """
                SELECT 1
                FROM public.familia_caracteristicas fc
                JOIN public.familias_producto f
                    ON f.id_familia = fc.id_familia
                JOIN public.caracteristicas_producto c
                    ON c.id_caracteristica = fc.id_caracteristica
                WHERE f.nombre_familia = %s
                AND c.codigo_caracteristica = 'QUIMICA'
                AND fc.activo = TRUE;
            """

            res_req_q = ejecutar_consulta(
                query_req_q,
                (v_familia,),
                retorno=True
            )

            tiene_regla_q = res_req_q and len(res_req_q) > 0

            if not tiene_regla_q:
                def_q = "NO_ESPECIFICADA"
                def_stock = 0.0

            if not v_error_tipo and tiene_regla_q and def_q == "OTRA":
                v_error_tipo = "QUIMICA"

                alerta_error_add.value = (
                    f"El registro {v_codigo} debe tener una química válida. "
                    "Alerta enviada al administrador para su registro."
                )

                msg_muro = (
                    f"Registro de química pendiente: Debe registrarse "
                    f"antes de dar de alta el ID {v_codigo}."
                )

                ejecutar_consulta(
                    """
                    INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                    VALUES ('DESCONOCIDO', %s);
                    """,
                    (msg_muro,)
                )

            elif not v_error_tipo and (
                def_u == "OTRA" or "-OTRA" in v_codigo
            ):
                v_error_tipo = "UBICACION"

                alerta_error_add.value = (
                    f"El registro {v_codigo} debe tener una ubicación válida. "
                    "Alerta enviada al administrador para su registro."
                )

                msg_muro = (
                    f"Registro de ubicación pendiente: Debe registrarse "
                    f"antes de dar de alta el ID {v_codigo}."
                )

                ejecutar_consulta(
                    """
                    INSERT INTO public.notificaciones_sistema
                    (tipo_alerta, mensaje_corto)
                    VALUES ('DESCONOCIDO', %s);
                    """,
                    (msg_muro,)
                )

            if v_error_tipo:
                page.update()

            clave_existente = buscar_linea_existente(def_q, def_u)

            if clave_existente:
                lote_temporal_escaneo[clave_existente]["conteo"] += (
                    int(v_cantidad)
                    if v_unidad_comercial == "pza(s)"
                    else v_cantidad
                )

                if v_error_tipo:
                    lote_temporal_escaneo[clave_existente]["error_tipo"] = v_error_tipo
                clave_destino = clave_existente

            else:
                clave_nueva = generar_clave_linea()
                clave_destino = clave_nueva

                lote_temporal_escaneo[clave_nueva] = {
                    "codigo": v_codigo,
                    "familia": v_familia,
                    "especif": texto_especif,
                    "quimica": def_q,
                    "ubicacion": def_u,
                    "conteo": (
                        int(v_cantidad)
                        if v_unidad_comercial == "pza(s)"
                        else v_cantidad
                    ),
                    "stock_actual": def_stock,
                    "unidad": v_unidad_comercial,
                    "error_tipo": v_error_tipo
                }

            input_codigo.value = ""
            input_cantidad.value = "1"

            renderizar_rejilla_operativa(clave_scroll=clave_destino)
            page.update()
            page.run_task(input_codigo.focus)
            return



        def renderizar_rejilla_operativa(clave_scroll=None):
            w_id, w_fam, w_esp, w_q, w_ub, w_cnt, w_disp, w_acc = 180, 180, 200, 150, 120, 100, 100, 200
            
            cabecera_rejilla = ft.Container(
                bgcolor=ft.Colors.BLUE_50, padding=12, border_radius=6,
                content=ft.Row(
                    controls=[
                        ft.Text("ID", width=w_id, weight=ft.FontWeight.BOLD),
                        ft.Text("FAMILIA", width=w_fam, weight=ft.FontWeight.BOLD),
                        ft.Text("ESPECIFICACIONES", width=w_esp, weight=ft.FontWeight.BOLD, expand=True),
                        ft.Text("QUÍMICA", width=w_q, weight=ft.FontWeight.BOLD),
                        ft.Text("UBICACIÓN", width=w_ub, weight=ft.FontWeight.BOLD),
                        ft.Text("AGREGAR", width=w_cnt, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER, color=ft.Colors.BLUE_900),
                        ft.Text("DISPONIBLE", width=w_disp, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                        ft.Text("ACCIONES", width=w_acc, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
                    ]
                )
            )

            familias_en_sesion = set(item["familia"] for item in lote_temporal_escaneo.values())
            valor_filtro_actual = dropdown_filtro_rejilla.value
            dropdown_filtro_rejilla.options = [ft.dropdown.Option("Todos")] + [ft.dropdown.Option(f) for f in sorted(familias_en_sesion)]
            dropdown_filtro_rejilla.value = valor_filtro_actual
            renglones = []
            filtro_activo = dropdown_filtro_rejilla.value
            fila_scroll_encontrada = False

            for clave_linea, item in lote_temporal_escaneo.items():
                codigo_producto = item["codigo"]
                if filtro_activo != "Todos" and item["familia"] != filtro_activo:
                    continue

                query_check = "SELECT 1 FROM public.familia_caracteristicas fc JOIN public.familias_producto f ON f.id_familia = fc.id_familia JOIN public.caracteristicas_producto c ON c.id_caracteristica = fc.id_caracteristica WHERE f.nombre_familia = %s AND c.codigo_caracteristica = 'QUIMICA' AND fc.activo=TRUE LIMIT 1;"
                has_q = ejecutar_consulta(query_check, (item["familia"],), retorno=True)


                query_stock_combinacion = """
                    SELECT COALESCE(SUM(i.cantidad_disponible), 0) AS stock_actual
                    FROM public.inventario i
                    JOIN public.productos p
                        ON p.id_producto = i.id_producto
                    WHERE p.id_codigo = %s
                      AND i.quimica = %s
                      AND i.ubicacion = %s;
                """

                res_stock_combinacion = ejecutar_consulta(
                    query_stock_combinacion,
                    (
                        item["codigo"],
                        item["quimica"],
                        item["ubicacion"]
                    ),
                    retorno=True
                )

                stock_combinacion = (
                    float(res_stock_combinacion[0]["stock_actual"])
                    if res_stock_combinacion
                    else 0
                )


                v_tiene_error = item.get("error_tipo") is not None
                color_fondo_fila = ft.Colors.RED_50 if v_tiene_error else None
                color_texto_cantidad = ft.Colors.RED_700 if v_tiene_error else ft.Colors.BLUE_900

                es_fila_scroll = (clave_scroll is not None and clave_linea == clave_scroll)
                if es_fila_scroll:
                    fila_scroll_encontrada = True

                renglones.append(
                    ft.Container(
                        key=ft.ScrollKey("ultimo_escaneo_add") if es_fila_scroll else None,
                        padding=ft.Padding(left=10, right=10, top=8, bottom=8),
                        bgcolor=color_fondo_fila, 
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(item["codigo"], width=w_id, weight=ft.FontWeight.W_500),
                                ft.Text(item["familia"], width=w_fam),
                                ft.Text(item["especif"], width=w_esp, expand=True, size=12),
                                ft.Text(item["quimica"] if has_q else "—", width=w_q, size=13),
                                ft.Text(item["ubicacion"], width=w_ub, size=13),
                                ft.Text(f"{item['conteo']:g} {item['unidad']}", width=w_cnt, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD, color=color_texto_cantidad),
                                ft.Text(f"{stock_combinacion:g}", width=w_disp, text_align=ft.TextAlign.CENTER),
                                ft.Row([
                                    ft.IconButton(
                                        ft.Icons.EDIT_NOTE_ROUNDED,
                                        icon_color=ft.Colors.BLUE_ACCENT,
                                        on_click=lambda e, c=clave_linea: abrir_dialogo_editar(c),
                                        tooltip="Modificar registro"
                                    ),
                                    ft.IconButton(
                                        ft.Icons.DELETE,
                                        icon_color=ft.Colors.RED,
                                        on_click=lambda e, c=clave_linea: abrir_dialogo_eliminar(c),
                                        tooltip="Eliminar registro"
                                    )
                                ], spacing=0, width=w_acc, alignment=ft.MainAxisAlignment.CENTER)
                            ]
                        )
                    )
                )
                renglones.append(ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_200))

            panel_tabla_add.controls.clear()
            panel_tabla_add.controls.append(cabecera_rejilla)
            
            if len(renglones) > 0:
                panel_tabla_add.controls.append(
                    ft.Container(
                        content=ft.ListView(
                            ref=lista_add_ref,
                            controls=renglones,
                            expand=True,
                            spacing=5,
                            build_controls_on_demand=False,
                            cache_extent=3000
                        ),
                        expand=True
                    )
                )
            else:
                panel_tabla_add.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[ft.Text("Esperando registros del lector de códigos de barras...", size=14, italic=True, color=ft.Colors.GREY_500)],
                            alignment=ft.MainAxisAlignment.CENTER
                        ),
                        padding=40
                    )
                )
            page.update()

            if fila_scroll_encontrada:
                async def desplazar_ultimo_add():
                    lista = lista_add_ref.current
                    if lista is not None:
                        await lista.scroll_to(
                            scroll_key="ultimo_escaneo_add",
                            duration=300,
                            curve=ft.AnimationCurve.EASE_OUT
                        )
                page.run_task(desplazar_ultimo_add)


        def lanzar_formulario_ticket_pdf(evt):
            alerta_error_add.value = ""
            
            if not lote_temporal_escaneo:
                alerta_error_add.value = "No se ha registrado ningún producto en la lista para poder continuar."
                page.run_task(input_codigo.focus)
                return

            lista_codigos_invalidos = [codigo_producto for codigo_producto, item in lote_temporal_escaneo.items() if item.get("error_tipo") is not None]
            
            if len(lista_codigos_invalidos) > 0:
                alerta_error_add.value = "Error: Para realizar el movimiento deben revisarse los cambios pendientes antes de agregar los registros inválidos."
                page.update()
                return 
            
            input_folio_m = ft.TextField(label="Número de Folio (Se asigna al guardar)", value="Se asignará automáticamente", disabled=True, width=340, prefix_icon=ft.Icons.NUMBERS)
            input_sol_m = ft.TextField(label="Solicitante (Fijo por Sesión)", value=str(sesion.nombre_completo), disabled=True, width=340, prefix_icon=ft.Icons.PERSON)
            input_acc_m = ft.TextField(label="Acción", value="AÑADIR", disabled=True, width=340, prefix_icon=ft.Icons.MOVE_TO_INBOX)

            res_almacenes = ejecutar_consulta(
                "SELECT nombre_almacen FROM public.almacenes_inventario WHERE activo = TRUE ORDER BY nombre_almacen ASC;",
                retorno=True
            )
            dropdown_almacen_m = ft.Dropdown(
                label="Almacén del movimiento:",
                width=340,
                leading_icon=ft.Icons.WAREHOUSE_ROUNDED,
                options=[ft.dropdown.Option(str(a["nombre_almacen"])) for a in (res_almacenes or [])],
                value=str(res_almacenes[0]["nombre_almacen"]) if res_almacenes and len(res_almacenes) == 1 else None
            )
            texto_error_almacen = ft.Text("", color=ft.Colors.RED, size=12)



            def subproceso_guardado_v9(v_destino, v_obs, v_almacen):
                transaccion_confirmada = False

                try:
                    def ejecutar_lote(cur):
                        res_op = cur.execute(
                            """
                            INSERT INTO public.operaciones_inventario
                                (usuario, estado, area_destino, uso_movimiento, almacen)
                            VALUES (%s, 'INICIADA', %s, %s, %s)
                            RETURNING id_operacion, folio_ticket;
                            """,
                            (sesion.nombre_completo, sesion.area, v_destino, v_almacen)
                        )
                        res_op = cur.fetchone()

                        if not res_op:
                            raise Exception(
                                "La base de datos no devolvió un ID y folio válidos."
                            )

                        id_operacion_madre = res_op["id_operacion"]
                        folio_real = f"{int(res_op['folio_ticket']):05d}"

                        for clave_linea, item in lote_temporal_escaneo.items():
                            codigo_producto = item["codigo"]

                            cur.execute(
                                """
                                SELECT id_producto
                                FROM public.productos
                                WHERE id_codigo = %s;
                                """,
                                (codigo_producto,)
                            )
                            res_p = cur.fetchone()

                            if not res_p:
                                cur.execute(
                                    """
                                    SELECT public.registrar_producto_desde_id(%s)
                                    AS id_producto;
                                    """,
                                    (codigo_producto,)
                                )
                                res_nuevo_p = cur.fetchone()

                                if not res_nuevo_p or not res_nuevo_p["id_producto"]:
                                    raise Exception(
                                        f"No fue posible registrar el producto {codigo_producto}."
                                    )

                                p_id_fisico = res_nuevo_p["id_producto"]
                            else:
                                p_id_fisico = res_p["id_producto"]

                            cur.execute(
                                """
                                INSERT INTO public.movimientos_inventario
                                    (
                                        id_operacion,
                                        id_producto,
                                        ubicacion,
                                        quimica,
                                        accion,
                                        cantidad_operacion,
                                        usuario,
                                        observaciones
                                    )
                                VALUES (%s, %s, %s, %s, 'AÑADIR', %s, %s, %s);
                                """,
                                (
                                    id_operacion_madre,
                                    p_id_fisico,
                                    item["ubicacion"],
                                    item["quimica"],
                                    float(item["conteo"]),
                                    sesion.nombre_completo,
                                    v_obs
                                )
                            )

                        cur.execute(
                            """
                            SELECT public.cerrar_operacion_inventario(
                                %s, 'CONFIRMADA'
                            );
                            """,
                            (id_operacion_madre,)
                        )

                        return {
                            "folio": folio_real,
                            "id_operacion": id_operacion_madre
                        }

                    resultado = ejecutar_transaccion(ejecutar_lote)
                    transaccion_confirmada = True

                    folio_real = resultado["folio"]
                    id_operacion_lote = resultado["id_operacion"]


                    datos_ticket_pdf = {
                        "folio": folio_real,
                        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "solicitante": sesion.nombre_completo,
                        "departamento": sesion.area,
                        "destino": v_destino,
                        "almacen": v_almacen,
                        "accion": "AÑADIR",
                        "observaciones": v_obs
                    }


                    productos_pdf_lista = [
                        {
                            "codigo": item["codigo"],
                            "conteo": item["conteo"],
                            "familia": item["familia"],
                            "ubicacion": item["ubicacion"],
                            "especif": item["especif"],
                            "unidad": item["unidad"],
                            "quimica": item["quimica"]
                        }
                        for item in lote_temporal_escaneo.values()
                    ]

                    generar_pdf_solicitud(datos_ticket_pdf, productos_pdf_lista)


                    total_id_lote = len(lote_temporal_escaneo)
                    msg_bloque_add = (
                        f"El usuario {sesion.nombre_completo} añadió "
                        f"{total_id_lote} registros al Inventario."
                    )

                    ejecutar_consulta(
                        """
                        INSERT INTO public.notificaciones_sistema
                            (id_operacion, tipo_alerta, mensaje_corto)
                        VALUES (%s, 'INFO', %s);
                        """,
                        (id_operacion_lote, msg_bloque_add)
                    )

                    dialogo_confirmacion.open = False
                    page.update()

                    def cerrar_y_reiniciar(_):
                        dialogo_exito.open = False
                        lote_temporal_escaneo.clear()
                        page.update()
                        pantalla_add_producto(None)

                    def cerrar_y_menu(_):
                        dialogo_exito.open = False
                        lote_temporal_escaneo.clear()
                        page.update()
                        pantalla_menu()

                    dialogo_exito = ft.AlertDialog(
                        modal=True,
                        title=ft.Text(
                            "Inventario actualizado",
                            weight=ft.FontWeight.BOLD
                        ),
                        content=ft.Text(
                            "¡Productos actualizados con éxito en el inventario!\n"
                            "Su ticket ha sido generado en el Historial."
                        ),
                        actions=[
                            ft.TextButton(
                                "Nuevo Lote",
                                on_click=cerrar_y_reiniciar
                            ),
                            ft.TextButton(
                                "Salir al Menú",
                                on_click=cerrar_y_menu
                            )
                        ],
                        actions_alignment=ft.MainAxisAlignment.END
                    )

                    page.show_dialog(dialogo_exito)

                except Exception as err:
                    dialogo_confirmacion.open = False
                    page.update()

                    err_msg = str(err)

                    if transaccion_confirmada:
                        alerta_error_add.value = (
                            "El inventario sí quedó confirmado, pero ocurrió "
                            "un error posterior al guardar. "
                            "Revise el historial."
                        )
                        page.update()

                    elif "[TABLA:" in err_msg:
                        tabla_destino = err_msg.split("[TABLA:")[1].split("]")[0]
                        mensaje_limpio = err_msg.split("]")[1]

                        dialogo_guiado = ft.AlertDialog(
                            modal=True,
                            title=ft.Text(
                                "Configuración Requerida",
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ORANGE_900
                            ),
                            content=ft.Text(mensaje_limpio, size=14),
                            actions=[
                                ft.FilledButton(
                                    "Ir a Configuración",
                                    icon=ft.Icons.SETTINGS_OUTLINED,
                                    bgcolor=ft.Colors.INDIGO_700,
                                    on_click=lambda _: [
                                        setattr(dialogo_guiado, "open", False),
                                        pantalla_configurar(),
                                        page.update()
                                    ]
                                ),
                                ft.TextButton(
                                    "Cerrar",
                                    on_click=lambda _: [
                                        setattr(dialogo_guiado, "open", False),
                                        page.update()
                                    ]
                                )
                            ]
                        )

                        page.dialog = dialogo_guiado
                        dialogo_guiado.open = True
                        page.update()

                    else:
                        alerta_error_add.value = (
                            "No se pudo completar la operación. "
                            "Verifique los datos e intente nuevamente."
                        )
                        page.update()


            def guardar_en_db_v2(evt):
                if not input_destino_uso.value or not input_destino_uso.value.strip():
                    texto_error_destino.value = (
                        "Debes indicar la ubicación o destino de uso."
                    )
                    page.update()
                    return
                else:
                    texto_error_destino.value = ""

                if not dropdown_almacen_m.value:
                    texto_error_almacen.value = "Debes seleccionar el almacén donde se realiza el movimiento."
                    page.update()
                    return
                else:
                    texto_error_almacen.value = ""
                almacen_capturado = dropdown_almacen_m.value.strip()


                destino_capturado = input_destino_uso.value.strip().upper()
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
                                stroke_width=5
                            ),
                            ft.Container(width=15),
                            ft.Text(
                                "Actualizando inventario...",
                                size=18,
                                weight=ft.FontWeight.W_500
                            )
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    )
                )
                dialogo_confirmacion.actions = []

                dialogo_confirmacion.open = True
                page.update()
                subproceso_guardado_v9(destino_capturado, obs_capturada, almacen_capturado)


            def mostrar_resumen_materiales_modal(_):
                resumen_lista = [
                    (
                        f"☆ {item['conteo']:g} {item['unidad']} - "
                        f"{item['codigo']} ({item['familia']})"
                    )
                    for item in lote_temporal_escaneo.values()
                ]

                def cerrar_lista(_):
                    dialogo_formulario.title = ft.Text(
                        "Formulario de Solicitud de Materiales",
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.INDIGO_900
                    )
                    dialogo_formulario.content = contenido_formulario
                    dialogo_formulario.actions = acciones_formulario
                    page.update()

                dialogo_formulario.title = ft.Text(
                    "Resumen de Materiales a Añadir",
                    weight=ft.FontWeight.BOLD
                )

                dialogo_formulario.content = ft.Container(
                    width=400,
                    height=200,
                    content=ft.ListView([
                        ft.Text(
                            linea,
                            size=14,
                            weight=ft.FontWeight.W_500
                        )
                        for linea in resumen_lista
                    ])
                )

                dialogo_formulario.actions = [
                    ft.TextButton(
                        "Cerrar Lista",
                        on_click=cerrar_lista
                    )
                ]
                page.update()

            texto_error_destino = ft.Text(
                "",
                color=ft.Colors.RED,
                size=12
            )

            contenido_formulario = ft.Container(
                width=380,
                height=450,
                content=ft.ListView([
                    ft.Text(
                        "Por favor complete los datos obligatorios para el documento corporativo",
                        size=13,
                        color=ft.Colors.GREY_700
                    ),
                    ft.Container(height=5),
                    input_folio_m,
                    input_sol_m,
                    input_acc_m,
                    dropdown_almacen_m,
                    texto_error_almacen,
                    input_destino_uso,
                    texto_error_destino,
                    input_observaciones,
                    ft.Container(height=5),
                    ft.OutlinedButton(
                        "Ver lista completa de materiales",
                        on_click=mostrar_resumen_materiales_modal,
                        width=340
                    )
                ], spacing=12)
            )

            acciones_formulario = [
                ft.TextButton(
                    "Guardar Información",
                    on_click=guardar_en_db_v2
                ),
                ft.TextButton(
                    "Cancelar",
                    on_click=cerrar_dialogo_simple,
                )
            ]

            dialogo_formulario.title = ft.Text(
                "Formulario de Solicitud de Materiales",
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.INDIGO_900
            )
            dialogo_formulario.content = contenido_formulario
            dialogo_formulario.actions = acciones_formulario
            page.show_dialog(dialogo_formulario)
     
        page.add(
            ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("AÑADIR PRODUCTO", size=24, weight=ft.FontWeight.BOLD),
                            ft.Row([
                                ft.FilledButton("Listo", icon=ft.Icons.CHECK, on_click=lanzar_formulario_ticket_pdf, tooltip="Añadir registros", 
                                                bgcolor=ft.Colors.BLUE_50, color=ft.Colors.GREEN_700, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))), 
                                ft.FilledButton("Cancelar", icon=ft.Icons.CLOSE, on_click=lambda _: lanzar_alerta_cancelacion(), tooltip="Cancelar movimiento", 
                                                bgcolor=ft.Colors.BLUE_50, color=ft.Colors.RED_700, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))),
                                ft.Image(src="Tronix_1.png", height=50),
                                ft.Container(width=5)
                            ], spacing=10)
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    ),
                    ft.Row(
                        controls=[
                            ft.Row([
                                ft.Container(width=80), 
                                usuario_txt
                            ]),
                            ft.Row([
                                dropdown_filtro_rejilla,
                                ft.Container(width=80)  
                            ])
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    ),
                    ft.Container(height=10), 
                    ft.Row(
                        controls=[
                            input_codigo, 
                            input_cantidad
                        ],
                        alignment=ft.MainAxisAlignment.CENTER, 
                        spacing=15
                    ),
                    ft.Row(
                        controls=[alerta_error_add],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Divider(height=20, thickness=1, color=ft.Colors.GREY_300),
                    panel_tabla_add 
                ],
                expand=True,
                spacing=15
            )
        )
        renderizar_rejilla_operativa()
        page.update()
        page.run_task(input_codigo.focus)
        page.update()



    def pantalla_ret_producto(e=None):
        page.controls.clear()

        lote_temporal_escaneo = {}
        contador_lineas = 0

        def siguiente_clave_linea():
            nonlocal contador_lineas
            contador_lineas += 1
            return f"linea_{contador_lineas}"


        def obtener_combinaciones_disponibles(codigo):
            consulta = """
                SELECT
                    i.quimica,
                    i.ubicacion,
                    SUM(i.cantidad_disponible) AS stock
                FROM public.inventario i
                INNER JOIN public.productos p
                    ON p.id_producto = i.id_producto
                WHERE p.id_codigo = %s
                GROUP BY
                    i.quimica,
                    i.ubicacion
                HAVING SUM(i.cantidad_disponible) > 0
                ORDER BY
                    i.ubicacion ASC,
                    i.quimica ASC;
            """

            resultados = ejecutar_consulta(
                consulta,
                (codigo,),
                retorno=True
            )

            combinaciones = []

            for fila in resultados or []:
                combinaciones.append({
                    "quimica": str(fila["quimica"]),
                    "ubicacion": str(fila["ubicacion"]),
                    "stock": float(fila["stock"])
                })

            return combinaciones


        dialogo_formulario = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formulario de Captura"),
            content=ft.Text("Cargando campos técnicos...")
        )
        
        dialogo_confirmacion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmación de Operación"),
            content=ft.Text("Procesando solicitud...")
        )
        
        def cerrar_dialogo_simple(evt):
            dialogo_formulario.open = False
            dialogo_confirmacion.open = False
            page.update()
            page.run_task(input_codigo.focus)

        usuario_txt = ft.Text(f"Usuario: {sesion.nombre_completo}", size=16, weight=ft.FontWeight.W_500)
        
        dropdown_filtro_rejilla = ft.Dropdown(
            value="Todos", label="Categoría de Producto", width=220,
            options=[ft.dropdown.Option("Todos")],
            on_select=lambda _: renderizar_rejilla_operativa()
        )

        input_codigo = ft.TextField(
            label="Escanear o digitar ID", width=380, autofocus=True,
            prefix_icon=ft.Icons.BARCODE_READER, text_align=ft.TextAlign.LEFT
        )
        input_cantidad = ft.TextField(label="Cantidad", value="1", width=100, text_align=ft.TextAlign.CENTER)
        
        input_destino_uso = ft.TextField(label="Para utilizarse en:", width=340, prefix_icon=ft.Icons.SETTINGS, hint_text="Razón o proyecto de destino")
        input_observaciones = ft.TextField(label="Observaciones generales:", width=340, multiline=True, min_lines=2, max_lines=3, prefix_icon=ft.Icons.COMMENT, hint_text="De los productos o del movimiento")

        alerta_error_ret = ft.Text("", color=ft.Colors.RED_700, size=14, weight=ft.FontWeight.BOLD)
        panel_tabla_ret = ft.Column(expand=True)
        lista_ret_ref = ft.Ref[ft.ListView]()
        

        input_cantidad.on_submit = lambda _: page.run_task(input_codigo.focus)
        input_codigo.on_submit = lambda _: registrar_escaneo_producto()
        
        res_q_db = ejecutar_consulta("SELECT nombre_quimica FROM public.quimicas_inventario WHERE activo=True ORDER BY nombre_quimica ASC;", retorno=True)
        res_u_db = ejecutar_consulta("SELECT nombre_ubicacion FROM public.ubicaciones_inventario WHERE activo=True ORDER BY nombre_ubicacion ASC;", retorno=True)

        dropdown_edit_q = ft.Dropdown(
            label="Química de las Celdas", width=340,
            options=[ft.dropdown.Option(str(q["nombre_quimica"])) for q in res_q_db] 
        )
        dropdown_edit_u = ft.Dropdown(
            label="Ubicación Física en Almacén", width=340,
            options=[ft.dropdown.Option(str(u["nombre_ubicacion"])) for u in res_u_db] 
        )
        input_edit_cantidad = ft.TextField(
            label="Cantidad", 
            width=340, 
            text_align=ft.TextAlign.CENTER
        )

        mensaje_error_cantidad = ft.Text(
            "", 
            color=ft.Colors.RED_700, 
            size=12
        )



        def abrir_dialogo_editar(codigo_clave):
            item = lote_temporal_escaneo[codigo_clave]
            combinaciones = item["combinaciones_disponibles"]
            codigo_producto = item["codigo"]

            query_validador_q = """
                SELECT 1
                FROM public.familia_caracteristicas fc
                JOIN public.familias_producto f
                    ON f.id_familia = fc.id_familia
                JOIN public.caracteristicas_producto c
                    ON c.id_caracteristica = fc.id_caracteristica
                WHERE f.nombre_familia = %s
                AND c.codigo_caracteristica = 'QUIMICA'
                AND fc.activo = TRUE
                LIMIT 1;
            """

            res_regla_q = ejecutar_consulta(
                query_validador_q,
                (item["familia"],),
                retorno=True
            )

            tiene_quimica = bool(res_regla_q)

            quimicas_disponibles = sorted({
                c["quimica"] for c in combinaciones
            })

            ubicaciones_disponibles = sorted({
                c["ubicacion"]
                for c in combinaciones
                if c["quimica"] == item["quimica"]
            })

            dropdown_edit_q.options = [
                ft.dropdown.Option(q)
                for q in quimicas_disponibles
            ]

            dropdown_edit_u.options = [
                ft.dropdown.Option(u)
                for u in ubicaciones_disponibles
            ]

            dropdown_edit_q.value = item["quimica"]
            dropdown_edit_q.disabled = not tiene_quimica

            dropdown_edit_u.value = item["ubicacion"]
            dropdown_edit_u.disabled = False

            input_edit_cantidad.value = f"{item['conteo']:g}"
            input_edit_cantidad.error_text = None
            mensaje_error_cantidad.value = ""

            texto_stock_disponible = ft.Text(
                "",
                size=12,
                color=ft.Colors.BLUE_700,
                weight=ft.FontWeight.BOLD
            )

            def obtener_stock_combinacion(quimica, ubicacion):
                return next(
                    (
                        c["stock"]
                        for c in combinaciones
                        if c["quimica"] == quimica
                        and c["ubicacion"] == ubicacion
                    ),
                    None
                )

            def obtener_comprometido_otras_lineas(quimica, ubicacion):
                return sum(
                    float(otro["conteo"])
                    for clave, otro in lote_temporal_escaneo.items()
                    if clave != codigo_clave
                    and otro["codigo"] == codigo_producto
                    and otro["quimica"] == quimica
                    and otro["ubicacion"] == ubicacion
                )

            def actualizar_stock_seleccionado():
                quimica = dropdown_edit_q.value
                ubicacion = dropdown_edit_u.value

                stock = obtener_stock_combinacion(quimica, ubicacion)

                if stock is None:
                    texto_stock_disponible.value = "Combinación no disponible."
                    return

                texto_stock_disponible.value = (
                    f"Stock disponible: {stock:g}"
                )

            def cambiar_quimica(e=None):
                quimica = dropdown_edit_q.value

                ubicaciones = sorted({
                    c["ubicacion"]
                    for c in combinaciones
                    if c["quimica"] == quimica
                })

                dropdown_edit_u.options = [
                    ft.dropdown.Option(u)
                    for u in ubicaciones
                ]

                if dropdown_edit_u.value not in ubicaciones:
                    dropdown_edit_u.value = (
                        ubicaciones[0] if ubicaciones else None
                    )

                actualizar_stock_seleccionado()
                mensaje_error_cantidad.value = ""
                dialogo_formulario.update()

            def cambiar_ubicacion(e=None):
                ubicacion = dropdown_edit_u.value

                quimicas = sorted({
                    c["quimica"]
                    for c in combinaciones
                    if c["ubicacion"] == ubicacion
                })

                if tiene_quimica:
                    dropdown_edit_q.options = [
                        ft.dropdown.Option(q)
                        for q in quimicas
                    ]

                    if dropdown_edit_q.value not in quimicas:
                        dropdown_edit_q.value = (
                            quimicas[0] if quimicas else None
                        )

                actualizar_stock_seleccionado()
                mensaje_error_cantidad.value = ""
                dialogo_formulario.update()

            dropdown_edit_q.on_select = cambiar_quimica
            dropdown_edit_u.on_select = cambiar_ubicacion

            actualizar_stock_seleccionado()

            def guardar_cambios_item(e):
                try:
                    v_nueva_cant = float(
                        input_edit_cantidad.value.strip()
                    )

                    if v_nueva_cant <= 0:
                        mensaje_error_cantidad.value = (
                            "La cantidad debe ser mayor a 0."
                        )
                        dialogo_formulario.update()
                        return

                    if (
                        item.get("unidad") == "pza(s)"
                        and not v_nueva_cant.is_integer()
                    ):
                        mensaje_error_cantidad.value = (
                            f"El producto '{item['familia']}' "
                            "no permite decimales."
                        )
                        dialogo_formulario.update()
                        return

                except (ValueError, AttributeError):
                    mensaje_error_cantidad.value = (
                        "Ingrese una cantidad numérica válida."
                    )
                    dialogo_formulario.update()
                    return

                nueva_quimica = dropdown_edit_q.value
                nueva_ubicacion = dropdown_edit_u.value

                stock = obtener_stock_combinacion(
                    nueva_quimica,
                    nueva_ubicacion
                )

                if stock is None or stock <= 0:
                    mensaje_error_cantidad.value = (
                        "La combinación seleccionada no tiene existencias."
                    )
                    dialogo_formulario.update()
                    return

                clave_duplicada = next(
                    (
                        clave
                        for clave, otro in lote_temporal_escaneo.items()
                        if clave != codigo_clave
                        and otro["codigo"] == codigo_producto
                        and otro["quimica"] == nueva_quimica
                        and otro["ubicacion"] == nueva_ubicacion
                    ),
                    None
                )

                cantidad_existente = (
                    float(
                        lote_temporal_escaneo[clave_duplicada]["conteo"]
                    )
                    if clave_duplicada is not None
                    else 0.0
                )

                comprometido = sum(
                    float(otro["conteo"])
                    for clave, otro in lote_temporal_escaneo.items()
                    if clave not in (codigo_clave, clave_duplicada)
                    and otro["codigo"] == codigo_producto
                    and otro["quimica"] == nueva_quimica
                    and otro["ubicacion"] == nueva_ubicacion
                )

                disponible = float(stock) - comprometido
                cantidad_total = float(v_nueva_cant) + cantidad_existente

                if cantidad_total > disponible:
                    mensaje_error_cantidad.value = (
                        f"Retiro inválido. Para esta combinación "
                        f"solo quedan {max(0, disponible - cantidad_existente):g} "
                        f"{item['unidad']} disponibles para esta edición, "
                        "considerando las demás líneas del lote."
                    )
                    dialogo_formulario.update()
                    return

                cantidad_guardada = (
                    int(cantidad_total)
                    if item.get("unidad") == "pza(s)"
                    else cantidad_total
                )

                if clave_duplicada is not None:
                    item_destino = lote_temporal_escaneo[clave_duplicada]
                    item_destino["conteo"] = cantidad_guardada
                    item_destino["stock_actual"] = stock
                    del lote_temporal_escaneo[codigo_clave]

                else:
                    item["quimica"] = nueva_quimica
                    item["ubicacion"] = nueva_ubicacion
                    item["stock_actual"] = stock
                    item["conteo"] = cantidad_guardada

                dialogo_formulario.open = False
                renderizar_rejilla_operativa()
                page.run_task(input_codigo.focus)

            dialogo_formulario.title = ft.Text(
                "Modificar especificaciones del registro",
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.INDIGO_900
            )

            dialogo_formulario.content = ft.Container(
                width=360,
                height=280,
                content=ft.Column(
                    [
                        dropdown_edit_q,
                        dropdown_edit_u,
                        texto_stock_disponible,
                        input_edit_cantidad,
                        mensaje_error_cantidad
                    ],
                    spacing=12
                )
            )

            dialogo_formulario.actions = [
                ft.TextButton(
                    "Guardar",
                    on_click=guardar_cambios_item
                ),
                ft.TextButton(
                    "Cancelar",
                    on_click=cerrar_dialogo_simple
                )
            ]

            page.show_dialog(dialogo_formulario)



        def abrir_dialogo_eliminar(codigo_clave):
            item = lote_temporal_escaneo[codigo_clave]
            codigo_producto = item["codigo"]

            def ejecutar_borrado_ram(_):
                if codigo_clave in lote_temporal_escaneo:
                    del lote_temporal_escaneo[codigo_clave]

                dialogo_confirmacion.open = False
                renderizar_rejilla_operativa()
                page.run_task(input_codigo.focus)

            dialogo_confirmacion.title = ft.Text(
                "¿Seguro que desea eliminar este registro?",
                weight=ft.FontWeight.BOLD
            )

            dialogo_confirmacion.content = ft.Text(
                f"El artículo '{codigo_producto}' "
                f"({item['quimica']} / {item['ubicacion']}) "
                "se removerá por completo del lote actual de egreso."
            )

            dialogo_confirmacion.actions = [
                ft.TextButton(
                    "Eliminar registro",
                    on_click=ejecutar_borrado_ram,
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.RED_100,
                        color=ft.Colors.RED_900
                    )
                ),
                ft.TextButton(
                    "Cancelar",
                    on_click=cerrar_dialogo_simple
                )
            ]

            page.show_dialog(dialogo_confirmacion)


        def lanzar_alerta_cancelacion():
            dialogo_confirmacion.title = ft.Text("¿Seguro que desea regresar a la ventana anterior?", weight=ft.FontWeight.BOLD)
            dialogo_confirmacion.content = ft.Text("Al volver al menú central se perderán los códigos escaneados en esta sesión.")
            dialogo_confirmacion.actions = [
                ft.TextButton("Salir al menú", on_click=lambda _: setattr(dialogo_confirmacion, 'open', False) or pantalla_menu()),
                ft.TextButton("Cancelar", on_click=cerrar_dialogo_simple)
            ]
            page.show_dialog(dialogo_confirmacion)



        def registrar_escaneo_producto():
            alerta_error_ret.value = ""
            v_codigo = input_codigo.value.strip().upper()
            v_cantidad_str = input_cantidad.value.strip()

            if not v_codigo:
                return

            try:
                v_cantidad = float(v_cantidad_str)
                if v_cantidad <= 0:
                    raise ValueError
            except ValueError:
                alerta_error_ret.value = "Ingrese una cantidad superior a 0."
                page.update()
                page.run_task(input_codigo.focus)
                return

            res_parser = ejecutar_consulta(
                """
                SELECT posicion, tipo_resultado, valor_interpretado
                FROM public.interpretar_id_producto_con_calculos(%s);
                """,
                (v_codigo,),
                retorno=True
            )

            if not res_parser:
                alerta_error_ret.value = (
                    f"El código '{v_codigo}' no coincide con ninguna familia del sistema."
                )
                page.update()
                page.run_task(input_codigo.focus)
                return

            v_familia = next(
                (
                    r["valor_interpretado"]
                    for r in res_parser
                    if r["posicion"] == 1
                ),
                "Desconocido"
            )

            especif_reales = []

            for r in res_parser:
                if (
                    r["tipo_resultado"] not in ["PRODUCTO", "DESCONOCIDO"]
                    and r["valor_interpretado"]
                ):
                    especif_reales.append(
                        f"{str(r['tipo_resultado']).strip().capitalize()}: "
                        f"{r['valor_interpretado']}"
                    )

            texto_especif = (
                "\n".join(especif_reales)
                if especif_reales
                else "Producto de Catálogo"
            )

            combinaciones = obtener_combinaciones_disponibles(v_codigo)

            if not combinaciones:
                alerta_error_ret.value = (
                    f"Error de Retiro: El artículo '{v_codigo}' "
                    "posee 0 unidades disponibles en almacén."
                )
                input_codigo.value = ""
                page.update()
                page.run_task(input_codigo.focus)
                return

            combinacion_inicial = combinaciones[0]

            def_q = combinacion_inicial["quimica"]
            def_u = combinacion_inicial["ubicacion"]
            def_stock = combinacion_inicial["stock"]

            query_unidad = """
                SELECT unidad
                FROM public.familias_producto
                WHERE nombre_familia = %s
                AND activo = TRUE
                LIMIT 1;
            """

            res_u_medida = ejecutar_consulta(
                query_unidad,
                (v_familia,),
                retorno=True
            )

            if (
                res_u_medida
                and len(res_u_medida) > 0
                and res_u_medida[0]["unidad"] == "METRO"
            ):
                v_unidad_comercial = "m"
            else:
                v_unidad_comercial = "pza(s)"

            if v_unidad_comercial == "pza(s)" and not v_cantidad.is_integer():
                alerta_error_ret.value = (
                    f"El producto '{v_familia}' no permite valores decimales."
                )
                page.update()
                page.run_task(input_codigo.focus)
                return

            clave_existente = next(
                (
                    clave
                    for clave, item in lote_temporal_escaneo.items()
                    if item["codigo"] == v_codigo
                    and item["quimica"] == def_q
                    and item["ubicacion"] == def_u
                ),
                None
            )

            comprometido = sum(
                float(item["conteo"])
                for clave, item in lote_temporal_escaneo.items()
                if item["codigo"] == v_codigo
                and item["quimica"] == def_q
                and item["ubicacion"] == def_u
            )

            nuevo_total = comprometido + v_cantidad

            if nuevo_total > def_stock:
                alerta_error_ret.value = (
                    f"Stock insuficiente para {v_codigo} "
                    f"({def_q} / {def_u}). "
                    f"Solicitado en el lote: {nuevo_total:g}; "
                    f"disponible: {def_stock:g}."
                )
                input_codigo.value = ""
                page.update()
                page.run_task(input_codigo.focus)
                return

            if clave_existente is not None:
                lote_temporal_escaneo[clave_existente]["conteo"] += v_cantidad

                lote_temporal_escaneo[clave_existente][
                    "combinaciones_disponibles"
                ] = combinaciones
                clave_destino = clave_existente

            else:
                clave_nueva = siguiente_clave_linea()
                clave_destino = clave_nueva

                lote_temporal_escaneo[clave_nueva] = {
                    "codigo": v_codigo,
                    "familia": v_familia,
                    "especif": texto_especif,
                    "quimica": def_q,
                    "ubicacion": def_u,
                    "conteo": (
                        int(v_cantidad)
                        if v_unidad_comercial == "pza(s)"
                        else v_cantidad
                    ),
                    "stock_actual": def_stock,
                    "unidad": v_unidad_comercial,
                    "combinaciones_disponibles": combinaciones
                }

            input_codigo.value = ""
            input_cantidad.value = "1"

            renderizar_rejilla_operativa(clave_scroll=clave_destino)
            page.run_task(input_codigo.focus)
            page.update()



        def renderizar_rejilla_operativa(clave_scroll=None):
            w_id, w_fam, w_esp, w_q, w_ub, w_cnt, w_disp, w_acc = (
                180, 180, 200, 150, 120, 100, 100, 200
            )

            cabecera_rejilla = ft.Container(
                bgcolor=ft.Colors.BLUE_50,
                padding=12,
                border_radius=6,
                content=ft.Row(
                    controls=[
                        ft.Text("ID", width=w_id, weight=ft.FontWeight.BOLD),
                        ft.Text("FAMILIA", width=w_fam, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "ESPECIFICACIONES",
                            width=w_esp,
                            weight=ft.FontWeight.BOLD,
                            expand=True
                        ),
                        ft.Text("QUÍMICA", width=w_q, weight=ft.FontWeight.BOLD),
                        ft.Text("UBICACIÓN", width=w_ub, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "RETIRAR",
                            width=w_cnt,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER,
                            color=ft.Colors.RED_900
                        ),
                        ft.Text(
                            "DISPONIBLE",
                            width=w_disp,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER
                        ),
                        ft.Text(
                            "ACCIONES",
                            width=w_acc,
                            weight=ft.FontWeight.BOLD,
                            text_align=ft.TextAlign.CENTER
                        )
                    ]
                )
            )

            familias_en_sesion = set(
                item["familia"]
                for item in lote_temporal_escaneo.values()
            )

            valor_filtro_actual = dropdown_filtro_rejilla.value

            dropdown_filtro_rejilla.options = (
                [ft.dropdown.Option("Todos")]
                + [
                    ft.dropdown.Option(f)
                    for f in sorted(familias_en_sesion)
                ]
            )

            if valor_filtro_actual not in (
                ["Todos"] + list(familias_en_sesion)
            ):
                dropdown_filtro_rejilla.value = "Todos"
            else:
                dropdown_filtro_rejilla.value = valor_filtro_actual

            renglones = []
            filtro_activo = dropdown_filtro_rejilla.value
            fila_scroll_encontrada = False

            for clave, item in lote_temporal_escaneo.items():

                if (
                    filtro_activo != "Todos"
                    and item["familia"] != filtro_activo
                ):
                    continue

                query_check = """
                    SELECT 1
                    FROM public.familia_caracteristicas fc
                    JOIN public.familias_producto f
                        ON f.id_familia = fc.id_familia
                    JOIN public.caracteristicas_producto c
                        ON c.id_caracteristica = fc.id_caracteristica
                    WHERE f.nombre_familia = %s
                    AND c.codigo_caracteristica = 'QUIMICA'
                    AND fc.activo = TRUE
                    LIMIT 1;
                """

                has_q = ejecutar_consulta(
                    query_check,
                    (item["familia"],),
                    retorno=True
                )

                es_fila_scroll = (clave_scroll is not None and clave == clave_scroll)
                if es_fila_scroll:
                    fila_scroll_encontrada = True

                renglones.append(
                    ft.Container(
                        key=ft.ScrollKey("ultimo_escaneo_ret") if es_fila_scroll else None,
                        padding=ft.Padding(
                            left=10,
                            right=10,
                            top=8,
                            bottom=8
                        ),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    item["codigo"],
                                    width=w_id,
                                    weight=ft.FontWeight.W_500
                                ),
                                ft.Text(item["familia"], width=w_fam),
                                ft.Text(
                                    item["especif"],
                                    width=w_esp,
                                    expand=True,
                                    size=12
                                ),
                                ft.Text(
                                    item["quimica"] if has_q else "—",
                                    width=w_q,
                                    size=13
                                ),
                                ft.Text(
                                    item["ubicacion"],
                                    width=w_ub,
                                    size=13
                                ),
                                ft.Text(
                                    f"{item['conteo']:g} {item['unidad']}",
                                    width=w_cnt,
                                    text_align=ft.TextAlign.CENTER,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.RED_900
                                ),
                                ft.Text(
                                    f"{max(0, item['stock_actual'] - sum(
                                        float(otro['conteo'])
                                        for otra_clave, otro
                                        in lote_temporal_escaneo.items()
                                        if otra_clave != clave
                                        and otro['codigo'] == item['codigo']
                                        and otro['quimica'] == item['quimica']
                                        and otro['ubicacion'] == item['ubicacion']
                                    )):g}",
                                    width=w_disp,
                                    text_align=ft.TextAlign.CENTER
                                ),
                                ft.Row(
                                    [
                                        ft.IconButton(
                                            ft.Icons.EDIT_NOTE_ROUNDED,
                                            icon_color=ft.Colors.BLUE_ACCENT,
                                            on_click=lambda e, c=clave: (
                                                abrir_dialogo_editar(c)
                                            ),
                                            tooltip="Modificar registro"
                                        ),
                                        ft.IconButton(
                                            ft.Icons.DELETE,
                                            icon_color=ft.Colors.RED,
                                            on_click=lambda e, c=clave: (
                                                abrir_dialogo_eliminar(c)
                                            ),
                                            tooltip="Eliminar registro"
                                        )
                                    ],
                                    spacing=0,
                                    width=w_acc,
                                    alignment=ft.MainAxisAlignment.CENTER
                                )
                            ]
                        )
                    )
                )

                renglones.append(
                    ft.Divider(
                        height=1,
                        thickness=1,
                        color=ft.Colors.GREY_200
                    )
                )

            panel_tabla_ret.controls.clear()
            panel_tabla_ret.controls.append(cabecera_rejilla)

            if renglones:
                panel_tabla_ret.controls.append(
                    ft.Container(
                        content=ft.ListView(
                            ref=lista_ret_ref,
                            controls=renglones,
                            expand=True,
                            spacing=5,
                            build_controls_on_demand=False,
                            cache_extent=3000
                        ),
                        expand=True
                    )
                )
            else:
                panel_tabla_ret.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Text(
                                    "Esperando registros del lector de códigos de barras...",
                                    size=14,
                                    italic=True,
                                    color=ft.Colors.GREY_500
                                )
                            ],
                            alignment=ft.MainAxisAlignment.CENTER
                        ),
                        padding=40
                    )
                )

            page.update()
            if fila_scroll_encontrada:
                async def desplazar_ultimo_ret():
                    lista = lista_ret_ref.current
                    if lista is not None:
                        await lista.scroll_to(
                            scroll_key="ultimo_escaneo_ret",
                            duration=300,
                            curve=ft.AnimationCurve.EASE_OUT
                        )
                page.run_task(desplazar_ultimo_ret)


        def lanzar_formulario_ticket_pdf(evt):
            alerta_error_add = alerta_error_ret 
            alerta_error_add.value = ""
            
            if not lote_temporal_escaneo:
                alerta_error_add.value = "No se ha registrado ningún producto en la lista para poder continuar."
                page.run_task(input_codigo.focus)
                return

            input_folio_m = ft.TextField(label="Número de Folio (Se asigna al guardar)", value="Se asignará automáticamente", disabled=True, width=340, prefix_icon=ft.Icons.NUMBERS)
            input_sol_m = ft.TextField(label="Solicitante (Fijo por Sesión)", value=str(sesion.nombre_completo), disabled=True, width=340, prefix_icon=ft.Icons.PERSON)
            input_acc_m = ft.TextField(label="Acción", value="RETIRAR", disabled=True, width=340, prefix_icon=ft.Icons.MOVE_TO_INBOX)

            res_almacenes = ejecutar_consulta(
                "SELECT nombre_almacen FROM public.almacenes_inventario WHERE activo = TRUE ORDER BY nombre_almacen ASC;",
                retorno=True
            )
            dropdown_almacen_m = ft.Dropdown(
                label="Almacén del movimiento:",
                width=340,
                leading_icon=ft.Icons.WAREHOUSE_ROUNDED,
                options=[ft.dropdown.Option(str(a["nombre_almacen"])) for a in (res_almacenes or [])],
                value=str(res_almacenes[0]["nombre_almacen"]) if res_almacenes and len(res_almacenes) == 1 else None
            )
            texto_error_almacen = ft.Text("", color=ft.Colors.RED, size=12)

            def subproceso_guardado_v9(v_destino, v_obs, v_almacen):
                transaccion_confirmada = False

                try:
                    def ejecutar_lote(cur):
                        cur.execute(
                            """
                            INSERT INTO public.operaciones_inventario
                                (usuario, estado, area_destino, uso_movimiento, almacen)
                            VALUES (%s, 'INICIADA', %s, %s, %s)
                            RETURNING id_operacion, folio_ticket;
                            """,
                            (sesion.nombre_completo, sesion.area, v_destino, v_almacen)
                        )

                        res_op = cur.fetchone()

                        if not res_op:
                            raise Exception(
                                "La base de datos no devolvió un ID y folio válidos."
                            )

                        id_operacion_madre = res_op["id_operacion"]
                        folio_real = f"{int(res_op['folio_ticket']):05d}"

                        for clave, item in lote_temporal_escaneo.items():
                            codigo_producto = item["codigo"]

                            cur.execute(
                                """
                                SELECT id_producto
                                FROM public.productos
                                WHERE id_codigo = %s;
                                """,
                                (codigo_producto,)
                            )

                            res_p = cur.fetchone()

                            if not res_p:
                                raise Exception(
                                    f"El producto {codigo_producto} no existe en la base de datos."
                                )

                            p_id_fisico = res_p["id_producto"]

                            cur.execute(
                                """
                                INSERT INTO public.movimientos_inventario
                                    (
                                        id_operacion,
                                        id_producto,
                                        ubicacion,
                                        quimica,
                                        accion,
                                        cantidad_operacion,
                                        usuario,
                                        observaciones
                                    )
                                VALUES (%s, %s, %s, %s, 'RETIRAR', %s, %s, %s);
                                """,
                                (
                                    id_operacion_madre,
                                    p_id_fisico,
                                    item["ubicacion"],
                                    item["quimica"],
                                    float(item["conteo"]),
                                    sesion.nombre_completo,
                                    v_obs
                                )
                            )

                        cur.execute(
                            """
                            SELECT public.cerrar_operacion_inventario(
                                %s, 'CONFIRMADA'
                            );
                            """,
                            (id_operacion_madre,)
                        )

                        return {
                            "folio": folio_real,
                            "id_operacion": id_operacion_madre
                        }

                    resultado = ejecutar_transaccion(ejecutar_lote)
                    transaccion_confirmada = True

                    folio_real = resultado["folio"]
                    id_operacion_lote = resultado["id_operacion"]

                    datos_ticket_pdf = {
                        "folio": folio_real,
                        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "solicitante": sesion.nombre_completo,
                        "departamento": sesion.area,
                        "destino": v_destino,
                        "almacen": v_almacen,
                        "accion": "RETIRAR",
                        "observaciones": v_obs
                    }

                    productos_pdf_map = [
                        {
                            "codigo": item["codigo"],
                            "conteo": item["conteo"],
                            "familia": item["familia"],
                            "ubicacion": item["ubicacion"],
                            "especif": item["especif"],
                            "unidad": item["unidad"],
                            "quimica": item["quimica"]
                        }
                        for item in lote_temporal_escaneo.values()
                    ]

                    generar_pdf_solicitud(
                        datos_ticket_pdf,
                        productos_pdf_map
                    )

                    total_registros = len(lote_temporal_escaneo)

                    msg_bloque_ret = (
                        f"El usuario {sesion.nombre_completo} retiró "
                        f"{total_registros} registros del Inventario."
                    )


                    ejecutar_consulta(
                        """
                        INSERT INTO public.notificaciones_sistema
                            (id_operacion, tipo_alerta, mensaje_corto)
                        VALUES (%s, 'INFO', %s);
                        """,
                        (id_operacion_lote, msg_bloque_ret)
                    )

                    dialogo_confirmacion.open = False
                    page.update()

                    def cerrar_y_reiniciar(_):
                        dialogo_exito.open = False
                        lote_temporal_escaneo.clear()
                        page.update()
                        pantalla_ret_producto(None)

                    def cerrar_y_menu(_):
                        dialogo_exito.open = False
                        lote_temporal_escaneo.clear()
                        page.update()
                        pantalla_menu()

                    dialogo_exito = ft.AlertDialog(
                        modal=True,
                        title=ft.Text(
                            "Inventario actualizado",
                            weight=ft.FontWeight.BOLD
                        ),
                        content=ft.Text(
                            "¡Productos retirados con éxito del inventario!\n"
                            "Su ticket ha sido generado en el Historial."
                        ),
                        actions=[
                            ft.TextButton(
                                "Nuevo Lote",
                                on_click=cerrar_y_reiniciar
                            ),
                            ft.TextButton(
                                "Salir al Menú",
                                on_click=cerrar_y_menu
                            )
                        ],
                        actions_alignment=ft.MainAxisAlignment.END
                    )

                    page.show_dialog(dialogo_exito)

                except Exception as err:
                    print(
                        "Error en operación de retiro:",
                        type(err).__name__
                    )

                    dialogo_confirmacion.open = False
                    page.update()

                    if transaccion_confirmada:
                        mensaje = (
                            "El inventario sí quedó confirmado, pero ocurrió "
                            "un error posterior al guardar. "
                            "Revise el historial."
                        )
                    else:
                        mensaje = (
                            "No se pudo completar la operación. "
                            "Los cambios de la transacción fueron revertidos."
                        )

                    dialogo_error = ft.AlertDialog(
                        modal=True,
                        title=ft.Text("Error al retirar productos"),
                        content=ft.Text(mensaje),
                        actions=[
                            ft.TextButton(
                                "Cerrar",
                                on_click=lambda _: [
                                    setattr(dialogo_error, "open", False),
                                    page.update()
                                ]
                            )
                        ]
                    )

                    page.show_dialog(dialogo_error)


            def guardar_en_db_v2(evt):
                if not input_destino_uso.value or not input_destino_uso.value.strip():
                    texto_error_destino.value = (
                        "Debes indicar la ubicación o destino de uso."
                    )
                    page.update()
                    return
                else:
                    texto_error_destino.value = ""

                if not dropdown_almacen_m.value:
                    texto_error_almacen.value = "Debes seleccionar el almacén donde se realiza el movimiento."
                    page.update()
                    return
                else:
                    texto_error_almacen.value = ""
                almacen_capturado = dropdown_almacen_m.value.strip()

                
                destino_capturado = input_destino_uso.value.strip().upper()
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
                                stroke_width=5
                            ), 
                            ft.Container(width=15), 
                            ft.Text(
                                "Actualizando inventario...", 
                                size=18, 
                                weight=ft.FontWeight.W_500
                            )
                        ], 
                        alignment=ft.MainAxisAlignment.CENTER
                    )
                )
                dialogo_confirmacion.actions = []

                dialogo_confirmacion.open = True
                page.update()
                subproceso_guardado_v9(destino_capturado, obs_capturada, almacen_capturado)


            def mostrar_resumen_materiales_modal(_):
                resumen_lista = [
                    (
                        f"☆ {item['conteo']:g} {item['unidad']} - "
                        f"{item['codigo']} ({item['familia']})"
                    )
                    for item in lote_temporal_escaneo.values()
                ]

                def cerrar_lista(_):
                    dialogo_formulario.title = ft.Text(
                        "Formulario de Solicitud de Materiales", 
                        weight=ft.FontWeight.BOLD, 
                        color=ft.Colors.INDIGO_900
                    )
                    dialogo_formulario.content = contenido_formulario
                    dialogo_formulario.actions = acciones_formulario
                    page.update()

                dialogo_formulario.title = ft.Text(
                    "Resumen de Materiales a Retirar", 
                    weight=ft.FontWeight.BOLD
                )

                dialogo_formulario.content = ft.Container(
                    width=400, 
                    height=200, 
                    content=ft.ListView([
                        ft.Text(
                            linea, 
                            size=14, 
                            weight=ft.FontWeight.W_500
                        ) 
                        for linea in resumen_lista
                    ])
                )

                dialogo_formulario.actions = [
                    ft.TextButton(
                        "Cerrar Lista", 
                        on_click=cerrar_lista
                    )
                ]
                page.update()

            texto_error_destino = ft.Text(
                "", 
                color=ft.Colors.RED, 
                size=12
            )

            contenido_formulario = ft.Container(
                width=380, 
                height=450, 
                content=ft.ListView([
                    ft.Text(
                        "Por favor complete los datos obligatorios para el documento corporativo", 
                        size=13, 
                        color=ft.Colors.GREY_700
                    ), 
                    ft.Container(height=5), 
                    input_folio_m, 
                    input_sol_m, 
                    input_acc_m, 
                    dropdown_almacen_m,
                    texto_error_almacen,
                    input_destino_uso, 
                    texto_error_destino, 
                    input_observaciones, 
                    ft.Container(height=5), 
                    ft.OutlinedButton(
                        "Ver lista completa de materiales", 
                        on_click=mostrar_resumen_materiales_modal, 
                        width=340
                    )
                ], spacing=12)
            )

            acciones_formulario = [
                ft.TextButton(
                    "Confirmar Retiro", 
                    on_click=guardar_en_db_v2
                ), 
                ft.TextButton(
                    "Cancelar", 
                    on_click=cerrar_dialogo_simple
                )
            ]

            dialogo_formulario.title = ft.Text(
                "Formulario de Solicitud de Materiales", 
                weight=ft.FontWeight.BOLD, 
                color=ft.Colors.INDIGO_900
            )

            dialogo_formulario.content = contenido_formulario
            dialogo_formulario.actions = acciones_formulario
            page.show_dialog(dialogo_formulario)

        page.add(
            ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("RETIRAR PRODUCTO", size=24, weight=ft.FontWeight.BOLD), 
                            ft.Row([
                                ft.FilledButton("Listo", icon=ft.Icons.CHECK, on_click=lanzar_formulario_ticket_pdf, tooltip="Retirar registros", 
                                                bgcolor=ft.Colors.BLUE_50, color=ft.Colors.GREEN_700, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))), 
                                ft.FilledButton("Cancelar", icon=ft.Icons.CLOSE, on_click=lambda _: lanzar_alerta_cancelacion(), tooltip="Cancelar movimiento", 
                                                bgcolor=ft.Colors.BLUE_50, color=ft.Colors.RED_700, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))), 
                                ft.Image(src="Tronix_1.png", height=50), 
                                ft.Container(width=5)
                            ], spacing=10)
                        ], 
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    ),
                    ft.Row(
                        controls=[
                            ft.Row([
                                ft.Container(width=80), 
                                usuario_txt
                            ]), 
                            ft.Row([
                                dropdown_filtro_rejilla, 
                                ft.Container(width=80)
                            ])
                        ], 
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    ),
                    ft.Container(height=10), 
                    ft.Row(
                        controls=[
                            input_codigo, 
                            input_cantidad
                        ], 
                        alignment=ft.MainAxisAlignment.CENTER, 
                        spacing=15
                    ),
                    ft.Row(
                        controls=[alerta_error_ret], 
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Divider(height=20, thickness=1, color=ft.Colors.GREY_300),
                    panel_tabla_ret
                ], 
                expand=True, 
                spacing=15
            )
        )
        renderizar_rejilla_operativa()
        page.update()
        page.run_task(input_codigo.focus)
        page.update()



    def pantalla_notificaciones(e=None):
        page.controls.clear()
        contenedor_muro = ft.Column(expand=True)

        def marcar_como_leida(evt, id_notif):
            query = "UPDATE public.notificaciones_sistema SET leida = TRUE WHERE id_notificacion = %s;"
            ejecutar_consulta(query, (id_notif,))
            actualizar_muro_novedades()

        def marcar_todas_como_leidas(evt):
            query = "UPDATE public.notificaciones_sistema SET leida = TRUE WHERE leida = FALSE;"
            ejecutar_consulta(query)
            actualizar_muro_novedades()

        def actualizar_muro_novedades():
            query = "SELECT * FROM public.notificaciones_sistema WHERE leida = FALSE ORDER BY fecha_hora DESC;"
            notificaciones = ejecutar_consulta(query, retorno=True)
            controles_alertas = []
            if notificaciones and len(notificaciones) > 0:
                max_id_actual = max(
                    int(n.get("id_notificacion", 0))
                    for n in notificaciones
                )
                if max_id_actual > sesion.ultimo_id_notif_visto:
                    sesion.ultimo_id_notif_visto = max_id_actual

                for notif in notificaciones:
                    v_id = notif.get("id_notificacion")
                    v_tipo = str(notif.get("tipo_alerta", "INFO")).upper()
                    v_id_producto = notif.get("id_producto")
                    v_id_quimica = notif.get("id_quimica")
                    v_id_configuracion = notif.get("id_configuracion")
                    v_id_auditoria = notif.get("id_auditoria")
                    v_id_operacion = notif.get("id_operacion")
                    v_msg = str(notif.get("mensaje_corto", ""))
                    f_obj = notif.get("fecha_hora")
                    f_str = f_obj.strftime("%d/%m %H:%M") if hasattr(f_obj, 'strftime') else ""

                    if v_tipo == "DESCONOCIDO":
                        color_fondo = ft.Colors.RED_50
                        color_borde = ft.Colors.RED_300
                        icono_alerta = ft.Icons.ERROR_OUTLINE_ROUNDED
                        color_icono = ft.Colors.RED_700

                        v_tabla_destino = "familias_producto" 
                        msg_lower = v_msg.lower()
                        
                        if "regla" in msg_lower:
                            v_tabla_destino = "reglas_id_familia"
                        elif (
                            "caracteristica no relacionada" in msg_lower
                            or "característica no relacionada" in msg_lower
                        ):
                            v_tabla_destino = "familia_caracteristicas"
                        elif "caracteristica" in msg_lower or "característica" in msg_lower:
                            v_tabla_destino = "caracteristicas_producto"
                        elif "química de celdas" in msg_lower or "quimica de celdas" in msg_lower:
                            v_tabla_destino = "celdas.catalogo_quimicas"
                        elif "tamaño de celda" in msg_lower or "tamano de celda" in msg_lower or "concordancia de celda" in msg_lower:
                            v_tabla_destino = "celdas.catalogo_tam"
                        elif "quimica" in msg_lower or "química" in msg_lower:
                            v_tabla_destino = "quimicas_inventario"
                        elif "ubicacion" in msg_lower or "ubicación" in msg_lower:
                            v_tabla_destino = "ubicaciones_inventario"
                        elif "token" in msg_lower:
                            v_tabla_destino = "diccionario_tokens"
   

                        boton_accion = ft.Button(
                            "Ver catálogo",
                            icon=ft.Icons.SETTINGS_SUGGEST_ROUNDED,
                            bgcolor=ft.Colors.RED_50,
                            color=ft.Colors.RED_800,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                            on_click=lambda e, t=v_tabla_destino: pantalla_configurar(tabla_defecto=t, viene_de_notif=True)
                        )

                    elif v_tipo == "PENDIENTE_CONFIG":
                        color_fondo = ft.Colors.BLUE_50
                        color_borde = ft.Colors.BLUE_800
                        icono_alerta = ft.Icons.INFO_OUTLINE_ROUNDED
                        color_icono = ft.Colors.BLUE_800

                        boton_accion = ft.Button(
                            "Configurar catálogo",
                            icon=ft.Icons.SETTINGS_SUGGEST_ROUNDED,
                            bgcolor=ft.Colors.BLUE_50,
                            color=ft.Colors.BLUE_800,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=12)
                            ),
                            on_click=lambda e, cfg=v_id_configuracion, nid=v_id: pantalla_configurar(
                                tabla_defecto="configuracion_minimos_stock",
                                viene_de_notif=True,
                                id_configuracion_objetivo=cfg,
                                id_notificacion_objetivo=nid
                            )
                        )

                    elif v_tipo == "EXCLUSION_STOCK":
                        color_fondo = ft.Colors.PURPLE_50
                        color_borde = ft.Colors.PURPLE_800
                        icono_alerta = ft.Icons.BLOCK_ROUNDED
                        color_icono = ft.Colors.PURPLE_800

                        boton_accion = ft.Button(
                            "Ver exclusión",
                            icon=ft.Icons.SETTINGS_SUGGEST_ROUNDED,
                            bgcolor=ft.Colors.PURPLE_50,
                            color=ft.Colors.PURPLE_800,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                            on_click=lambda e, prod=v_id_producto, qui=v_id_quimica, nid=v_id: pantalla_configurar(
                                tabla_defecto="exclusiones_alertas_producto",
                                viene_de_notif=True,
                                id_producto_exclusion_objetivo=prod,
                                id_quimica_exclusion_objetivo=qui,
                                id_notificacion_objetivo=nid
                            )
                        )

                    elif v_tipo == "BAJO_STOCK":
                        color_fondo = ft.Colors.ORANGE_50
                        color_borde = ft.Colors.ORANGE_800
                        icono_alerta = ft.Icons.WARNING_AMBER_ROUNDED
                        color_icono = ft.Colors.ORANGE_800
                        boton_accion = ft.Button(
                            "Ver Alertas",
                            bgcolor=ft.Colors.ORANGE_50,
                            icon=ft.Icons.GRID_VIEW_ROUNDED,
                            style=ft.ButtonStyle(
                                color=ft.Colors.ORANGE_800,
                                shape=ft.RoundedRectangleBorder(radius=12)
                            ),
                            on_click=lambda e, prod=v_id_producto, qui=v_id_quimica, nid=v_id: pantalla_alertas(
                                viene_de_notif=True,
                                id_producto_objetivo=prod,
                                id_quimica_objetivo=qui,
                                id_notificacion_objetivo=nid
                            )
                        )

                    elif v_tipo == "CRITICO":
                        color_fondo = ft.Colors.RED_50
                        color_borde = ft.Colors.RED_800
                        icono_alerta = ft.Icons.ERROR_OUTLINE_ROUNDED 
                        color_icono = ft.Colors.RED_800
                        boton_accion = ft.Button(
                            "Ver Alertas",
                            icon=ft.Icons.GRID_VIEW_ROUNDED,
                            bgcolor=ft.Colors.RED_50,
                            style=ft.ButtonStyle(
                                color=ft.Colors.RED_800,
                                shape=ft.RoundedRectangleBorder(radius=12)
                            ),
                            on_click=lambda e, prod=v_id_producto, qui=v_id_quimica, nid=v_id: pantalla_alertas(
                                viene_de_notif=True,
                                id_producto_objetivo=prod,
                                id_quimica_objetivo=qui,
                                id_notificacion_objetivo=nid
                            )
                        )

                    elif v_tipo == "AUDITORIA":
                        color_fondo = ft.Colors.INDIGO_50
                        color_borde = ft.Colors.INDIGO_800
                        icono_alerta = ft.Icons.UPDATE
                        color_icono = ft.Colors.INDIGO_800

                        boton_accion = ft.Button(
                            "Ver Cambios",
                            icon=ft.Icons.LOCK_RESET_ROUNDED,
                            bgcolor=ft.Colors.INDIGO_50,
                            color=ft.Colors.INDIGO_800,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                            on_click=lambda e, aud=v_id_auditoria, nid=v_id: pantalla_auditoria(
                                viene_de_notif=True,
                                id_auditoria_objetivo=aud,
                                id_notificacion_objetivo=nid
                            )
                        )

                    elif v_tipo == "OPERACION_PENDIENTE":
                        color_fondo = ft.Colors.AMBER_50
                        color_borde = ft.Colors.AMBER_800
                        icono_alerta = ft.Icons.PENDING_ACTIONS_ROUNDED
                        color_icono = ft.Colors.AMBER_800
                        boton_accion = ft.Button(
                            "Ver operaciones",
                            icon=ft.Icons.FACT_CHECK_OUTLINED,
                            bgcolor=ft.Colors.AMBER_50,
                            color=ft.Colors.AMBER_800,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
                            on_click=lambda e, op=v_id_operacion: pantalla_operaciones_pendientes(
                                viene_de_notif=True,
                                id_operacion_objetivo=op
                            )
                        )

                    elif v_tipo == "OPERACION_CANCELADA":
                        color_fondo = ft.Colors.AMBER_50
                        color_borde = ft.Colors.AMBER_800
                        icono_alerta = ft.Icons.CANCEL_OUTLINED
                        color_icono = ft.Colors.AMBER_800

                        boton_accion = ft.Container()

                    else:
                        color_fondo = ft.Colors.BLUE_50
                        color_borde = ft.Colors.BLUE_800
                        icono_alerta = ft.Icons.INFO_OUTLINE_ROUNDED
                        color_icono = ft.Colors.BLUE_800
                        
                        msg_lower = v_msg.lower()
                        if "añadió" in msg_lower or "retiró" in msg_lower:
                            boton_accion = ft.Button(
                                "Ver Historial",
                                icon=ft.Icons.HISTORY_ROUNDED,
                                bgcolor=ft.Colors.BLUE_50,
                                style=ft.ButtonStyle(
                                    color=ft.Colors.BLUE_800,
                                    shape=ft.RoundedRectangleBorder(radius=12)
                                ),
                                on_click=lambda e, op=v_id_operacion: pantalla_historial(
                                    viene_de_notif=True,
                                    id_operacion_objetivo=op
                                )
                            )
                        else:
                            boton_accion = ft.Container()

                    tarjeta_notif = ft.Container(
                        bgcolor=color_fondo,
                        border=ft.Border.all(1, color_borde),
                        border_radius=8,
                        padding=15,
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Icon(icono_alerta, color=color_icono, size=28),
                                ft.Container(width=10),
                                ft.Column(
                                    controls=[
                                        ft.Text(v_msg, size=15, weight=ft.FontWeight.W_500, max_lines=2, width=900),
                                        ft.Text(f"Registrado: {f_str}", size=12, color=ft.Colors.GREY_600)
                                    ],
                                    spacing=4, expand=True
                                ),
                                ft.Row(
                                    controls=[
                                        boton_accion,
                                        ft.IconButton(
                                            icon=ft.Icons.CHECK_ROUNDED,
                                            icon_color=ft.Colors.GREY_700,
                                            tooltip="Marcar como leída",
                                            on_click=lambda e, idx=v_id: marcar_como_leida(e, idx)
                                        )
                                    ],
                                    spacing=10
                                )
                            ]
                        )
                    )
                    controles_alertas.append(tarjeta_notif)
            else:
                controles_alertas.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Container(height=10),
                            ft.Text("Muro al corriente. No hay novedades pendientes de revisión.", size=15, color=ft.Colors.GREY_600)
                        ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=60,
                        alignment=ft.Alignment(0, 0)
                    )
                )

            contenedor_muro.controls.clear()
            contenedor_muro.controls.append(ft.ListView(controls=controles_alertas, expand=True, spacing=5))
            page.update()

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=pantalla_menu),
                title=ft.Text("NOVEDADES", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Row([
                        ft.Button(
                            "Marcar todo como leído", 
                            icon=ft.Icons.DONE_ALL_ROUNDED, 
                            on_click=marcar_todas_como_leidas,
                            bgcolor=ft.Colors.BLUE_50, 
                            color=ft.Colors.BLUE_900, 
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))
                        ),
                        ft.Container(width=15),
                        ft.Image(src="Tronix_1.png", height=50),
                        ft.Container(width=15)
                    ])
                ]
            ),
            ft.Divider(),
            contenedor_muro
        )
        actualizar_muro_novedades()
        page.update()




    def pantalla_operaciones_pendientes(
        viene_de_notif=False,
        id_operacion_objetivo=None
    ):
        page.controls.clear()

        lista_operaciones_ref = ft.Ref[ft.ListView]()
        fila_objetivo = None


        async def desplazar_a_operacion_pendiente():
            lista = lista_operaciones_ref.current
            if lista is not None:
                await lista.scroll_to(
                    scroll_key="objetivo_operacion_pendiente",
                    duration=500,
                    curve=ft.AnimationCurve.EASE_IN_OUT
                )

        query = """
            SELECT
                oi.id_operacion,
                oi.folio_ticket,
                oi.usuario,
                oi.fecha_inicio,
                COUNT(mi.id_movimiento) AS total_movimientos,
                COALESCE(
                    STRING_AGG(DISTINCT mi.accion, ' / '),
                    'SIN MOVIMIENTOS'
                ) AS tipo_movimiento
            FROM public.operaciones_inventario oi
            LEFT JOIN public.movimientos_inventario mi
                ON mi.id_operacion = oi.id_operacion
            WHERE oi.estado = 'INICIADA'
            GROUP BY
                oi.id_operacion,
                oi.folio_ticket,
                oi.usuario,
                oi.fecha_inicio
            ORDER BY oi.fecha_inicio ASC;
        """

        operaciones = ejecutar_consulta(query, retorno=True)

        w_folio = 110
        w_usuario = 180
        w_fecha = 180
        w_movimiento = 180
        w_cantidad = 110
        w_estado = 120
        w_detalles = 150

        cabecera = ft.Container(
            bgcolor=ft.Colors.BLUE_50,
            padding=ft.Padding(left=15, right=15, top=12, bottom=12),
            border_radius=5,
            content=ft.Row(
                controls=[
                    ft.Text("Folio", width=w_folio, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text("Usuario", width=w_usuario, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text("Fecha de inicio", width=w_fecha, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text("Movimiento", width=w_movimiento, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text("Cantidad", width=w_cantidad, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text("Estado", width=w_estado, weight=ft.FontWeight.BOLD, size=14),
                    ft.Text(
                        "Ver detalles",
                        width=w_detalles,
                        weight=ft.FontWeight.BOLD,
                        size=14,
                        text_align=ft.TextAlign.CENTER
                    )
                ],
                spacing=0
            )
        )

        controles_renglones = []

        if operaciones:
            for op in operaciones:
                fecha = op.get("fecha_inicio")
                fecha_str = (
                    fecha.strftime("%d/%m/%Y %H:%M")
                    if hasattr(fecha, "strftime")
                    else "Sin fecha"
                )

                id_op = op["id_operacion"]

                es_objetivo = (
                    id_operacion_objetivo is not None
                    and str(id_op) == str(id_operacion_objetivo)
                )


                fila = ft.Container(
                    key=(
                        ft.ScrollKey("objetivo_operacion_pendiente")
                        if es_objetivo else None
                    ),
                    bgcolor=ft.Colors.BLUE_50 if es_objetivo else None,
                    border_radius=2 if es_objetivo else 0,
                    animate=ft.Animation(
                        1000,
                        ft.AnimationCurve.EASE_IN_OUT
                    ),
                    padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                    content=ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(str(op.get("folio_ticket") or ""), width=w_folio),
                            ft.Text(str(op.get("usuario") or "SIN USUARIO"), width=w_usuario),
                            ft.Text(fecha_str, width=w_fecha),
                            ft.Text(str(op.get("tipo_movimiento") or ""), width=w_movimiento),
                            ft.Text(str(op.get("total_movimientos", 0)), width=w_cantidad),
                            ft.Text(
                                "INICIADA",
                                width=w_estado,
                                color=ft.Colors.AMBER_900,
                                weight=ft.FontWeight.BOLD
                            ),
                            ft.Container(
                                width=w_detalles,
                                alignment=ft.Alignment.CENTER,
                                content=ft.OutlinedButton(
                                    "Ver detalles",
                                    icon=ft.Icons.VISIBILITY_OUTLINED,
                                    style=ft.ButtonStyle(
                                        color=ft.Colors.BLUE_900,
                                        shape=ft.RoundedRectangleBorder(radius=6)
                                    ),
                                    on_click=lambda e, idx=id_op:
                                        pantalla_detalle_operacion_pendiente(idx)
                                )
                            )
                        ],
                        spacing=0
                    )
                )

                controles_renglones.append(fila)

                if es_objetivo:
                    fila_objetivo = fila
                    page.run_task(desplazar_a_operacion_pendiente)
                    page.run_task(desvanecer_resaltado, fila)

                controles_renglones.append(
                    ft.Divider(
                        height=1,
                        thickness=1,
                        color=ft.Colors.GREY_300
                    )
                )
        else:
            controles_renglones.append(
                ft.Container(
                    content=ft.Text(
                        "No hay operaciones pendientes de revisión.",
                        size=15,
                        color=ft.Colors.GREY_600
                    ),
                    padding=30,
                    alignment=ft.Alignment.CENTER
                )
            )

        contenido_tabla = ft.Column(
            controls=[
                cabecera,
                ft.Container(height=5),
                ft.ListView(
                    ref=lista_operaciones_ref,
                    controls=controles_renglones,
                    expand=True,
                    spacing=5,
                    build_controls_on_demand=False,
                    cache_extent=3000
                )
            ],
            expand=True,
            spacing=0
        )

        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_notificaciones
                ),
                title=ft.Text(
                    "OPERACIONES PENDIENTES",
                    size=24,
                    weight=ft.FontWeight.BOLD
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Container(
                        content=ft.Image(src="Tronix_1.png", height=50),
                        padding=ft.Padding.only(right=15)
                    )
                ]
            ),
            ft.Divider(),
            ft.Container(
                content=contenido_tabla,
                padding=10,
                expand=True
            )
        )

        page.update()



    def pantalla_detalle_operacion_pendiente(id_operacion):
        page.controls.clear()

        if str(sesion.rol).upper() != "ADMINISTRADOR":
            page.add(
                ft.AppBar(
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK_ROUNDED,
                        on_click=pantalla_operaciones_pendientes
                    ),
                    title=ft.Text("ACCESO RESTRINGIDO")
                ),
                ft.Container(
                    content=ft.Text(
                        "Solo un administrador puede gestionar "
                        "operaciones pendientes.",
                        color=ft.Colors.RED_700,
                        size=16
                    ),
                    padding=20
                )
            )
            page.update()
            return

        query_operacion = """
            SELECT
                oi.id_operacion,
                oi.folio_ticket,
                oi.usuario,
                oi.fecha_inicio,
                oi.estado,
                oi.observaciones,
                oi.area_destino,
                oi.uso_movimiento
            FROM public.operaciones_inventario oi
            WHERE oi.id_operacion = %s
            AND oi.estado = 'INICIADA';
        """

        operacion = ejecutar_consulta(
            query_operacion,
            (id_operacion,),
            retorno=True
        )

        if not operacion:
            page.add(
                ft.AppBar(
                    leading=ft.IconButton(
                        icon=ft.Icons.ARROW_BACK_ROUNDED,
                        on_click=pantalla_operaciones_pendientes
                    ),
                    title=ft.Text("DETALLE DE OPERACIÓN")
                ),
                ft.Text(
                    "La operación ya no está pendiente o no existe.",
                    color=ft.Colors.RED_700,
                    size=16
                )
            )
            page.update()
            return

        op = operacion[0]

        fecha = op.get("fecha_inicio")
        fecha_str = (
            fecha.strftime("%d/%m/%Y %H:%M:%S")
            if hasattr(fecha, "strftime")
            else "Sin fecha"
        )

        query_movimientos = """
            SELECT
                mi.id_movimiento,
                p.id_codigo,
                f.nombre_familia AS familia,

                COALESCE(
                    STRING_AGG(
                        DISTINCT CASE
                            WHEN c.codigo_caracteristica = 'TIPO'
                            THEN COALESCE(
                                pc.valor_texto,
                                vc.nombre_valor::TEXT
                            )
                        END,
                        ' / '
                    ),
                    ''
                ) AS tipo,

                CONCAT_WS(
                    ' | ',

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'MODELO'
                            THEN 'Modelo: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'MARCA'
                            THEN 'Marca: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'CELDAS'
                            THEN 'Celdas: ' ||
                                pc.valor_numero::INTEGER::TEXT || 'S'
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'VOLTAJE'
                            THEN 'Voltaje: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'CORRIENTE'
                            THEN 'Corriente: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'CALIBRE'
                            THEN 'Calibre: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'ALIMENTACION'
                            THEN 'Alimentación: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'PINES'
                            THEN 'Pines: ' ||
                                COALESCE(
                                    pc.valor_texto,
                                    pc.valor_numero::INTEGER::TEXT,
                                    vc.nombre_valor::TEXT
                                )
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'MEDIDA'
                            THEN 'Medida: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'ENTRADA'
                            THEN 'Entrada: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'USO'
                            THEN 'Uso: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    MAX(
                        CASE
                            WHEN c.codigo_caracteristica = 'EXTRAS'
                            THEN 'Extras: ' ||
                                COALESCE(pc.valor_texto, vc.nombre_valor::TEXT)
                        END
                    ),

                    CASE
                        WHEN UPPER(BTRIM(mi.quimica)) <> 'NO_ESPECIFICADA'
                        THEN 'Química: ' || mi.quimica
                    END
                ) AS especificaciones,

                mi.ubicacion,
                mi.quimica,
                mi.accion,
                mi.cantidad_operacion,
                mi.observaciones

            FROM public.movimientos_inventario mi

            INNER JOIN public.productos p
                ON p.id_producto = mi.id_producto

            INNER JOIN public.familias_producto f
                ON f.id_familia = p.id_familia

            LEFT JOIN public.producto_caracteristicas pc
                ON pc.id_producto = p.id_producto

            LEFT JOIN public.caracteristicas_producto c
                ON c.id_caracteristica = pc.id_caracteristica

            LEFT JOIN public.valores_caracteristica vc
                ON vc.id_valor = pc.id_valor

            WHERE mi.id_operacion = %s

            GROUP BY
                mi.id_movimiento,
                p.id_producto,
                p.id_codigo,
                f.nombre_familia,
                mi.ubicacion,
                mi.quimica,
                mi.accion,
                mi.cantidad_operacion,
                mi.observaciones

            ORDER BY mi.id_movimiento ASC;
        """

        movimientos = ejecutar_consulta(
            query_movimientos,
            (id_operacion,),
            retorno=True
        )

        w_id = 220
        w_familia = 150
        w_tipo = 150
        w_ubicacion = 150

        cabecera_movimientos = ft.Container(
            bgcolor=ft.Colors.BLUE_50,
            padding=ft.Padding(left=15, right=15, top=12, bottom=12),
            border_radius=5,
            content=ft.Row(
                controls=[
                    ft.Text(
                        "ID Código",
                        width=w_id,
                        weight=ft.FontWeight.BOLD,
                        size=14
                    ),
                    ft.Text(
                        "Familia",
                        width=w_familia,
                        weight=ft.FontWeight.BOLD,
                        size=14
                    ),
                    ft.Text(
                        "Tipo",
                        width=w_tipo,
                        weight=ft.FontWeight.BOLD,
                        size=14
                    ),
                    ft.Text(
                        "Especificaciones",
                        expand=True,
                        weight=ft.FontWeight.BOLD,
                        size=14
                    ),
                    ft.Text(
                        "Ubicación",
                        width=w_ubicacion,
                        weight=ft.FontWeight.BOLD,
                        size=14
                    )
                ],
                spacing=0
            )
        )

        controles_movimientos = []

        if movimientos:
            for mov in movimientos:

                texto_especif = str(
                    mov.get("especificaciones") or ""
                ).replace(" | ", "\n")

                lineas_especif = [
                    linea for linea in texto_especif.splitlines()
                    if linea.strip().upper() not in (
                        "QUÍMICA: NO_ESPECIFICADA",
                        "QUIMICA: NO_ESPECIFICADA"
                    )
                ]

                texto_especif = "\n".join(lineas_especif).strip()

                if not texto_especif:
                    texto_especif = "Sin especificaciones"

                fila = ft.Container(
                    padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                    content=ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                str(mov.get("id_codigo") or ""),
                                width=w_id,
                                weight=ft.FontWeight.W_500
                            ),
                            ft.Text(
                                str(mov.get("familia") or ""),
                                width=w_familia
                            ),
                            ft.Text(
                                str(mov.get("tipo") or ""),
                                width=w_tipo
                            ),
                            ft.Text(
                                texto_especif,
                                expand=True,
                                size=13,
                                max_lines=None
                            ),
                            ft.Text(
                                str(mov.get("ubicacion") or ""),
                                width=w_ubicacion
                            )
                        ],
                        spacing=0
                    )
                )

                controles_movimientos.append(fila)
                controles_movimientos.append(
                    ft.Divider(
                        height=1,
                        thickness=1,
                        color=ft.Colors.GREY_300
                    )
                )
        else:
            controles_movimientos.append(
                ft.Container(
                    content=ft.Text(
                        "Esta operación no contiene movimientos registrados.",
                        size=15,
                        color=ft.Colors.GREY_600
                    ),
                    padding=30,
                    alignment=ft.Alignment.CENTER
                )
            )

        resumen_operacion = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        f"Folio: {op.get('folio_ticket')}",
                        size=18,
                        weight=ft.FontWeight.BOLD
                    ),
                    ft.Text(f"Usuario: {op.get('usuario') or 'SIN USUARIO'}"),
                    ft.Text(f"Fecha de inicio: {fecha_str}"),
                    ft.Text(
                        f"Estado: {op.get('estado')}",
                        color=ft.Colors.AMBER_900,
                        weight=ft.FontWeight.BOLD
                    ),
                    ft.Text(
                        f"Área destino: {op.get('area_destino') or 'No especificada'}"
                    ),
                    ft.Text(
                        f"Uso: {op.get('uso_movimiento') or 'No especificado'}"
                    ),
                    ft.Text(
                        f"Observaciones: {op.get('observaciones') or 'Sin observaciones'}"
                    )
                ],
                spacing=5
            ),
            padding=15,
            bgcolor=ft.Colors.AMBER_50,
            border=ft.Border.all(1, ft.Colors.AMBER_300),
            border_radius=10
        )

        def cerrar_dialogo_cancelacion(e=None):
            dialogo_confirmacion.open = False
            page.update()

        def mostrar_error_cancelacion(mensaje):
            dialogo_error = ft.AlertDialog(
                modal=True,
                title=ft.Text("Error al cancelar"),
                content=ft.Text(
                    "No se pudo cancelar la operación. "
                    "Verifique el estado e intente nuevamente."
                ),
                actions=[
                    ft.TextButton(
                        "Cerrar",
                        on_click=lambda e: (
                            setattr(dialogo_error, "open", False),
                            page.update()
                        )
                    )
                ]
            )
            page.overlay.append(dialogo_error)
            dialogo_error.open = True
            page.update()

        def confirmar_cancelacion(e=None):
            dialogo_confirmacion.open = False
            page.update()

            try:
                def ejecutar_cancelacion(cur):
                    cur.execute(
                        """
                        SELECT public.cerrar_operacion_inventario(
                            %s,
                            'CANCELADA'
                        );
                        """,
                        (id_operacion,)
                    )

                ejecutar_transaccion(ejecutar_cancelacion)
                pantalla_operaciones_pendientes()

            except Exception as ex:
                mostrar_error_cancelacion(ex)

        dialogo_confirmacion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmar cancelación"),
            content=ft.Text(
                f"¿Deseas cancelar definitivamente la operación "
                f"con folio {op.get('folio_ticket')}?\n\n"
                "Los movimientos registrados se conservarán en el "
                "historial, pero NO se aplicarán al inventario."
            ),
            actions=[
                ft.TextButton(
                    "Regresar",
                    on_click=cerrar_dialogo_cancelacion
                ),
                ft.FilledButton(
                    "Cancelar operación",
                    bgcolor=ft.Colors.ORANGE_800,
                    color=ft.Colors.WHITE,
                    on_click=confirmar_cancelacion
                )
            ]
        )

        page.overlay.append(dialogo_confirmacion)

        boton_cancelar = ft.FilledButton(
            "Cancelar operación",
            icon=ft.Icons.CANCEL_OUTLINED,
            bgcolor=ft.Colors.ORANGE_800,
            color=ft.Colors.WHITE,
            on_click=lambda e: (
                setattr(dialogo_confirmacion, "open", True),
                page.update()
            )
        )

        contenido = ft.Column(
            controls=[
                resumen_operacion,
                boton_cancelar,
                ft.Divider(),
                ft.Text(
                    "MOVIMIENTOS REGISTRADOS",
                    size=18,
                    weight=ft.FontWeight.BOLD
                ),
                ft.Container(
                    content=ft.Column(
                        controls=[
                            cabecera_movimientos,
                            ft.Container(height=5),
                            ft.ListView(
                                controls=controles_movimientos,
                                expand=True,
                                spacing=5
                            )
                        ],
                        expand=True,
                        spacing=0
                    ),
                    expand=True
                )
            ],
            expand=True,
            spacing=15
        )

        page.add(
            ft.AppBar(
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK_ROUNDED,
                    icon_color=ft.Colors.BLACK,
                    on_click=pantalla_operaciones_pendientes
                ),
                title=ft.Text(
                    f"DETALLE · FOLIO {op.get('folio_ticket')}",
                    size=20,
                    weight=ft.FontWeight.BOLD
                ),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[
                    ft.Container(
                        content=ft.Image(src="Tronix_1.png", height=50),
                        padding=ft.Padding.only(right=15)
                    )
                ]
            ),
            ft.Divider(),
            ft.Container(
                content=contenido,
                padding=10,
                expand=True
            )
        )

        page.update()


    def pantalla_auditoria(
        e=None,
        viene_de_notif=False,
        id_auditoria_objetivo=None,
        id_notificacion_objetivo=None
    ):
        inicio_medicion_auditoria = time.perf_counter()

        page.controls.clear()
        contenedor_tabla_auditoria = ft.Column(expand=True)

        lista_auditoria_ref = ft.Ref[ft.ListView]()

        mediciones_auditoria = {
            "alturas": {},
            "indice_objetivo": None,
            "scroll_realizado": False
        }

        lista_auditoria_ref = ft.Ref[ft.ListView]()

        DESCRIPCIONES_TABLAS = {
            "Todos": "Todas las modificaciones hechas en las configuraciones del sistema.",
            "usuarios_sistema": "Registro de personal operativo: Altas, bajas y modificaciones de credenciales, roles y áreas.",
            "familias_producto": "Catálogo de familias: Categorías principales de productos y sus unidades de medida (BMS, Cargadores, Cables, etc.).",
            "caracteristicas_producto": "Catálogo de Características: Propiedades dinámicas permitidas en el sistema (Marca, Modelo, Celdas, Voltaje, Corriente, etc.).",
            "familia_caracteristicas": "Relaciones entre familias y características permitidas.",            
            "diccionario_tokens": "Diccionario global de tokens utilizado para traducir bloques de texto.",
            "patrones_token": "Almacén de expresiones regulares configuradas para deducir automáticamente atributos numéricos como celdas o pines.",
            "reglas_calculo_caracteristica": "Reglas matemáticas que automatizan cálculos técnicos.",
            "reglas_id_familia": "Reglas de contexto que definen qué propiedades y formatos son obligatorios o permitidos para el código de barras de cada familia.",
            "token_componentes": "Matriz de descomposición de tokens compuestos.",
            "token_familia": "Configuración de interpretación contextual: Define qué significa un texto de acuerdo a la familia específica del artículo.",
            "quimicas_inventario": "Catálogo de químicas autorizadas: Registra las altas, bajas y modificaciones de celdas admitidas.",
            "ubicaciones_inventario": "Catálogo de distribución física: Administra el registro de racks, pasillos y estantes del almacén.",
            "almacenes_inventario": "Catálogo de almacenes: Administra los almacenes disponibles para registrar movimientos.",
            "configuracion_minimos_stock": "Catálogo de las alertas de stock mínimo y crítico.",
            "configuracion_minimos_tipos": "Tipos de producto asociados a cada alerta de stock mínimo y crítico.",
            "exclusiones_alertas_producto": "Catálogo de productos excluidos de las alertas de stock.",
            "celdas.catalogo_quimicas": "Catálogo de químicas admitidas en el inventario de celdas.",
            "celdas.catalogo_tam": "Catálogo de tamaños permitidos por química en el inventario de celdas.",
            "celdas.celdas_inventario": "Modificaciones y rechazos registrados en el inventario individual de celdas."
        }

        txt_descripcion_tabla = ft.Text(
            DESCRIPCIONES_TABLAS["Todos"],
            size=14,
            color=ft.Colors.GREY_700,
            italic=True,
            weight=ft.FontWeight.W_400
        )

        
        def al_cambiar_filtros(evt):
            actualizar_tabla_auditoria()

        dropdown_tabla = ft.Dropdown(
            value="Todos",
            label="Filtrar por Tabla",
            width=260,
            options=[
                ft.dropdown.Option(key="Todos", text="Todos"),
                *[
                    ft.dropdown.Option(
                        key=t,
                        text=TITULOS_TABLAS.get(
                            t,
                            t.replace("_", " ").title()
                        )
                    )
                    for t in [
                        "usuarios_sistema",
                        "familias_producto",
                        "familia_caracteristicas",
                        "caracteristicas_producto",
                        "diccionario_tokens",
                        "patrones_token",
                        "reglas_calculo_caracteristica",
                        "reglas_id_familia",
                        "token_componentes",
                        "token_familia",
                        "quimicas_inventario",
                        "ubicaciones_inventario",
                        "almacenes_inventario",
                        "configuracion_minimos_stock",
                        "configuracion_minimos_tipos",
                        "exclusiones_alertas_producto",
                        "celdas.catalogo_quimicas",
                        "celdas.catalogo_tam",
                        "celdas.celdas_inventario"
                    ]
                ]
            ],
            on_select=al_cambiar_filtros
        )

        dropdown_accion = ft.Dropdown(
            value="Todos",
            label="Filtrar por Acción",
            width=200,
            options=[
                ft.dropdown.Option(key="Todos", text="Todos"),
                ft.dropdown.Option(key="CREAR", text="CREAR"),
                ft.dropdown.Option(key="MODIFICAR", text="MODIFICAR"),
                ft.dropdown.Option(key="ACTIVAR", text="ACTIVAR"),
                ft.dropdown.Option(key="DESACTIVAR", text="DESACTIVAR")
            ],
            on_select=al_cambiar_filtros
        )

        async def desplazar_auditoria():
            lista = lista_auditoria_ref.current

            if lista is not None:
                await lista.scroll_to(
                    scroll_key="objetivo_auditoria",
                    duration=500,
                    curve=ft.AnimationCurve.EASE_IN_OUT
                )


        def registrar_altura_fila_auditoria(e, indice_fila):

            indice_objetivo = mediciones_auditoria["indice_objetivo"]

            if indice_objetivo is None:
                return

            if indice_fila != indice_objetivo:
                return

            if mediciones_auditoria["scroll_realizado"]:
                return

            mediciones_auditoria["scroll_realizado"] = True

            page.run_task(desplazar_auditoria)

        def actualizar_tabla_auditoria():

            tabla_sel = dropdown_tabla.value
            accion_sel = dropdown_accion.value

            txt_descripcion_tabla.value = DESCRIPCIONES_TABLAS.get(tabla_sel, "")
            
            query = 'SELECT * FROM public.vista_auditoria WHERE 1=1'
            params = []

            if id_notificacion_objetivo is not None:

                if id_auditoria_objetivo is None:
                    pantalla_notificaciones()
                    return
            
            if tabla_sel != "Todos":
                query += ' AND tabla_afectada = %s'
                params.append(tabla_sel)
                
            if accion_sel != "Todos":
                query += ' AND accion = %s'
                params.append(accion_sel)
                
            query += ' ORDER BY fecha DESC, hora DESC, id_auditoria DESC LIMIT 100;'
            registros = ejecutar_consulta(query, tuple(params) if params else None, retorno=True)

            indice_objetivo = None

            if id_notificacion_objetivo is not None:

                if not registros:
                    pantalla_notificaciones()
                    return

                indice_objetivo = next(
                    (
                        i for i, reg in enumerate(registros)
                        if reg.get("id_auditoria") == id_auditoria_objetivo
                    ),
                    None
                )

            controles_renglones = []

            mediciones_auditoria["alturas"] = {}
            mediciones_auditoria["indice_objetivo"] = indice_objetivo
            mediciones_auditoria["scroll_realizado"] = False
            
            w_user, w_acc, w_tab, w_reg, w_desc, w_json, w_fec, w_hr = 80, 100, 130, 125, 340, 220, 100, 75

            cabecera_fija_auditoria = ft.Container(
                bgcolor=ft.Colors.BLUE_50,
                padding=ft.Padding(left=15, right=15, top=12, bottom=12),
                border_radius=5,
                content=ft.Row(
                    controls=[
                        ft.Text("Usuario", width=w_user, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Acción", width=w_acc, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Tabla Afectada", width=w_tab, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Registro", width=w_reg, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Descripción del Cambio", width=w_desc, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Datos Anteriores", width=w_json, weight=ft.FontWeight.BOLD, size=14), 
                        ft.Text("Datos Nuevos", width=w_json, weight=ft.FontWeight.BOLD, size=14),    
                        ft.Text("Fecha", width=w_fec, weight=ft.FontWeight.BOLD, size=14),
                        ft.Text("Hora", width=w_hr, weight=ft.FontWeight.BOLD, size=14)
                    ]
                )
            )

            if registros and len(registros) > 0:
                for reg in registros:
                    v_usr = str(reg.get("id_usuario") if reg.get("id_usuario") else "Sistema")
                    v_acc = str(reg.get("accion", "")).upper()

                    tabla_real = str(reg.get("tabla_afectada", ""))
                    v_tab = TITULOS_TABLAS.get(
                        tabla_real,
                        tabla_real.replace("_", " ").title()
                    )

                    v_reg = str(reg.get("id_registro_afectado") if reg.get("id_registro_afectado") else "N/A")

                    v_desc = str(reg.get("descripcion", ""))
                    if tabla_real:
                        v_desc = v_desc.replace(tabla_real, v_tab)

                    f_obj = reg.get("fecha")
                    h_obj = reg.get("hora")
                    f_str = f_obj.strftime("%Y-%m-%d") if hasattr(f_obj, 'strftime') else str(f_obj)
                    h_str = h_obj.strftime("%H:%M:%S") if hasattr(h_obj, 'strftime') else str(h_obj)

                    v_old_json = str(reg.get("datos_anteriores") if reg.get("datos_anteriores") else "{}")
                    v_new_json = str(reg.get("datos_nuevos") if reg.get("datos_nuevos") else "{}")

                    import re
                    v_old_json = v_old_json.replace("{", "").replace("}", "").replace("'", "").replace(", ", "\n").strip()
                    v_new_json = v_new_json.replace("{", "").replace("}", "").replace("'", "").replace(", ", "\n").strip()

                    color_accion = ft.Colors.BLUE_800
                    if v_acc in ['ACTIVAR', 'CREAR']:
                        color_accion = ft.Colors.GREEN_700
                    elif v_acc == 'DESACTIVAR':
                        color_accion = ft.Colors.ORANGE_800

                    es_objetivo = (
                        id_auditoria_objetivo is not None
                        and reg.get("id_auditoria") == id_auditoria_objetivo
                    )

                    numero_fila = len(controles_renglones) // 2

                    fila_auditoria = ft.Container(
                        key=ft.ScrollKey("objetivo_auditoria") if es_objetivo else None,
                        bgcolor=ft.Colors.BLUE_50 if es_objetivo else None,
                        border_radius=2 if es_objetivo else 0,
                        animate=ft.Animation(1000, ft.AnimationCurve.EASE_IN_OUT),
                        padding=ft.Padding(left=15, right=15, top=10, bottom=10),
                        content=ft.Row(
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(v_usr, width=w_user, size=12),
                                ft.Text(v_acc, width=w_acc, size=12, weight=ft.FontWeight.BOLD, color=color_accion),
                                ft.Text(v_tab, width=w_tab, size=12, font_family="Courier"),
                                ft.Text(v_reg, width=w_reg, size=12),
                                ft.Text(v_desc, width=w_desc, size=12),
                                ft.Text(v_old_json, width=w_json, size=12, color=ft.Colors.GREY_700, font_family="Courier", max_lines=None),
                                ft.Text(v_new_json, width=w_json, size=12, color=ft.Colors.GREY_700, font_family="Courier", max_lines=None),
                                ft.Text(f_str, width=w_fec, size=12),
                                ft.Text(h_str[:5], width=w_hr, size=12)
                            ]
                        )
                    )
                    controles_renglones.append(fila_auditoria)

                    if es_objetivo:
                        page.run_task(desplazar_auditoria)
                        page.run_task(desvanecer_resaltado, fila_auditoria)

                    controles_renglones.append(ft.Divider(height=1, thickness=1, color=ft.Colors.GREY_300))
            else:
                controles_renglones.append(
                    ft.Container(
                        content=ft.Text("No se registran cambios administrativos.", size=15, color=ft.Colors.GREY_600),
                        padding=40,
                        alignment=ft.Alignment(0, 0)
                    )
                )

            lista_auditoria = ft.ListView(
                ref=lista_auditoria_ref,
                controls=controles_renglones,
                expand=True,
                spacing=5,
                build_controls_on_demand=False,
                cache_extent=3000
            )

            contenedor_tabla_auditoria.controls.clear()
            contenedor_tabla_auditoria.controls.extend([
                cabecera_fija_auditoria,
                ft.Container(height=5),
                lista_auditoria
            ])

            page.update()


        def regresar_auditoria(evt):
            if viene_de_notif:
                pantalla_notificaciones() 
            else:
                pantalla_menu()        
            page.update()

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=regresar_auditoria),
                title=ft.Text("HISTORIAL DE CONFIGURACIONES", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[ft.Container(content=ft.Image(src="Tronix_1.png", height=50), padding=ft.Padding.only(right=15))]
            ),
            ft.Row(
                controls=[
                    dropdown_tabla, 
                    dropdown_accion,
                    ft.Button(
                        "Configurar tablas", icon=ft.Icons.SETTINGS_OUTLINED, on_click=lambda _: pantalla_configurar(), tooltip="Modificar tablas de inventario",
                        bgcolor=ft.Colors.BLUE_50, color=ft.Colors.BLUE_900, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=20
            ),
            ft.Divider(),
            ft.Container(content=txt_descripcion_tabla, padding=ft.Padding.only(left=15, right=15, bottom=10)),
            contenedor_tabla_auditoria
        )
        actualizar_tabla_auditoria()


    def pantalla_configurar(
        e=None,
        tabla_defecto=None,
        viene_de_notif=False,
        id_configuracion_objetivo=None,
        id_notificacion_objetivo=None,
        id_producto_exclusion_objetivo=None,
        id_quimica_exclusion_objetivo=None
    ):
        page.controls.clear()
        
        METADATOS_TABLAS = {
            "usuarios_sistema": {
                "pk": "id_usuario", "descr": "Catálogo de personal operativo: Credenciales, roles y áreas.",
                "campos": [
                    {"col": "username", "label": "Nombre de Usuario", "req": True, "type": "TEXTO", "hint": "Ej. speed03"},
                    {"col": "nombre_completo", "label": "Nombre Completo", "req": True, "type": "TEXTO", "hint": "Ej. Speedy Gonzales"},
                    {"col": "area", "label": "Área / Departamento", "req": True, "type": "TEXTO", "hint": "Ej. Almacén"},
                    {"col": "rol", "label": "Rol de Seguridad", "req": True, "type": "TEXTO", "hint": "Operador"},
                    {"col": "codigo_tarjeta", "label": "Código de Tarjeta RFID", "req": False, "type": "TEXTO", "hint": "Ej. speedtarjeta123"}, 
                    {"col": "password_web_hash", "label": "Contraseña", "req": True, "type": "TEXTO", "hint": "Ej. Letras, números y/o símbolos"},
                    {"col": "password_tarjeta_hash", "label": "PIN de Seguridad Tarjeta", "req": True, "type": "TEXTO", "hint": "Ej. Clave corporativa"},
                    {"col": "pin_admin_hash", "label": "PIN Autorización Admin (Solo Administradores)", "req": False, "type": "TEXTO", "hint": "Diferente a contraseña y PIN tarjeta"}
                ]
            },
            "familias_producto": {
                "pk": "id_familia", "descr": "Catálogo de familias y sus unidades de medida.",
                "campos": [
                    {"col": "codigo_familia", "label": "Código Familia (Primeras 3 Letras)", "req": True, "type": "TEXTO", "hint": "Ej. EQL"},
                    {"col": "nombre_familia", "label": "Nombre de la Familia", "req": True, "type": "TEXTO", "hint": "Ej. Ecualizador"},
                    {"col": "unidad", "label": "Unidad de Medida", "req": True, "type": "TEXTO", "hint": "PIEZA o METRO"},
                    {"col": "descripcion", "label": "Descripción", "req": True, "type": "TEXTO", "hint": "Ej. Ecualizadores de baterías"}
                ]
            },
            "caracteristicas_producto": {
                "pk": "id_caracteristica", "descr": "Características y propiedades dinámicas permitidas.",
                "campos": [
                    {"col": "codigo_caracteristica", "label": "Característica o Propiedad", "req": True, "type": "TEXTO", "hint": "Ej. VOLTAJE"},
                    {"col": "nombre_caracteristica", "label": "Nombre Mostrado", "req": True, "type": "TEXTO", "hint": "Ej. Voltaje"},
                    {"col": "tipo_dato", "label": "Tipo de Dato", "req": True, "type": "TEXTO", "hint": "TEXTO o NUMERO"},
                    {"col": "descripcion", "label": "Descripción", "req": True, "type": "TEXTO", "hint": "Ej. Voltaje del producto"}
                ]
            },
            "familia_caracteristicas": {
                "pk": "id_familia_caracteristica", "descr": "Relaciones que determinan las características habilitadas para cada familia de productos.",
                "campos": [
                    {"col": "id_familia", "label": "Familia de Producto", "req": True, "type": "NUMERO", "hint": "Selecciona la familia de la lista"},
                    {"col": "id_caracteristica", "label": "Característica Permitida", "req": True, "type": "NUMERO", "hint": "Selecciona la característica de la lista"},
                    {"col": "prioridad", "label": "Prioridad",  "req": True,  "type": "NUMERO", "hint": "Ej. 1, 2, 3 (Nivel de orden)"},
                    {"col": "obligatorio", "label": "Es Obligatoria", "req": True, "type": "BOOLEANO", "hint": "Ej.True o False"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "quimicas_inventario": {
                "pk": "id_quimica", "descr": "Variantes de químicas autorizadas.",
                "campos": [{"col": "nombre_quimica", "label": "Tipo de Química", "req": True, "type": "TEXTO", "hint": "Ej. LiFeP04"},
                           {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "ubicaciones_inventario": {
                "pk": "id_ubicacion", "descr": "Racks, estantes y distribución física del almacén.",
                "campos": [{"col": "nombre_ubicacion", "label": "Nombre de la Ubicación", "req": True, "type": "TEXTO", "hint": "Ej. X-01-A"}]
            },
            "almacenes_inventario": {
                "pk": "id_almacen",
                "descr": "Almacenes físicos disponibles para registrar movimientos.",
                "campos": [
                    {"col": "nombre_almacen", "label": "Nombre del Almacén", "req": True, "type": "TEXTO", "hint": "Ej. TXT-Z01"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "reglas_calculo_caracteristica": {
                "pk": "id_regla_calculo", "descr": "Reglas de automatización matemática.",
                "campos": [
                    {"col": "id_familia", "label": "Familia de Producto Afectada", "req": True, "type": "NUMERO", "hint": "Selecciona la familia de la lista"},
                    {"col": "id_caracteristica_origen", "label": "Propiedad de Origen", "req": True, "type": "NUMERO", "hint": "Propiedad que se va a operar"},
                    {"col": "operacion", "label": "Operación Matemática", "req": True, "type": "TEXTO", "hint": "MULTIPLICAR, SUMAR, RESTAR o DIVIDIR"},
                    {"col": "valor_operacion", "label": "Factor Numérico", "req": True, "type": "NUMERO", "hint": "Ej. Número que se multiplicará, sumará, restará o dividirá"},
                    {"col": "id_caracteristica_destino", "label": "Propiedad de Destino", "req": True, "type": "NUMERO", "hint": "Propiedad que recibirá el cálculo"}
                ]
            },
            "diccionario_tokens": {
                "pk": "id_token", "descr": "Glosario base para traducir bloques de texto.",
                "campos": [
                    {"col": "codigo_token", "label": "Código Token", "req": True, "type": "TEXTO", "hint": "Ej. HI"},
                    {"col": "nombre_mostrado", "label": "Nombre Mostrado", "req": True, "type": "TEXTO", "hint": "Ej. Marca HI"},
                    {"col": "tipo_token", "label": "Clasificación o Tipo de Token", "req": True, "type": "TEXTO", "hint": "Selecciona la categoría de la lista"},
                    {"col": "descripcion", "label": "Descripción", "req": True, "type": "TEXTO", "hint": "Ej. Marca de BMS"}
                ]
            },
            "patrones_token": {
                "pk": "id_patron", "descr": "Expresiones regulares para deducir automáticamente atributos numéricos.",
                "campos": [
                    {"col": "nombre_patron", "label": "Nombre del Patrón", "req": True, "type": "TEXTO", "hint": "Ej. Número de Celdas"},
                    {"col": "expresion_regular", "label": "Expresión RegEx", "req": True, "type": "TEXTO", "hint": "Ej. ^([0-9]+)S$"},
                    {"col": "tipo_token", "label": "Clasificación", "req": True, "type": "TEXTO", "hint": "Selecciona la categoría de la lista"},
                    {"col": "sufijo_unidad", "label": "Sufijo o Unidad de Salida (Opcional)", "req": False, "type": "TEXTO", "hint": "Ej. g, W, A, V,  celdas"},
                    {"col": "descripcion", "label": "Descripción", "req": True, "type": "TEXTO", "hint": "Ej. Reconoce cantidades de celdas como 4S, 18S, etc."}
                ]
            },
            "reglas_id_familia": {
                "pk": "id_regla", "descr": "Reglas de contexto obligatorio de códigos para cada familia.",
                "campos": [
                    {"col": "id_familia", "label": "Familia de Producto", "req": True, "type": "NUMERO", "hint": "Selecciona la familia de la lista"},
                    {"col": "id_caracteristica", "label": "Propiedad Requerida", "req": True, "type": "NUMERO", "hint": "Selecciona el atributo de la lista"},
                    {"col": "prioridad", "label": "Prioridad de Evaluación", "req": True, "type": "NUMERO", "hint": "Ej. 1, 2, 3 (Nivel de orden)"},
                    {"col": "obligatorio", "label": "Es Obligatorio", "req": True, "type": "BOOLEANO", "hint": "Selecciona Sí o No"},
                    {"col": "permite_valor_libre", "label": "Permite Valor Libre", "req": True, "type": "BOOLEANO", "hint": "Selecciona Sí o No"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "token_componentes": {
                "pk": "id_token_componente", "descr": "Matriz de descomposición de tokens compuestos.",
                "campos": [
                    {"col": "codigo_compuesto", "label": "Código Compuesto", "req": True, "type": "TEXTO", "hint": "Ej. BTWF"},
                    {"col": "codigo_componente", "label": "Componente Atómico", "req": True, "type": "TEXTO", "hint": "Ej. BT"},
                    {"col": "prioridad", "label": "Prioridad de Extracción (Orden secuencial)", "req": True, "type": "NUMERO", "hint": "Ej. 1, 2, 3 (Nivel de orden)"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "token_familia": {
                "pk": "id_token_familia", "descr": "Define qué significa un texto de acuerdo a la familia específica del artículo.",
                "campos": [
                    {"col": "id_token", "label": "Token del Diccionario", "req": True, "type": "NUMERO", "hint": "Selecciona el token base de la lista"},
                    {"col": "id_familia", "label": "Familia de Producto", "req": True, "type": "NUMERO", "hint": "Selecciona la familia de la lista"},
                    {"col": "id_caracteristica", "label": "Propiedad Técnica", "req": False, "type": "NUMERO", "hint": "Selecciona el atributo de la lista"},
                    {"col": "tipo_interpretacion", "label": "Tipo de Interpretación (Categoría)", "req": True, "type": "TEXTO", "hint": "Ej. MARCA o TIPO"},
                    {"col": "prioridad", "label": "Prioridad de Evaluación", "req": True, "type": "NUMERO", "hint": "Ej. 1, 2, 3 (Nivel de orden)"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "configuracion_minimos_stock": {
                "pk": "id_configuracion", "descr": "Define las alertas de stock mínimo y crítico.",
                "campos": [
                    {"col": "stock_minimo_critico", "label": "Stock Mínimo Crítico", "req": True, "type": "NUMERO", "hint": "Ej. 0"},
                    {"col": "stock_minimo_alerta", "label": "Stock Mínimo de Alerta", "req": True, "type": "NUMERO", "hint": "Ej. 15"}
                ]
            },
            "exclusiones_alertas_producto": {
                "pk": "id_exclusion", "descr": "Define los productos que se excluirán de las alertas de stock.",
                "campos": [
                ]
            },
            "celdas.catalogo_quimicas": {
                "pk": "id_quimica",
                "descr": "Químicas permitidas para el registro individual de celdas.",
                "campos": [
                    {"col": "nombre_quimica", "label": "Nombre de la Química", "req": True, "type": "TEXTO", "hint": "Ej. LiFePO4"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            },
            "celdas.catalogo_tam": {
                "pk": "id_tamano",
                "descr": "Tamaños permitidos y su concordancia por química en el inventario de celdas.",
                "campos": [
                    {"col": "id_quimica", "label": "Química de Celda", "req": True, "type": "NUMERO", "hint": "Selecciona la química"},
                    {"col": "codigo_tamano", "label": "Código de Tamaño", "req": True, "type": "TEXTO", "hint": "Ej. 32140"},
                    {"col": "descripcion", "label": "Descripción", "req": False, "type": "TEXTO", "hint": "Descripción opcional"}
                ]
            }
        }

        tabla_activa = tabla_defecto if tabla_defecto else "usuarios_sistema"
        lbl_titulo_tabla = ft.Text("GESTIÓN: USUARIOS_SISTEMA", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_900)
        lbl_descr_tabla = ft.Text(METADATOS_TABLAS[tabla_activa]["descr"], size=14, color=ft.Colors.GREY_600, italic=True)
        panel_grid_datos = ft.Column(expand=True)

        buscador_exclusiones = ft.TextField(
            label="Buscar por ID de producto",
            width=300,
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            hint_text="Ej. BMS-12S30A",
            hint_style=ft.TextStyle(color=ft.Colors.GREY_400),
            visible=tabla_activa == "exclusiones_alertas_producto",
            on_submit=lambda _: cargar_cuadricula_datos()
        )

        fila_buscador_exclusiones = ft.Row(
            controls=[buscador_exclusiones]
        )

        dialogo_confirmacion = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmación de Estado"), 
            content=ft.Text("Procesando solicitud...") 
        )
        page.overlay.append(dialogo_confirmacion)


        def procesar_guardado_formulario(tabla, es_alta, pk_val=None, campos_inputs=None):
            valores_finales = {}
            error_formulario.value = ""

            if tabla == "exclusiones_alertas_producto":
                error_formulario.value = (
                    "Las exclusiones existentes solo pueden activarse o desactivarse."
                )
                page.update()
                return

            campos_inputs = campos_inputs or {}
            unidad_minimos = None

            if tabla == "configuracion_minimos_stock":
                res_unidad = ejecutar_consulta("""
                    SELECT f.unidad
                    FROM public.configuracion_minimos_stock cms
                    JOIN public.familias_producto f
                        ON f.id_familia = cms.id_familia
                    WHERE cms.id_configuracion = %s
                    AND f.activo = TRUE;
                """, (pk_val,), retorno=True)

                if not res_unidad:
                    error_formulario.value = (
                        "No se pudo determinar la unidad de medida de la familia."
                    )
                    page.update()
                    return

                unidad_minimos = str(res_unidad[0]["unidad"]).upper()

                if unidad_minimos not in ("PIEZA", "METRO"):
                    error_formulario.value = "La unidad de medida de la familia no es válida."
                    page.update()
                    return

            for col_name, ctrl in campos_inputs.items():
                if col_name == "_tipos_asociados":
                    continue
                if hasattr(ctrl, "error_text"):
                    ctrl.error_text = None

            for col_name, field_ctrl in campos_inputs.items():
                if col_name == "_tipos_asociados":
                    continue

                raw_value = (
                    field_ctrl.value
                    if field_ctrl.value is not None
                    else ""
                )
                val_limpio = str(raw_value).strip()

                meta_campo = next(
                    c for c in METADATOS_TABLAS[tabla]["campos"]
                    if c["col"] == col_name
                )

                if meta_campo["req"] and not val_limpio:
                    error_formulario.value = (
                        f"El campo '{meta_campo['label']}' es obligatorio."
                    )
                    page.update()
                    return

                if (
                    tabla == "configuracion_minimos_stock"
                    and col_name in (
                        "stock_minimo_critico",
                        "stock_minimo_alerta"
                    )
                ):
                    try:
                        cantidad = Decimal(val_limpio)

                        if not cantidad.is_finite() or cantidad < 0:
                            raise InvalidOperation

                        if unidad_minimos == "PIEZA":
                            if cantidad != cantidad.to_integral_value():
                                error_formulario.value = (
                                    f"El campo '{meta_campo['label']}' "
                                    "solo admite cantidades enteras porque "
                                    "la familia se mide en PIEZA."
                                )
                                page.update()
                                return

                            valores_finales[col_name] = int(cantidad)

                        else:
                            valores_finales[col_name] = cantidad

                    except (ValueError, InvalidOperation):
                        error_formulario.value = (
                            f"El campo '{meta_campo['label']}' debe ser "
                            "una cantidad numérica válida."
                        )
                        page.update()
                        return

                elif meta_campo["type"] == "NUMERO":
                    if val_limpio:
                        try:
                            if tabla == "reglas_calculo_caracteristica" and col_name == "valor_operacion":
                                num_dec = Decimal(val_limpio)
                                if not num_dec.is_finite():
                                    raise ValueError
                                valores_finales[col_name] = num_dec
                            else:
                                valores_finales[col_name] = int(val_limpio)
                        except (ValueError, InvalidOperation):
                            error_formulario.value = (
                                f"El campo '{meta_campo['label']}' debe ser numérico."
                            )
                            page.update()
                            return
                    else:
                        valores_finales[col_name] = None
                elif meta_campo["type"] == "BOOLEANO":
                    valores_finales[col_name] = val_limpio.lower() == "true"
                elif meta_campo["type"] == "TEXTO":
                    if tabla == "patrones_token" and col_name == "sufijo_unidad":
                        valores_finales[col_name] = raw_value if raw_value != "" else None
                    else:
                        valores_finales[col_name] = (
                            val_limpio if val_limpio else None
                        )

            if tabla in ("patrones_token", "diccionario_tokens") and "tipo_token" in valores_finales:
                res_car = ejecutar_consulta(
                    """
                    SELECT id_caracteristica
                    FROM public.caracteristicas_producto
                    WHERE codigo_caracteristica = %s AND activo = TRUE
                    LIMIT 1;
                    """,
                    (valores_finales["tipo_token"],),
                    retorno=True
                )
                valores_finales["id_caracteristica"] = res_car[0]["id_caracteristica"] if res_car else None

            if tabla == "token_familia" and "tipo_interpretacion" in valores_finales:
                res_car = ejecutar_consulta(
                    """
                    SELECT id_caracteristica
                    FROM public.caracteristicas_producto
                    WHERE codigo_caracteristica = %s AND activo = TRUE
                    LIMIT 1;
                    """,
                    (valores_finales["tipo_interpretacion"],),
                    retorno=True
                )
                if res_car and not valores_finales.get("id_caracteristica"):
                    valores_finales["id_caracteristica"] = res_car[0]["id_caracteristica"]



            if tabla == "configuracion_minimos_stock":
                if (
                    valores_finales["stock_minimo_critico"]
                    > valores_finales["stock_minimo_alerta"]
                ):
                    error_formulario.value = (
                        "El mínimo crítico no puede superar el mínimo de alerta."
                    )
                    page.update()
                    return

            if tabla == "reglas_calculo_caracteristica":
                if (
                    str(valores_finales.get("operacion", "")).upper() == "DIVIDIR"
                    and Decimal(str(valores_finales.get("valor_operacion", 0))) == 0
                ):
                    error_formulario.value = "El factor numérico no puede ser 0 cuando la operación es DIVIDIR."
                    page.update()
                    return

            dialogo_form_confirm = ft.AlertDialog(
                modal=True,
                title=ft.Text("Confirmar Datos"),
                content=ft.Text("Validando información...")
            )
            page.overlay.append(dialogo_form_confirm)

            accion_str = "crear" if es_alta else "modificar"
            frase_corta = (
                f"¿Seguro de {accion_str} el registro en la tabla {tabla}?"
            )

            def confirmar_guardado_final(_):
                conn = None
                cur = None

                try:
                    conn = psycopg2.connect(**DB_PARAMS)
                    cur = conn.cursor(
                        cursor_factory=extras.RealDictCursor
                    )

                    if sesion and sesion.id_usuario:
                        cur.execute(
                            "SELECT set_config('tronix.usuario_id', %s, true);",
                            (str(sesion.id_usuario),)
                        )

                    if tabla == "configuracion_minimos_stock":
                        if es_alta:
                            raise ValueError(
                                "No se permiten altas de configuraciones desde esta pantalla."
                            )

                        cur.execute("""
                            SELECT id_configuracion
                            FROM public.configuracion_minimos_stock
                            WHERE id_configuracion = %s
                            FOR UPDATE;
                        """, (pk_val,))

                        if not cur.fetchone():
                            raise ValueError(
                                "La configuración ya no existe."
                            )


                        cur.execute("""
                            UPDATE public.configuracion_minimos_stock
                            SET
                                stock_minimo_critico = %s,
                                stock_minimo_alerta = %s,
                                configurada = TRUE,
                                fecha_actualizacion = CURRENT_TIMESTAMP
                            WHERE id_configuracion = %s;
                        """, (
                            valores_finales["stock_minimo_critico"],
                            valores_finales["stock_minimo_alerta"],
                            pk_val
                        ))


                        cur.execute("""
                            SELECT public.evaluar_alertas_stock();
                        """)


                    elif es_alta:
                        if tabla == "usuarios_sistema":
                            raw_web = valores_finales["password_web_hash"]
                            raw_pin = valores_finales["password_tarjeta_hash"]

                            if not raw_web or not raw_pin:
                                raise ValueError(
                                    "La contraseña web y el PIN son obligatorios."
                                )

                            valores_finales["password_web_hash"] = (
                                generar_hash_credencial(raw_web)
                            )

                            valores_finales["password_tarjeta_hash"] = (
                                generar_hash_credencial(raw_pin)
                            )

                            raw_pin_admin = valores_finales.get("pin_admin_hash")
                            if str(valores_finales.get("rol", "")).strip().upper() == "ADMINISTRADOR":
                                if not raw_pin_admin:
                                    raise ValueError("Los usuarios ADMINISTRADOR deben tener un PIN de Autorización.")
                                if raw_pin_admin in (raw_web, raw_pin):
                                    raise ValueError("El PIN de Autorización debe ser diferente a la contraseña web y al PIN de tarjeta.")
                                valores_finales["pin_admin_hash"] = generar_hash_credencial(raw_pin_admin)
                            else:
                                valores_finales["pin_admin_hash"] = None



                        columnas_sql = ", ".join(
                            valores_finales.keys()
                        )
                        valores_sql = ", ".join(
                            ["%s"] * len(valores_finales)
                        )

                        tabla_sql = f'celdas."{tabla.split(".", 1)[1]}"' if tabla.startswith("celdas.") else f'public."{tabla}"'
                        cur.execute(
                            f'INSERT INTO {tabla_sql} '
                            f'({columnas_sql}) VALUES ({valores_sql});',
                            tuple(valores_finales.values())
                        )

                        if tabla == "familias_producto":
                            cod_fam = str(valores_finales["codigo_familia"]).strip().upper()
                            nom_fam = str(valores_finales["nombre_familia"]).strip()
                            cur.execute(
                                """
                                INSERT INTO public.diccionario_tokens
                                    (codigo_token, nombre_mostrado, tipo_token, descripcion, activo)
                                VALUES (%s, %s, 'PRODUCTO', %s, TRUE)
                                ON CONFLICT (codigo_token) DO UPDATE SET
                                    nombre_mostrado = EXCLUDED.nombre_mostrado,
                                    tipo_token = 'PRODUCTO',
                                    activo = TRUE;
                                """,
                                (cod_fam, nom_fam, f"Prefijo para {nom_fam.lower()}")
                            )

                    else:
                        pk_col = METADATOS_TABLAS[tabla]["pk"]

                        set_sql = ", ".join(
                            [f"{k} = %s" for k in valores_finales.keys()]
                        )

                        tabla_sql = f'celdas."{tabla.split(".", 1)[1]}"' if tabla.startswith("celdas.") else f'public."{tabla}"'
                        cur.execute(
                            f'UPDATE {tabla_sql} SET {set_sql} '
                            f'WHERE {pk_col} = %s;',
                            tuple(
                                list(valores_finales.values()) + [pk_val]
                            )
                        )


                    conn.commit()

                    dialogo_form_confirm.open = False
                    dialogo_formulario.open = False
                    page.update()
                    cargar_cuadricula_datos()

                except Exception as ex:
                    if conn:
                        conn.rollback()

                    print(
                        "Error al guardar el registro:",
                        type(ex).__name__
                    )

                    dialogo_form_confirm.content = ft.Text(
                        "No se pudo guardar el registro. "
                        "Verifique los datos e intente nuevamente.",
                        color=ft.Colors.RED_700
                    )
                    page.update()

                finally:
                    if cur:
                        cur.close()
                    if conn:
                        conn.close()

            dialogo_form_confirm.title = ft.Text(
                "Confirmar Operación",
                weight=ft.FontWeight.BOLD
            )
            dialogo_form_confirm.content = ft.Text(frase_corta)
            dialogo_form_confirm.actions = [
                ft.FilledButton(
                    "Confirmar",
                    bgcolor=ft.Colors.INDIGO_700,
                    on_click=confirmar_guardado_final
                ),
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda _: (
                        setattr(dialogo_form_confirm, "open", False),
                        page.update()
                    )
                )
            ]
            dialogo_form_confirm.open = True
            page.update()

        dialogo_formulario = ft.AlertDialog(
            modal=True,
            title=ft.Text("Formulario Técnico"),
            content=ft.Text("Cargando especificaciones...")
        )

        error_formulario = ft.Text("", color=ft.Colors.RED_700, size=13, weight=ft.FontWeight.W_500)

        def abrir_formulario_captura(es_alta, tabla, datos_actuales=None):
            campos_inputs = {}

            if not es_alta and tabla in [
                "configuracion_minimos_stock",
                "exclusiones_alertas_producto"
            ]:
                pk_col = METADATOS_TABLAS[tabla]["pk"]
                pk_actual = datos_actuales[pk_col]

                registro_bd = ejecutar_consulta(
                    f'SELECT * FROM public."{tabla}" '
                    f'WHERE {pk_col} = %s;',
                    (pk_actual,),
                    retorno=True
                )

                if not registro_bd:
                    return

                datos_actuales = registro_bd[0]

            if es_alta and tabla in [
                "configuracion_minimos_stock",
                "exclusiones_alertas_producto"
            ]:
                return

            lista_controles = []
            controles_tipos = []
            
            titulo_modal = f"CREAR REGISTRO EN {tabla.upper()}" if es_alta else f"MODIFICAR REGISTRO EN {tabla.upper()}"
            boton_txt = "Crear" if es_alta else "Modificar"
            
            error_formulario.value = ""
            campos_meta = METADATOS_TABLAS[tabla]["campos"]
            total_campos = len(campos_meta)

            for idx, campo in enumerate(campos_meta):
                col_name = campo["col"]

                if (
                    tabla == "usuarios_sistema"
                    and not es_alta
                    and col_name in (
                        "codigo_tarjeta",
                        "password_web_hash",
                        "password_tarjeta_hash",
                        "pin_admin_hash"
                    )
                ):
                    continue

                if tabla == "configuracion_minimos_stock" and col_name not in [
                    "stock_minimo_critico",
                    "stock_minimo_alerta"
                ]:
                    continue

                label_completo = campo["label"] 
                val_inicial = "" if es_alta else str(datos_actuales.get(col_name) if datos_actuales.get(col_name) is not None else "")
                
                if col_name == "id_familia":
                    res = ejecutar_consulta("SELECT id_familia, nombre_familia FROM public.familias_producto WHERE activo=True;", retorno=True)
                    tf = ft.Dropdown(
                        label=campo["label"],
                        options=[ft.dropdown.Option(text=r["nombre_familia"], key=str(r["id_familia"])) for r in res],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name == "tipo_token" and tabla == "patrones_token":
                    res_car = ejecutar_consulta(
                        """
                        SELECT codigo_caracteristica, nombre_caracteristica
                        FROM public.caracteristicas_producto
                        WHERE activo = TRUE AND codigo_caracteristica NOT IN ('QUIMICA', 'UNIDAD')
                        ORDER BY nombre_caracteristica ASC;
                        """,
                        retorno=True
                    )
                    opciones_din = [
                        ft.dropdown.Option(key=r["codigo_caracteristica"], text=f"{r['nombre_caracteristica']} ({r['codigo_caracteristica']})")
                        for r in (res_car or [])
                    ] + [ft.dropdown.Option(key="OTRO", text="Otro (OTRO)")]
                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=opciones_din,
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name in ["tipo_token", "tipo_interpretacion"]:
                    res_car = ejecutar_consulta(
                        """
                        SELECT codigo_caracteristica, nombre_caracteristica
                        FROM public.caracteristicas_producto
                        WHERE activo = TRUE AND codigo_caracteristica NOT IN ('QUIMICA', 'UNIDAD')
                        ORDER BY nombre_caracteristica ASC;
                        """,
                        retorno=True
                    )
                    opciones_din = (
                        [ft.dropdown.Option(key="PRODUCTO", text="Producto / Familia (PRODUCTO)")]
                        + [
                            ft.dropdown.Option(key=r["codigo_caracteristica"], text=f"{r['nombre_caracteristica']} ({r['codigo_caracteristica']})")
                            for r in (res_car or [])
                        ]
                        + [ft.dropdown.Option(key="OTRO", text="Otro (OTRO)")]
                    )
                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=opciones_din,
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                
                elif col_name == "id_caracteristica_origen":
                    query_origen = """
                        SELECT id_caracteristica, nombre_caracteristica 
                        FROM public.caracteristicas_producto 
                        WHERE activo=True AND tipo_dato IN ('NUMERO', 'DECIMAL');
                    """
                    res = ejecutar_consulta(query_origen, retorno=True)
                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=[ft.dropdown.Option(text=r["nombre_caracteristica"], key=str(r["id_caracteristica"])) for r in res],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name in ["id_caracteristica", "id_caracteristica_destino"]:
                    query_destino = "SELECT id_caracteristica, nombre_caracteristica FROM public.caracteristicas_producto WHERE activo=True;"
                    res = ejecutar_consulta(query_destino, retorno=True)
                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=[ft.dropdown.Option(text=r["nombre_caracteristica"], key=str(r["id_caracteristica"])) for r in res],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name == "id_token":
                    res = ejecutar_consulta("SELECT id_token, codigo_token FROM public.diccionario_tokens WHERE activo=True ORDER BY codigo_token ASC;", retorno=True)
                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=[
                            ft.dropdown.Option(
                                key=str(r["id_token"]).strip(), 
                                text=str(r["codigo_token"]).strip()
                            ) for r in res
                        ],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name == "id_quimica":
                    tabla_q_src = "celdas.catalogo_quimicas" if tabla.startswith("celdas.") else "public.quimicas_inventario"
                    res = ejecutar_consulta(f"""
                        SELECT id_quimica, nombre_quimica
                        FROM {tabla_q_src}
                        WHERE activo = TRUE
                        ORDER BY nombre_quimica;
                    """, retorno=True)


                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=[
                            ft.dropdown.Option(
                                text=r["nombre_quimica"],
                                key=str(r["id_quimica"])
                            ) for r in res
                        ],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )
                elif col_name == "id_producto":
                    res = ejecutar_consulta("""
                        SELECT id_producto, id_codigo
                        FROM public.productos
                        ORDER BY id_codigo;
                    """, retorno=True)

                    tf = ft.Dropdown(
                        label=campo["label"],
                        hint_text=campo["hint"],
                        options=[
                            ft.dropdown.Option(
                                text=r["id_codigo"],
                                key=str(r["id_producto"])
                            ) for r in res
                        ],
                        width=340,
                        value=val_inicial if val_inicial else None
                    )

                elif campo["type"] == "BOOLEANO":
                    tf = ft.Dropdown(
                        label=campo["label"],
                        options=[
                            ft.dropdown.Option(key="True", text="Sí"),
                            ft.dropdown.Option(key="False", text="No")
                        ],
                        width=340,
                        value=str(val_inicial) if val_inicial else "True"
                    )
                elif tabla == "caracteristicas_producto" and col_name == "tipo_dato":
                    tf = ft.Dropdown(
                        label=campo["label"],
                        options=[
                            ft.dropdown.Option("TEXTO"),
                            ft.dropdown.Option("NUMERO"),
                            ft.dropdown.Option("DECIMAL")
                        ],
                        width=340,
                        value=val_inicial.upper() if val_inicial else "TEXTO"
                    )
                elif tabla == "familias_producto" and col_name == "unidad":
                    tf = ft.Dropdown(
                        label=campo["label"],
                        options=[
                            ft.dropdown.Option("PIEZA"),
                            ft.dropdown.Option("METRO")
                        ],
                        width=340,
                        value=val_inicial.upper() if val_inicial else "PIEZA"
                    )
                elif tabla == "reglas_calculo_caracteristica" and col_name == "operacion":
                    tf = ft.Dropdown(
                        label=campo["label"],
                        options=[
                            ft.dropdown.Option("MULTIPLICAR"),
                            ft.dropdown.Option("SUMAR"),
                            ft.dropdown.Option("RESTAR"),
                            ft.dropdown.Option("DIVIDIR")
                        ],
                        width=340,
                        value=val_inicial.upper() if val_inicial else "MULTIPLICAR"
                    )

                else:
                    es_credencial = col_name in (
                        "codigo_tarjeta",
                        "password_web_hash",
                        "password_tarjeta_hash",
                        "pin_admin_hash"
                    )

                    tf = ft.TextField(
                        label=label_completo,
                        value=val_inicial,
                        hint_text=campo["hint"],
                        hint_style=ft.TextStyle(color=ft.Colors.GREY_400),
                        width=340,
                        password=es_credencial,
                        can_reveal_password=False
                    )

                    if tabla == "usuarios_sistema" and col_name == "pin_admin_hash":
                        tf.disabled = True

                
                campos_inputs[col_name] = tf
                lista_controles.append(tf)

            if tabla == "usuarios_sistema" and es_alta and "rol" in campos_inputs and "pin_admin_hash" in campos_inputs:
                def al_escribir_rol_usuario(evt):
                    es_admin = str(campos_inputs["rol"].value or "").strip().upper() == "ADMINISTRADOR"
                    campos_inputs["pin_admin_hash"].disabled = not es_admin
                    if not es_admin:
                        campos_inputs["pin_admin_hash"].value = ""
                    page.update()

                campos_inputs["rol"].on_change = al_escribir_rol_usuario



            if controles_tipos:
                lista_controles.extend(controles_tipos)

            if tabla == "usuarios_sistema" and not es_alta:
                def abrir_modal_restablecer_credenciales(_):
                    id_usuario_objetivo = datos_actuales["id_usuario"]
                    nombre_objetivo = datos_actuales.get("nombre_completo", "")

                    tf_nueva_pass_web = ft.TextField(
                        label="Nueva Contraseña Web (opcional)",
                        password=True,
                        can_reveal_password=True,
                        width=340,
                        prefix_icon=ft.Icons.PASSWORD_ROUNDED
                    )
                    tf_nuevo_pin_tarjeta = ft.TextField(
                        label="Nuevo PIN de Tarjeta (opcional)",
                        password=True,
                        can_reveal_password=True,
                        width=340,
                        prefix_icon=ft.Icons.CREDIT_CARD
                    )
                    tf_pin_autorizacion = ft.TextField(
                        label="PIN de Seguridad de Administrador",
                        password=True,
                        can_reveal_password=True,
                        width=340,
                        prefix_icon=ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED
                    )
                    txt_error_reset = ft.Text("", color=ft.Colors.RED_700, size=12, weight=ft.FontWeight.W_500)

                    def guardar_restablecimiento(_):
                        txt_error_reset.value = ""
                        nueva_web = (tf_nueva_pass_web.value or "").strip()
                        nuevo_pin = (tf_nuevo_pin_tarjeta.value or "").strip()
                        pin_admin = (tf_pin_autorizacion.value or "").strip()

                        if not pin_admin:
                            txt_error_reset.value = "Debes ingresar el PIN de seguridad de administrador."
                            page.update()
                            return

                        res_admin = ejecutar_consulta(
                            """
                            SELECT password_web_hash, password_tarjeta_hash, pin_admin_hash
                            FROM public.usuarios_sistema
                            WHERE id_usuario = %s AND activo = TRUE;
                            """,
                            (sesion.id_usuario,),
                            retorno=True
                        )
                        if not res_admin:
                            txt_error_reset.value = "No se pudo validar la sesión del administrador."
                            page.update()
                            return

                        admin_row = res_admin[0]
                        if (
                            verificar_hash_credencial(admin_row.get("password_web_hash"), pin_admin)
                            or verificar_hash_credencial(admin_row.get("password_tarjeta_hash"), pin_admin)
                        ):
                            txt_error_reset.value = "El PIN de seguridad debe ser diferente a tus contraseñas de acceso."
                            page.update()
                            return
                        
                        elif not verificar_hash_credencial(admin_row["pin_admin_hash"], pin_admin):
                            txt_error_reset.value = "PIN de seguridad de administrador incorrecto."
                            page.update()
                            return

                        res_obj = ejecutar_consulta(
                            """
                            SELECT password_web_hash, password_tarjeta_hash
                            FROM public.usuarios_sistema
                            WHERE id_usuario = %s;
                            """,
                            (id_usuario_objetivo,),
                            retorno=True
                        )
                        if not res_obj:
                            txt_error_reset.value = "No se encontró el usuario seleccionado."
                            page.update()
                            return

                        obj_row = res_obj[0]
                        cambia_web = bool(nueva_web) and not verificar_hash_credencial(obj_row.get("password_web_hash"), nueva_web)
                        cambia_pin = bool(nuevo_pin) and not verificar_hash_credencial(obj_row.get("password_tarjeta_hash"), nuevo_pin)

                        if not cambia_web and not cambia_pin:
                            txt_error_reset.value = "Debes ingresar un valor nuevo y diferente en al menos uno de los dos campos."
                            page.update()
                            return

                        if cambia_web and cambia_pin:
                            txt_error_reset.value = "Solo se permite restablecer una credencial a la vez (contraseña web o PIN de tarjeta)."
                            page.update()
                            return

                        if cambia_web:
                            ejecutar_consulta(
                                "UPDATE public.usuarios_sistema SET password_web_hash = %s WHERE id_usuario = %s;",
                                (generar_hash_credencial(nueva_web), id_usuario_objetivo)
                            )
                            desc_audit = f"Se restableció la contraseña web del usuario {nombre_objetivo}"
                        else:
                            ejecutar_consulta(
                                "UPDATE public.usuarios_sistema SET password_tarjeta_hash = %s WHERE id_usuario = %s;",
                                (generar_hash_credencial(nuevo_pin), id_usuario_objetivo)
                            )
                            desc_audit = f"Se restableció el PIN de tarjeta del usuario {nombre_objetivo}"

                        ejecutar_consulta(
                            """
                            UPDATE public.auditoria_sistema
                            SET descripcion = %s
                            WHERE id_auditoria = (
                                SELECT MAX(id_auditoria)
                                FROM public.auditoria_sistema
                                WHERE tabla_afectada = 'usuarios_sistema'
                                  AND id_registro_afectado = %s
                            );
                            """,
                            (desc_audit, id_usuario_objetivo)
                        )

                        dialogo_formulario.open = False
                        page.update()
                        cargar_cuadricula_datos()

                    dialogo_formulario.title = ft.Text(
                        f"Restablecer Credenciales: {nombre_objetivo}",
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.INDIGO_900
                    )
                    dialogo_formulario.content = ft.Container(
                        width=380,
                        height=330,
                        content=ft.ListView(
                            controls=[
                                ft.Text(
                                    "Solo puede editarse una credencial a la vez (deja la otra vacía o igual a la anterior).",
                                    size=12,
                                    color=ft.Colors.GREY_700
                                ),
                                tf_nueva_pass_web,
                                tf_nuevo_pin_tarjeta,
                                ft.Divider(height=8),
                                tf_pin_autorizacion,
                                txt_error_reset
                            ],
                            spacing=12
                        )
                    )
                    dialogo_formulario.actions = [
                        ft.FilledButton(
                            content=ft.Text("Confirmar Restablecimiento", color=ft.Colors.WHITE),
                            bgcolor=ft.Colors.ORANGE_800,
                            on_click=guardar_restablecimiento
                        ),
                        ft.TextButton(
                            "Cancelar",
                            on_click=lambda _: setattr(dialogo_formulario, "open", False) or page.update()
                        )
                    ]
                    page.update()

                lista_controles.append(
                    ft.OutlinedButton(
                        "Restablecer contraseña",
                        icon=ft.Icons.LOCK_RESET_ROUNDED,
                        width=340,
                        on_click=abrir_modal_restablecer_credenciales
                    )
                )




            lista_controles.append(ft.Divider(height=10, thickness=0))
            lista_controles.append(error_formulario) 
            dialogo_formulario.title = ft.Text(titulo_modal, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_900)
            dialogo_formulario.content = ft.Container(
                width=380, height=380,
                content=ft.ListView(controls=lista_controles, spacing=12)
            )

            pk_id_val = None if es_alta else datos_actuales[METADATOS_TABLAS[tabla]["pk"]]
            dialogo_formulario.actions = [
                ft.FilledButton(
                    content=ft.Text(boton_txt, color=ft.Colors.WHITE),
                    bgcolor=ft.Colors.GREEN_700 if es_alta else ft.Colors.INDIGO_700,
                    on_click=lambda _: procesar_guardado_formulario(tabla, es_alta, pk_id_val, campos_inputs)
                ),
                ft.TextButton("Cancelar", on_click=lambda _: setattr(dialogo_formulario, 'open', False) or page.update())
            ]

            page.dialog = dialogo_formulario
            dialogo_formulario.open = True
            page.update()

        def ejecutar_cambio_estado(tabla, pk_col, pk_val, campo_estado, nuevo_valor):
            tabla_sql = f'celdas."{tabla.split(".", 1)[1]}"' if tabla.startswith("celdas.") else f'public."{tabla}"'
            query = f'UPDATE {tabla_sql} SET {campo_estado} = %s WHERE {pk_col} = %s;'
            ejecutar_consulta(query, (nuevo_valor, pk_val))
            dialogo_confirmacion.open = False
            page.update()
            cargar_cuadricula_datos()

        def lanzar_alerta_estado(accion, tabla, pk_val):
            pk_col = METADATOS_TABLAS[tabla]["pk"]
            nuevo_val_bool = True if accion == "ACTIVAR" else False
            campo_update = "activo"
            
            frase_corta = f"¿Seguro de {accion.lower()} el registro con ID {pk_val} de la tabla {tabla}?"
            
            dialogo_confirmacion.title = ft.Text("Confirmación de Estado", weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_900)
            dialogo_confirmacion.content = ft.Text(frase_corta, size=15)
            dialogo_confirmacion.actions = [
                ft.FilledButton("Confirmar", bgcolor=ft.Colors.GREEN_700 if nuevo_val_bool else ft.Colors.ORANGE_800,
                                on_click=lambda _: ejecutar_cambio_estado(tabla, pk_col, pk_val, campo_update, nuevo_val_bool)),
                ft.TextButton("Cancelar", on_click=lambda _: setattr(dialogo_confirmacion, 'open', False) or page.update())
            ]
            dialogo_confirmacion.open = True
            page.update()

        def cargar_cuadricula_datos():
            nonlocal tabla_activa
            titulo_tabla = TITULOS_TABLAS.get(
                tabla_activa,
                tabla_activa.replace("_", " ").title()
            )
            lbl_titulo_tabla.value = f"GESTIÓN: {titulo_tabla.upper()}"
            lbl_descr_tabla.value = METADATOS_TABLAS[tabla_activa]["descr"]
            if tabla_activa == "reglas_calculo_caracteristica":
                query = """
                    SELECT 
                        r.id_regla_calculo AS id_regla_calculo,
                        f.nombre_familia AS familia,
                        co.nombre_caracteristica AS propiedad_origen,
                        r.operacion,
                        r.valor_operacion AS factor,
                        cd.nombre_caracteristica AS propiedad_destino,
                        r.activo
                    FROM public.reglas_calculo_caracteristica r
                    JOIN public.familias_producto f ON f.id_familia = r.id_familia
                    JOIN public.caracteristicas_producto co ON co.id_caracteristica = r.id_caracteristica_origen
                    JOIN public.caracteristicas_producto cd ON cd.id_caracteristica = r.id_caracteristica_destino;
                """
            elif tabla_activa == "familia_caracteristicas":
                query = """
                    SELECT
                        fc.id_familia_caracteristica,
                        f.nombre_familia AS familia,
                        c.nombre_caracteristica AS caracteristica,
                        fc.prioridad,
                        fc.obligatorio,
                        fc.descripcion,
                        fc.activo
                    FROM public.familia_caracteristicas fc
                    INNER JOIN public.familias_producto f
                        ON f.id_familia = fc.id_familia
                    INNER JOIN public.caracteristicas_producto c
                        ON c.id_caracteristica = fc.id_caracteristica
                    ORDER BY
                        f.nombre_familia,
                        fc.prioridad,
                        c.nombre_caracteristica;
                """
            elif tabla_activa == "configuracion_minimos_stock":
                query = """
                    SELECT
                        cms.id_configuracion,
                        f.nombre_familia AS familia,
                        STRING_AGG(
                            DISTINCT vc.nombre_valor,
                            ', ' ORDER BY vc.nombre_valor
                        ) AS tipos,
                        NULLIF(q.nombre_quimica, 'NO_ESPECIFICADA') AS quimica,
                        cms.stock_minimo_critico AS "CRITICO",
                        cms.stock_minimo_alerta AS "ALERTA"
                    FROM public.configuracion_minimos_stock cms
                    INNER JOIN public.familias_producto f
                        ON f.id_familia = cms.id_familia
                    INNER JOIN public.quimicas_inventario q
                        ON q.id_quimica = cms.id_quimica
                    LEFT JOIN public.configuracion_minimos_tipos cmt
                        ON cmt.id_configuracion = cms.id_configuracion
                    LEFT JOIN public.valores_caracteristica vc
                        ON vc.id_valor = cmt.id_valor_tipo
                    GROUP BY
                        cms.id_configuracion,
                        f.nombre_familia,
                        q.nombre_quimica,
                        cms.stock_minimo_critico,
                        cms.stock_minimo_alerta
                    ORDER BY cms.id_configuracion;
                """
            elif tabla_activa == "exclusiones_alertas_producto":
                query = """
                    SELECT
                        e.id_exclusion,
                        e.id_producto AS id_producto_ref,
                        e.id_quimica AS id_quimica_ref,
                        p.id_codigo AS producto,
                        NULLIF(q.nombre_quimica, 'NO_ESPECIFICADA') AS quimica,
                        e.activo
                    FROM public.exclusiones_alertas_producto e
                    INNER JOIN public.productos p
                        ON p.id_producto = e.id_producto
                    INNER JOIN public.quimicas_inventario q
                        ON q.id_quimica = e.id_quimica
                    ORDER BY e.id_exclusion;
                """
            elif tabla_activa == "reglas_id_familia":
                query = """
                    SELECT 
                        r.id_regla AS id_regla,
                        f.nombre_familia AS familia,
                        c.nombre_caracteristica AS propiedad,
                        r.prioridad,
                        r.obligatorio,
                        r.permite_valor_libre,
                        r.descripcion,
                        r.activo
                    FROM public.reglas_id_familia r
                    JOIN public.familias_producto f ON f.id_familia = r.id_familia
                    -- CORRECCIÓN AQUÍ (Cambiamos id_caracteristica_origen por id_caracteristica):
                    JOIN public.caracteristicas_producto c ON c.id_caracteristica = r.id_caracteristica;
                """
            elif tabla_activa == "token_familia":
                query = """
                    SELECT 
                        tf.id_token_familia AS id_token_familia,
                        dt.codigo_token AS token,
                        f.nombre_familia AS familia,
                        COALESCE(c.nombre_caracteristica, 'Sin Asignar') AS propiedad,
                        tf.tipo_interpretacion AS interpretacion,
                        tf.prioridad,
                        tf.descripcion,
                        tf.activo
                    FROM public.token_familia tf
                    JOIN public.diccionario_tokens dt ON dt.id_token = tf.id_token
                    JOIN public.familias_producto f ON f.id_familia = tf.id_familia
                    LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = tf.id_caracteristica;
                """
            elif tabla_activa =="token_componentes":
                query = """
                    SELECT 
                        id_token_componente,
                        codigo_compuesto,
                        codigo_componente,
                        prioridad,
                        descripcion,
                        activo
                    FROM public.token_componentes
                    ORDER BY codigo_compuesto ASC, prioridad ASC;
                """
            elif tabla_activa == "diccionario_tokens":
                query = "SELECT id_token, codigo_token, nombre_mostrado, tipo_token, descripcion, activo FROM public.diccionario_tokens;"
            elif tabla_activa == "patrones_token":
                query = "SELECT id_patron, nombre_patron, expresion_regular, tipo_token, sufijo_unidad, prioridad, descripcion, activo FROM public.patrones_token;"
            elif tabla_activa == "usuarios_sistema":
                query = """
                    SELECT
                        id_usuario,
                        username,
                        nombre_completo,
                        area,
                        rol,
                        activo
                    FROM public.usuarios_sistema
                    ORDER BY id_usuario;
                """
            elif tabla_activa == "quimicas_inventario":
                query = """
                    SELECT
                        id_quimica,
                        nombre_quimica,
                        descripcion,
                        activo
                    FROM public.quimicas_inventario
                    ORDER BY id_quimica;
                """
            elif tabla_activa == "almacenes_inventario":
                query = """
                    SELECT
                        id_almacen,
                        nombre_almacen,
                        descripcion,
                        activo
                    FROM public.almacenes_inventario
                    ORDER BY id_almacen;
                """
            elif tabla_activa == "celdas.catalogo_quimicas":
                query = """
                    SELECT
                        id_quimica,
                        nombre_quimica,
                        descripcion,
                        activo
                    FROM celdas.catalogo_quimicas
                    ORDER BY id_quimica;
                """
            elif tabla_activa == "celdas.catalogo_tam":
                query = """
                    SELECT
                        ct.id_tamano,
                        cq.nombre_quimica AS quimica_celda,
                        ct.codigo_tamano,
                        ct.descripcion,
                        ct.activo
                    FROM celdas.catalogo_tam ct
                    JOIN celdas.catalogo_quimicas cq ON cq.id_quimica = ct.id_quimica
                    ORDER BY cq.nombre_quimica, ct.codigo_tamano;
                """
            else:
                query = f'SELECT * FROM public."{tabla_activa}" LIMIT 50;'
                
            filas = ejecutar_consulta(query, retorno=True)

            if (
                tabla_activa == "exclusiones_alertas_producto"
                and id_producto_exclusion_objetivo is None
            ):
                termino = (buscador_exclusiones.value or "").strip().lower()

                if termino:
                    filas = [
                        f for f in (filas or [])
                        if termino in str(f.get("producto", "")).lower()
                    ]

            indice_objetivo = None

            if (
                tabla_activa == "configuracion_minimos_stock"
                and id_configuracion_objetivo is not None
            ):
                for i, registro in enumerate(filas or []):
                    if (
                        str(registro.get("id_configuracion"))
                        == str(id_configuracion_objetivo)
                    ):
                        indice_objetivo = i
                        break

            elif (
                tabla_activa == "exclusiones_alertas_producto"
                and id_producto_exclusion_objetivo is not None
                and id_quimica_exclusion_objetivo is not None
            ):
                for i, registro in enumerate(filas or []):
                    if (
                        str(registro.get("id_producto_ref"))
                        == str(id_producto_exclusion_objetivo)
                        and
                        str(registro.get("id_quimica_ref"))
                        == str(id_quimica_exclusion_objetivo)
                    ):
                        indice_objetivo = i
                        break

            if (
                (
                    tabla_activa == "configuracion_minimos_stock"
                    and id_configuracion_objetivo is not None
                )
                or
                (
                    tabla_activa == "exclusiones_alertas_producto"
                    and id_producto_exclusion_objetivo is not None
                    and id_quimica_exclusion_objetivo is not None
                )
            ):
                if indice_objetivo is None:
                    pantalla_notificaciones()
                    return


            if not filas or len(filas) == 0:
                panel_grid_datos.controls.clear()
                panel_grid_datos.controls.append(
                    ft.Container(
                        content=ft.Text("No hay registros almacenados en este catálogo.", size=15, italic=True, color=ft.Colors.GREY_600),
                        padding=30,
                        alignment=ft.Alignment(0, 0)
                    )
                )
                page.update()
                return 

            columnas_reales = [
                k for k in filas[0].keys()
                if k not in [
                    "password_web_hash",
                    "password_tarjeta_hash",
                    "fecha_creacion",
                    "ultimo_acceso",
                    "id_producto_ref",
                    "id_quimica_ref"
                ]
            ]

            pk_columna = METADATOS_TABLAS[tabla_activa]["pk"]

            def obtener_ancho_columna(nombre_col):
                n = str(nombre_col).lower()
                if nombre_col == pk_columna:
                    return 80
                if n in ["token", "codigo_token"]:
                    return 85
                if n in ["quimica", "factor", "nombre_ubicacion", "nombre_almacen", "prioridad", "tipo_dato", "username", "area", "critico", "alerta", "rol", "activo"]:
                    return 135
                if n in ["propiedad_origen", "tipos", "codigo_componente", "codigo_compuesto", "permite_valor_libre", "propiedad", "expresion_regular", "tipo_token", "nombre_mostrado", "operacion", "nombre_quimica", "obligatorio", "familia", "codigo_caracteristica", "codigo_familia", "nombre_familia"]:
                    return 155
                if n in ["producto", "interpretacion", "nombre_patron", "propiedad_destino", "caracteristica", "nombre_caracteristica", "unidad", "codigo_tarjeta", "nombre_completo"]:
                    return 170 
                if nombre_col == "descripcion":
                    return 210
                return 240    
            w_acc = 110


            controles_cabecera = []
            for col in columnas_reales:
                if col == pk_columna:
                    nombre_cabecera = "ID"
                else:
                    nombre_cabecera = ETIQUETAS_COLUMNAS.get(
                        col,
                        str(col).replace("_", " ").upper()
                    )

                controles_cabecera.append(
                    ft.Text(
                        nombre_cabecera,
                        weight=ft.FontWeight.BOLD,
                        size=14,
                        width=obtener_ancho_columna(col)
                    )
                )
                
            controles_cabecera.append(ft.Text("ACCIONES", weight=ft.FontWeight.BOLD, size=14, width=w_acc, color=ft.Colors.INDIGO_900))
            cabecera_maestra = ft.Row(controls=controles_cabecera, spacing=10)
            filas_datos = []

            for indice_fila, f in enumerate(filas):
                celdas_renglon = []
                v_pk_id = f[pk_columna]
                v_activo = f.get("activo", True)

                for col in columnas_reales:
                    valor = f[col]

                    if col == "activo":
                        if tabla_activa == "exclusiones_alertas_producto":
                            valor = "EXCLUIDO" if valor else "NO EXCLUIDO"
                        else:
                            valor = "ACTIVO" if valor else "INACTIVO"

                    celdas_renglon.append(
                        ft.Text(
                            str(valor if valor is not None else ""),
                            width=obtener_ancho_columna(col),
                            size=13
                        )
                    )

                opciones_menu = []
                if tabla_activa != "exclusiones_alertas_producto":
                    opciones_menu.append(
                        ft.PopupMenuItem(
                            content=ft.Row([
                                ft.Icon(ft.Icons.EDIT_NOTE_ROUNDED, color=ft.Colors.BLUE_800),
                                ft.Text("Modificar")
                            ], spacing=10),
                            on_click=lambda e, t=tabla_activa, r=dict(f): abrir_formulario_captura(False, t, r)
                        )
                    )

                if tabla_activa != "configuracion_minimos_stock":
                    if v_activo is True:
                        opciones_menu.append(
                            ft.PopupMenuItem(
                                content=ft.Row([
                                    ft.Icon(ft.Icons.TOGGLE_OFF_ROUNDED, color=ft.Colors.ORANGE_800),
                                    ft.Text("Desactivar")
                                ], spacing=10),
                                on_click=lambda e, t=tabla_activa, idx=v_pk_id: lanzar_alerta_estado("DESACTIVAR", t, idx)
                            )
                        )
                    else:
                        opciones_menu.append(
                            ft.PopupMenuItem(
                                content=ft.Row([
                                    ft.Icon(ft.Icons.TOGGLE_ON_ROUNDED, color=ft.Colors.GREEN_700),
                                    ft.Text("Activar")
                                ], spacing=10),
                                on_click=lambda e, t=tabla_activa, idx=v_pk_id: lanzar_alerta_estado("ACTIVAR", t, idx)
                            )
                        )

                celdas_renglon.append(
                    ft.Container(
                        content=ft.PopupMenuButton(items=opciones_menu, icon=ft.Icons.MORE_VERT_ROUNDED, tooltip="Acciones"),
                        width=w_acc, alignment=ft.Alignment(-1, 0)
                    )
                )

                es_objetivo = (
                    indice_objetivo is not None
                    and indice_fila == indice_objetivo
                )

                fila_configuracion = ft.Container(
                    key=(
                        ft.ScrollKey("objetivo_configuracion")
                        if es_objetivo
                        else None
                    ),
                    content=ft.Row(
                        controls=celdas_renglon,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10
                    ),
                    bgcolor=ft.Colors.BLUE_50 if es_objetivo else None,
                    border_radius=2 if es_objetivo else 0,
                    animate=ft.Animation(
                        1000,
                        ft.AnimationCurve.EASE_IN_OUT
                    ),
                    padding=6
                )

                filas_datos.append(fila_configuracion)

                if es_objetivo:
                    page.run_task(
                        desvanecer_resaltado,
                        fila_configuracion
                    )

                filas_datos.append(
                    ft.Divider(height=10, thickness=1, color=ft.Colors.GREY_300)
                )

            lista_vertical = ft.Column(
                controls=filas_datos,
                expand=True,
                spacing=0,
                scroll=ft.ScrollMode.AUTO
            )
            ancho_total_tabla = sum(obtener_ancho_columna(c) + 10 for c in columnas_reales) + w_acc + 40
            ancho_dinamico = ancho_total_tabla if ancho_total_tabla > 1150 else None
            
            contenido_tabla = ft.Column(
                controls=[
                    cabecera_maestra,
                    ft.Container(
                        height=2,
                        width=ancho_dinamico or 1150,
                        bgcolor=ft.Colors.INDIGO_900,
                    ),
                    lista_vertical
                ],
                width=ancho_dinamico, 
                spacing=0,
                expand=True
            )

            panel_grid_datos.controls.clear()
            panel_grid_datos.controls.append(
                ft.Container(
                    content=ft.Row(
                        controls=[contenido_tabla],
                        scroll="always",
                        expand=True
                    ),
                    height=530,
                    expand=True
                )
            )
            page.update()

            if indice_objetivo is not None:
                
                async def desplazar_configuracion():
                    await lista_vertical.scroll_to(
                        scroll_key="objetivo_configuracion",
                        duration=500,
                        curve=ft.AnimationCurve.EASE_IN_OUT
                    )

                page.run_task(desplazar_configuracion)


        def cambiar_tabla_activa(e):
            nonlocal tabla_activa
            tabla_activa = e.control.data

            buscador_exclusiones.value = ""
            buscador_exclusiones.visible = (
                tabla_activa == "exclusiones_alertas_producto"
            )

            panel_derecho.content.controls[0].controls[2].visible = (
                tabla_activa not in [
                    "configuracion_minimos_stock",
                    "exclusiones_alertas_producto"
                ]
            )

            cargar_cuadricula_datos()

        botones_navegacion = []
        for t_name in METADATOS_TABLAS.keys():
            botones_navegacion.append(
                ft.Container(
                    content=ft.TextButton(
                    content=ft.Text(
                        TITULOS_TABLAS.get(
                            t_name,
                            t_name.replace("_", " ").title()
                        )
                    ),
                        data=t_name, 
                        on_click=cambiar_tabla_activa,
                        style=ft.ButtonStyle(alignment=ft.Alignment(-1, 0))
                    ),
                    padding=ft.Padding.only(left=5),
                    width=240,
                    height=45
                )
            )

        menu_lateral = ft.Container(
            content=ft.Column(controls=botones_navegacion, spacing=4, scroll=ft.ScrollMode.ADAPTIVE),
            width=260,
            bgcolor=ft.Colors.GREY_50,
            border=ft.Border.only(right=ft.BorderSide(1, ft.Colors.GREY_300)),
            padding=10
        )

        panel_derecho = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                [lbl_titulo_tabla, lbl_descr_tabla],
                                spacing=4,
                                expand=True
                            ),
                            buscador_exclusiones,
                            ft.FilledButton(
                                content=ft.Text(
                                    "Crear Registro",
                                    color=ft.Colors.WHITE,
                                    weight=ft.FontWeight.W_500
                                ),
                                icon=ft.Icons.ADD_ROUNDED,
                                icon_color=ft.Colors.WHITE,
                                style=ft.ButtonStyle(
                                    bgcolor=ft.Colors.INDIGO_700,
                                    shape=ft.RoundedRectangleBorder(radius=8)
                                ),
                                visible=tabla_activa not in [
                                    "configuracion_minimos_stock",
                                    "exclusiones_alertas_producto"
                                ],
                                on_click=lambda e: abrir_formulario_captura(
                                    True, tabla_activa
                                )
                            )
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    ft.Divider(),
                    panel_grid_datos
                ],
                expand=True,
                spacing=15
            ),
            padding=20,
            expand=True
        )

        def accion_regresar_config(evt):
            if viene_de_notif:
                pantalla_notificaciones() 
            else:
                pantalla_auditoria()     
            page.update()

        page.add(
            ft.AppBar(
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK_ROUNDED, icon_color=ft.Colors.BLACK, on_click=accion_regresar_config),
                title=ft.Text("CONFIGURACIÓN DE CATÁLOGOS", size=24, weight=ft.FontWeight.BOLD),
                bgcolor=ft.Colors.TRANSPARENT,
                actions=[ft.Container(content=ft.Image(src="Tronix_1.png", height=50), padding=ft.Padding.only(right=15))]
            ),
            ft.Row(
                controls=[menu_lateral, panel_derecho],
                expand=True, spacing=0
            )
        )

        page.overlay.clear()
        page.overlay.extend([dialogo_confirmacion, dialogo_formulario])
        cargar_cuadricula_datos()
        page.update()


    pantalla_bienvenida()
    page.run_task(inicializar_escala_arranque)


if __name__ == "__main__":
    ft.run(main, assets_dir=os.path.join(BASE_DIR, "Recursos"))


