---CREAR LA BASE DE DATOS
CREATE DATABASE "Nombre_BaseDeDatos" --Escribir el nombre de su base de datos
    WITH 
    OWNER = postgres --Escribir su superuser de postgreSQL
    ENCODING = 'UTF8'
    CONNECTION LIMIT = -1;



---SECUENCIA DE FOLIOS AUTOMÁTICO PARA REGISTRAR LOS MOVIMIENTOS
CREATE SEQUENCE public.secuencia_folios_tronix --Nombres de tablas, secuencias y triggers pueden ser cambiados con revisión de llamadas
    START WITH 1
    INCREMENT BY 1
    NO MAXVALUE
	NO CYCLE;



---CREAR USUARIOS DEL SISTEMA CON DOBLE AUTENTICACIÓN 
CREATE TABLE public.usuarios_sistema (
    id_usuario SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_web_hash TEXT NOT NULL,
    codigo_tarjeta VARCHAR(100) UNIQUE,
    password_tarjeta_hash TEXT,
	pin_admin_hash TEXT,
    nombre_completo VARCHAR(150) NOT NULL,
    area VARCHAR(150) NOT NULL,
    rol VARCHAR(30) NOT NULL DEFAULT 'OPERADOR', --El rol default puede ser cambiado a otro que no sea operador
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ultimo_acceso TIMESTAMP,
	intentos_fallidos INTEGER NOT NULL DEFAULT 0,
	bloqueado_hasta TIMESTAMP,
	bloqueo_permanente BOOLEAN NOT NULL DEFAULT FALSE
);



---IMPEDIR ELIMINACIÓN FÍSICA DE USUARIOS
CREATE OR REPLACE FUNCTION public.impedir_eliminacion_usuario()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    RAISE EXCEPTION
        'Solo se permite la desactivación de usuarios, no su eliminación.';  --Mensajes de consola pueden ser cambiados u omitidos
END;
$function$;

CREATE TRIGGER trg_impedir_eliminacion_usuario
BEFORE DELETE
ON public.usuarios_sistema
FOR EACH ROW
EXECUTE FUNCTION public.impedir_eliminacion_usuario();

CREATE TRIGGER trg_impedir_truncate_usuarios
BEFORE TRUNCATE
ON public.usuarios_sistema
FOR EACH STATEMENT
EXECUTE FUNCTION public.impedir_eliminacion_usuario();



---CREAR EL CATÁLOGO DE FAMILIAS DE PRODUCTOS
CREATE TABLE public.familias_producto (
    id_familia SERIAL PRIMARY KEY,
    codigo_familia VARCHAR(20) UNIQUE NOT NULL,
    nombre_familia VARCHAR(150) NOT NULL,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    unidad VARCHAR(20) NOT NULL DEFAULT 'PIEZA' CHECK (unidad IN ('PIEZA', 'METRO'))
);

-- Familias iniciales de productos 
INSERT INTO public.familias_producto
    (codigo_familia, nombre_familia, descripcion, unidad)
VALUES
    ('EQL', 'Ecualizador',     'Ecualizadores de baterías',       'PIEZA'),
    ('BMS', 'BMS',             'Sistemas de gestión de baterías', 'PIEZA'),
    ('CDR', 'Cargador',        'Cargadores',                      'PIEZA'),
    ('CAB', 'Cable',           'Cables',                          'METRO'), 
    ('CON', 'Conector',        'Conectores',                      'PIEZA'),
    ('CAP', 'Capuchón',        'Capuchones',                      'PIEZA'),
    ('CTL', 'Controlador',     'Controladores',                   'PIEZA'),
    ('BOL', 'Bolsa',           'Bolsas de materiales',            'PIEZA'),
    ('BAS', 'Base',            'Bases para materiales',           'PIEZA'),
    ('FSH', 'Fishpaper',       'Fishpaper',                       'METRO'), 
    ('THF', 'Thermofit',       'Thermofit',                       'METRO'),
    ('DSP', 'Display',         'Displays',                        'PIEZA'),
    ('NIQ', 'Rollo de Niquel', 'Rollos de niquel',                'METRO'), 
    ('MOD', 'Módulo',          'Módulos',                         'PIEZA');



---DICCIONARIO DE PROPIEDADES DINÁMICAS PARA LOS PRODUCTOS 
CREATE TABLE public.caracteristicas_producto (
    id_caracteristica SERIAL PRIMARY KEY,
    codigo_caracteristica VARCHAR(30) UNIQUE NOT NULL,
    nombre_caracteristica VARCHAR(100) NOT NULL,
    tipo_dato VARCHAR(20) NOT NULL DEFAULT 'TEXTO',
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_tipo_dato_caracteristica
        CHECK (
            tipo_dato IN (
                'TEXTO',
                'NUMERO',
                'DECIMAL'
            )
        )
);

--Características iniciales de productos
INSERT INTO public.caracteristicas_producto
    (codigo_caracteristica, nombre_caracteristica, tipo_dato, descripcion)
VALUES
	('TIPO',         'Tipo',            'TEXTO',  'Tipo o variante del producto'),
	('MODELO',       'Modelo',          'TEXTO',  'Modelo del producto'),
	('MARCA',        'Marca',           'TEXTO',  'Marca del producto'),
	('CELDAS',       'Celdas',          'NUMERO', 'Número de celdas del producto'),
	('CORRIENTE',    'Corriente',       'TEXTO',  'Corriente nominal del producto'),
	('VOLTAJE',      'Voltaje',         'TEXTO',  'Voltaje del producto'),
	('PINES',        'Pines',           'NUMERO', 'Cantidad de pines del producto'),
	('CALIBRE',      'Calibre',         'TEXTO',  'Calibre del cable del producto'),
	('MEDIDA',       'Medida',          'TEXTO',  'Medida física del producto'),
	('ENTRADA',      'Entrada',         'TEXTO',  'Tipo de entrada, terminal o conexión del producto'),
	('ALIMENTACION', 'Alimentación',    'TEXTO',  'Tipo de alimentación o polaridad del producto'),
	('USO',          'Uso',             'TEXTO',  'Uso o compatibilidad del producto'),
	('EXTRAS',       'Extras',          'TEXTO',  'Características adicionales del producto'),
	('QUIMICA',      'Química',         'TEXTO',  'Química del producto'),
	('UNIDAD',       'Unidad de medida','TEXTO',  'Unidad con la que se mide el producto');



---ATRIBUTOS ESPECÍFICOS QUE APLICAN A CADA FAMILIA
CREATE TABLE public.familia_caracteristicas (
    id_familia_caracteristica SERIAL PRIMARY KEY,
    id_familia INTEGER NOT NULL,
    id_caracteristica INTEGER NOT NULL,
    prioridad INTEGER NOT NULL DEFAULT 1,
    obligatorio BOOLEAN NOT NULL DEFAULT FALSE,
	descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_familia_caracteristica_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE CASCADE,
    CONSTRAINT fk_familia_caracteristica_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_familia_caracteristica
        UNIQUE (id_familia, id_caracteristica),
    CONSTRAINT chk_prioridad_familia_caracteristica
        CHECK (prioridad > 0)
);

--Características permitidas por familia
INSERT INTO public.familia_caracteristicas
    (id_familia, id_caracteristica, prioridad, obligatorio)
SELECT f.id_familia, c.id_caracteristica, x.prioridad, x.obligatorio
FROM (
    VALUES
    --Ecualizadores
    ('EQL', 'MARCA',       1, FALSE),
    ('EQL', 'CELDAS',      2, FALSE),
    ('EQL', 'CORRIENTE',   3, FALSE),
    ('EQL', 'VOLTAJE',     4, FALSE),
    ('EQL', 'QUIMICA',     5, FALSE),
	('EQL', 'UNIDAD',      6, FALSE),

    --BMS
	('BMS', 'TIPO',        1, FALSE),
    ('BMS', 'MARCA',       2, FALSE),
    ('BMS', 'CELDAS',      3, FALSE),
    ('BMS', 'CORRIENTE',   4, FALSE),
    ('BMS', 'VOLTAJE',     5, FALSE),
    ('BMS', 'EXTRAS',      6, FALSE),
    ('BMS', 'QUIMICA',     7, FALSE),
	('BMS', 'UNIDAD',      8, FALSE),

    --Cargadores
	('CDR', 'MODELO',      1, FALSE),
    ('CDR', 'MARCA',       2, FALSE),
    ('CDR', 'VOLTAJE',     3, FALSE),
    ('CDR', 'CORRIENTE',   4, FALSE),
	('CDR', 'UNIDAD',      5, FALSE),

    --Cables
    ('CAB', 'TIPO',           1, FALSE),
    ('CAB', 'MARCA',          2, FALSE),
    ('CAB', 'PINES',          3, FALSE),
    ('CAB', 'CALIBRE',        4, FALSE),
    ('CAB', 'ALIMENTACION',   5, FALSE),
	('CAB', 'USO',            6, FALSE),
	('CAB', 'UNIDAD',         7, FALSE),

    --Conectores
    ('CON', 'TIPO',        1, FALSE),
    ('CON', 'MARCA',       2, FALSE),
	('CON', 'MEDIDA',      3, FALSE),
    ('CON', 'ENTRADA',     4, FALSE),
    ('CON', 'EXTRAS',      5, FALSE),
	('CON', 'UNIDAD',      6, FALSE),

    --Capuchones
    ('CAP', 'MARCA',       1, FALSE),
    ('CAP', 'ENTRADA',     2, FALSE),
    ('CAP', 'EXTRAS',      3, FALSE),
	('CAP', 'UNIDAD',      4, FALSE),

    --Controladores
    ('CTL', 'MODELO',      1, FALSE),
    ('CTL', 'MARCA',       2, FALSE),
    ('CTL', 'VOLTAJE',     3, FALSE),
    ('CTL', 'CORRIENTE',   4, FALSE),
    ('CTL', 'EXTRAS',      5, FALSE),
	('CTL', 'UNIDAD',      6, FALSE),

    --Bolsas
    ('BOL', 'TIPO',        1, FALSE),
    ('BOL', 'MARCA',       2, FALSE),
    ('BOL', 'ENTRADA',     3, FALSE),
	('BOL', 'UNIDAD',      4, FALSE),

    --Bases
    ('BAS', 'MARCA',       1, FALSE),
    ('BAS', 'USO',         2, FALSE),
	('BAS', 'UNIDAD',      3, FALSE),

    --Fishpaper
    ('FSH', 'MARCA',       1, FALSE),
    ('FSH', 'MEDIDA',      2, FALSE),
	('FSH', 'UNIDAD',      3, FALSE),

    --Thermofit
    ('THF', 'MARCA',       1, FALSE),
    ('THF', 'MEDIDA',      2, FALSE),
	('THF', 'UNIDAD',      3, FALSE),

    --Display
    ('DSP', 'MARCA',       1, FALSE),
    ('DSP', 'MEDIDA',      2, FALSE),
	('DSP', 'UNIDAD',      3, FALSE),

    --Rollo de níquel
    ('NIQ', 'MARCA',       1, FALSE),
    ('NIQ', 'MEDIDA',      2, FALSE),
	('NIQ', 'UNIDAD',      3, FALSE),

    --Módulos
    ('MOD', 'TIPO',        1, FALSE),
    ('MOD', 'MARCA',       2, FALSE),
    ('MOD', 'USO',         3, FALSE),
	('MOD', 'UNIDAD',      4, FALSE)
) AS x(codigo_familia, codigo_caracteristica, prioridad, obligatorio)
JOIN public.familias_producto f
    ON f.codigo_familia = x.codigo_familia
JOIN public.caracteristicas_producto c
    ON c.codigo_caracteristica = x.codigo_caracteristica;



---GLOSARIO DE TOKENS PARA INTERPRETAR LOS ATRIBUTOS 
CREATE TABLE public.diccionario_tokens (
    id_token SERIAL PRIMARY KEY,
    codigo_token VARCHAR(50) NOT NULL,
    nombre_mostrado VARCHAR(150) NOT NULL,
    tipo_token VARCHAR(30) NOT NULL,
    id_caracteristica INTEGER,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_diccionario_codigo_token
        UNIQUE (codigo_token),
    CONSTRAINT fk_diccionario_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
);

--Diccionario inicial de tokens
INSERT INTO public.diccionario_tokens
    (codigo_token, nombre_mostrado, tipo_token, descripcion)
VALUES
	--Productos
	('EQL', 'Ecualizador',     'PRODUCTO', 'Prefijo para ecualizadores'),
	('BMS', 'BMS',             'PRODUCTO', 'Prefijo para BMS'),
	('CDR', 'Cargador',        'PRODUCTO', 'Prefijo para cargadores'),
	('CAB', 'Cable',           'PRODUCTO', 'Prefijo para cables'),
	('CON', 'Conector',        'PRODUCTO', 'Prefijo para conectores'),
	('CAP', 'Capuchón',        'PRODUCTO', 'Prefijo para capuchones'),
	('CTL', 'Controlador',     'PRODUCTO', 'Prefijo para controladores'),
	('BOL', 'Bolsa',           'PRODUCTO', 'Prefijo para bolsas'),
	('BAS', 'Base',            'PRODUCTO', 'Prefijo para bases'),
	('FSH', 'Fishpaper',       'PRODUCTO', 'Prefijo para fishpaper'),
	('THF', 'Thermofit',       'PRODUCTO', 'Prefijo para thermofit'),
	('DSP', 'Display',         'PRODUCTO', 'Prefijo para displays'),
	('NIQ', 'Rollo de Niquel', 'PRODUCTO', 'Prefijo para rollos de niquel'),
	('MOD', 'Módulo',          'PRODUCTO', 'Prefijo para módulos'),
	
	--Tipos
	('SIL',  'Silicona',    'TIPO', 'Tipo silicona'),
	('BAL',  'Balanceador', 'TIPO', 'Tipo balanceador'),
	('PIN',  'Pines',       'TIPO', 'Tipo pines'),
	('BAN',  'Banana plug', 'TIPO', 'Tipo banana plug'),
	('AMA',  'Amarillo',    'TIPO', 'Tipo amarillo'),
	('BT',   'Bluetooth',   'TIPO', 'Tipo Bluetooth'),
	('WF',   'WiFi',        'TIPO', 'Tipo WiFi'),
	('GPS',  'GPS',         'TIPO', 'Tipo GPS'),
	('RED',  'Rojo',        'TIPO', 'Tipo rojo'),
	('BLUE', 'Azul',        'TIPO', 'Tipo azul'),
	
	--Marcas
	('DALY',   'DALY',   'MARCA', 'Marca de BMS, ecualizador, display y módulo'),
	('TRONIX', 'TRONIX', 'MARCA', 'Marca de productos varios'),
	('HI',     'HI',     'MARCA', 'Marca de BMS'),
	('HEYO',   'HEYO',   'MARCA', 'Marca de BMS'),
	('YAOREA', 'YAOREA', 'MARCA', 'Marca de bases'),
	('100B',   '100B',   'MARCA', 'Marca de módulo'),
	('MT30',   'MT30',   'MARCA', 'Marca de conector y capuchón'),
	('QS8',    'QS8',    'MARCA', 'Marca de conector y capuchón'),
	('QS8PS',  'QS8PS',  'MARCA', 'Marca de conector'),
	('QS8S',   'QS8S',   'MARCA', 'Marca de conector y capuchón'),
	('QS9L',   'QS9L',   'MARCA', 'Marca de conector'),
	('QS9LC',  'QS9LC',  'MARCA', 'Marca de capuchón'),
	('QS9S',   'QS9S',   'MARCA', 'Marca de conector'),
	('SKT',    'SKT',    'MARCA', 'Marca de controlador'),
	('TX90',   'TX90',   'MARCA', 'Marca de capuchón'),
	('XT60',   'XT60',   'MARCA', 'Marca de conector y capuchón'),
	('XT60E',  'XT60E',  'MARCA', 'Marca de conector y capuchón'),
	('XT60H',  'XT60H',  'MARCA', 'Marca de conector'),
	('XT90',   'XT90',   'MARCA', 'Marca de conector'),
	
	--Entradas
	('M', 'Macho',    'ENTRADA', 'Terminal o entrada macho'),
	('F', 'Hembra',   'ENTRADA', 'Terminal o entrada hembra'),
	
	--Alimentación
	('P', 'Positivo', 'ALIMENTACION', 'Polaridad positiva'),
	('N', 'Negativo', 'ALIMENTACION', 'Polaridad negativa'),
	
	--Usos
	('OHM', 'Óhmetro', 'USO', 'Uso o compatibilidad con óhmetro'),
	
	--Extras
	('CS', 'Con sensor',     'EXTRAS', 'Producto con sensor'),
	('SS', 'Sin sensor',     'EXTRAS', 'Producto sin sensor'),
	('CA', 'Con acelerador', 'EXTRAS', 'Producto con acelerador'),
	('SA', 'Sin acelerador', 'EXTRAS', 'Producto sin acelerador'),
	('CT', 'Con tornillo',   'EXTRAS', 'Producto con tornillo'),
	('ST', 'Sin tornillo',   'EXTRAS', 'Producto sin tornillo'),
	
	--Token compuesto de módulos
	('BTWFGPS', 'Bluetooth + WiFi + GPS', 'TIPO', 'Token compuesto para Bluetooth, WiFi y GPS');

--Relacionar tokens con características
UPDATE public.diccionario_tokens d
SET id_caracteristica = c.id_caracteristica
FROM public.caracteristicas_producto c
WHERE
 	(d.tipo_token = 'TIPO'        AND c.codigo_caracteristica = 'TIPO')
 OR (d.tipo_token = 'MARCA'       AND c.codigo_caracteristica = 'MARCA')
 OR (d.tipo_token = 'ENTRADA'     AND c.codigo_caracteristica = 'ENTRADA')
 OR (d.tipo_token = 'ALIMENTACION'AND c.codigo_caracteristica = 'ALIMENTACION')
 OR (d.tipo_token = 'USO'         AND c.codigo_caracteristica = 'USO')
 OR (d.tipo_token = 'EXTRAS'       AND c.codigo_caracteristica = 'EXTRAS');



---INTERPRETAR CADA FRAGMENTO SEGÚN SU CATEGORÍA 
CREATE TABLE public.reglas_id_familia (
    id_regla SERIAL PRIMARY KEY,
    id_familia INTEGER NOT NULL,
    id_caracteristica INTEGER NOT NULL,
    prioridad INTEGER NOT NULL DEFAULT 1,
    obligatorio BOOLEAN NOT NULL DEFAULT FALSE,
    permite_valor_libre BOOLEAN NOT NULL DEFAULT TRUE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    descripcion TEXT,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_regla_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE CASCADE,
    CONSTRAINT fk_regla_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_regla_familia_caracteristica
        UNIQUE (id_familia, id_caracteristica),
    CONSTRAINT chk_prioridad_regla
        CHECK (prioridad > 0)
);

--Reglas de contexto para patrones técnicos
INSERT INTO public.reglas_id_familia
    (id_familia, id_caracteristica, prioridad, obligatorio, permite_valor_libre, descripcion)
SELECT
    f.id_familia,
    c.id_caracteristica,
    x.prioridad,
    FALSE,
    TRUE,
    x.descripcion
FROM (
    VALUES
	--Reglas de tipo por familia
	('BMS', 'TIPO', 1, 'Permite reconocer tipo en BMS'),
	('CAB', 'TIPO', 1, 'Permite reconocer tipo en cables'),
	('CON', 'TIPO', 1, 'Permite reconocer tipo en conectores'),
	('BOL', 'TIPO', 1, 'Permite reconocer tipo en bolsas'),
	('MOD', 'TIPO', 1, 'Permite reconocer tipo en módulos'),

	--Reglas de modelo por familia
    ('CDR', 'MODELO', 1, 'Permite reconocer modelos de cargadores'),
    ('CTL', 'MODELO', 1, 'Permite reconocer modelos de controladores'),

	--Reglas de marca por familia
	('EQL', 'MARCA', 1, 'Permite marca en ecualizadores'),
    ('BMS', 'MARCA', 1, 'Permite marca en BMS'),
    ('CDR', 'MARCA', 1, 'Permite marca en cargadores'),
	('CAB', 'MARCA', 1, 'Permite marca en cables'),
	('CON', 'MARCA', 1, 'Permite marca en conectores'),
    ('CAP', 'MARCA', 1, 'Permite marca en capuchones'),
    ('CTL', 'MARCA', 1, 'Permite marca en controladores'),
	('BOL', 'MARCA', 1, 'Permite marca en bolsas'),
	('BAS', 'MARCA', 1, 'Permite marca en bases'),
	('FSH', 'MARCA', 1, 'Permite marca en fishpaper'),
    ('THF', 'MARCA', 1, 'Permite marca en thermofit'),
    ('DSP', 'MARCA', 1, 'Permite marca en display'),
    ('NIQ', 'MARCA', 1, 'Permite marca en rollo de níquel'),
    ('MOD', 'MARCA', 1, 'Permite marca en módulos'),

	--Reglas de celdas por familia
	('EQL', 'CELDAS',    1, 'Número de celdas detectado en el ID para ecualizadores'),
	('BMS', 'CELDAS',    1, 'Número de celdas detectado en el ID para BMS'),

	--Reglas de corriente por familia
	('EQL', 'CORRIENTE',    1, 'Corriente detectada en el ID para ecualizadores'),
	('BMS', 'CORRIENTE',    1, 'Corriente detectada en el ID para BMS'),
	('CDR', 'CORRIENTE',    2, 'Corriente detectada en el ID para cargadores'),
	('CTL', 'CORRIENTE',    2, 'Corriente detectada en el ID para controladores'),

	--Reglas de voltaje por familia
	('CDR', 'VOLTAJE',    1, 'Voltaje detectado en el ID para cargadores'),
	('CTL', 'VOLTAJE',    1, 'Voltaje detectado en el ID para controladores'),

	--Reglas de pines por familia
	('CAB', 'PINES',    1, 'Pines detectados en el ID para cables'),

	--Reglas de calibre por familia
	('CAB', 'CALIBRE',    1, 'Calibre detectado en el ID para cables'),

	--Reglas de medida por familia
	('CON', 'MEDIDA',    1, 'Medida detectada en el ID para conectores'),
	('FSH', 'MEDIDA',    1, 'Medida detectada en el ID para fishpaper'),
	('THF', 'MEDIDA',    1, 'Medida detectada en el ID para thermofit'),
	('DSP', 'MEDIDA',    1, 'Medida detectada en el ID para display'),
	('NIQ', 'MEDIDA',    1, 'Medida detectada en el ID para rollo de niquel'),

	--Reglas de entrada por familia
	('CON', 'ENTRADA',    1, 'Entrada detectada en el ID para conectores'),
	('CAP', 'ENTRADA',    1, 'Entrada detectada en el ID para capuchones'),
	('BOL', 'ENTRADA',    1, 'Entrada detectada en el ID para contenido de bolsas'),

	--Reglas de alimentación por familia
	('CAB', 'ALIMENTACION',    1, 'Polaridad detectada en el ID para cables'),

	--Reglas de uso por familia
	('CAB', 'USO',    1, 'Identifica compatibilidades con cables'),
	('BAS', 'USO',    1, 'Identifica compatibilidades con bases'),
	('MOD', 'USO',    1, 'Identifica compatibilidades con módulos'),

	--Reglas de extra por familia
    ('BMS', 'EXTRAS', 1, 'Permite extras a BMS'),
	('CON', 'EXTRAS', 1, 'Permite extras a conectores'),
    ('CAP', 'EXTRAS', 1, 'Permite extras a capuchones'),
    ('CTL', 'EXTRAS', 1, 'Permite extras a controladores')
) AS x(
    codigo_familia,
    codigo_caracteristica,
    prioridad,
    descripcion
)
JOIN public.familias_producto f
    ON f.codigo_familia = x.codigo_familia
JOIN public.caracteristicas_producto c
    ON c.codigo_caracteristica = x.codigo_caracteristica;



---EXPRESIONES PARA ENLAZAR LAS CATEGORÍAS CON SUS CARACTERÍSTICAS AUTOMÁTICAMENTE
CREATE TABLE public.patrones_token (
    id_patron SERIAL PRIMARY KEY,
    nombre_patron VARCHAR(100) NOT NULL,
    expresion_regular VARCHAR(200) NOT NULL,
    tipo_token VARCHAR(30) NOT NULL,
    id_caracteristica INTEGER,
    prioridad INTEGER NOT NULL DEFAULT 1,
	sufijo_unidad VARCHAR(30),
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_patron_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT chk_prioridad_patron
        CHECK (prioridad > 0)
);

--Registro de patrones técnicos
INSERT INTO public.patrones_token 
	(nombre_patron, expresion_regular, tipo_token, prioridad, sufijo_unidad, descripcion)
VALUES
	('Número de celdas',     '^([0-9]+)S$',    'CELDAS',    1, ' celdas',   'Reconoce cantidades de celdas como 4S, 18S, etc.'),
	('Corriente',            '^([0-9]+)A$',    'CORRIENTE', 1, 'A', 	    'Reconoce corrientes como 30A, 140A, etc.'),
	('Voltaje',              '^([0-9]+)V$',    'VOLTAJE',   1, 'V', 		'Reconoce voltajes como 12V, 24V, etc.'),
	('Medida en pulgadas',   '^([0-9.]+)IN$',  'MEDIDA',    1, ' pulgadas', 'Reconoce medidas como 4IN, 12.3IN, etc.'),
	('Medida en milímetros', '^([0-9./]+)MM$', 'MEDIDA',    1, ' mm', 		'Reconoce medidas como 65MM, 7/3.5MM, etc.'),
	('Número de pines',      '^([0-9]+)P$',    'PINES',     2, ' pines' 	'Reconoce cantidades de pines como 5P, 16P, etc.');

--Relacionar patrones con características
UPDATE public.patrones_token p
SET id_caracteristica = c.id_caracteristica
FROM public.caracteristicas_producto c
WHERE
    (p.tipo_token = 'CELDAS'    AND c.codigo_caracteristica = 'CELDAS')
 OR (p.tipo_token = 'CORRIENTE' AND c.codigo_caracteristica = 'CORRIENTE')
 OR (p.tipo_token = 'VOLTAJE'   AND c.codigo_caracteristica = 'VOLTAJE')
 OR (p.tipo_token = 'MEDIDA'    AND c.codigo_caracteristica = 'MEDIDA')
 OR (p.tipo_token = 'PINES'     AND c.codigo_caracteristica = 'PINES');



---DEFINIR EL SIGNIFICADO DE UN TOKEN POR LA FAMILIA EN LA QUE SE ENCUENTRE 
CREATE TABLE public.token_familia (
    id_token_familia SERIAL PRIMARY KEY,
    id_token INTEGER NOT NULL,
    id_familia INTEGER NOT NULL,
    id_caracteristica INTEGER,
    tipo_interpretacion VARCHAR(30) NOT NULL,
    nombre_mostrado VARCHAR(150),
    prioridad INTEGER NOT NULL DEFAULT 1,
	descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_token_familia_token
        FOREIGN KEY (id_token)
        REFERENCES public.diccionario_tokens(id_token)
        ON DELETE CASCADE,
    CONSTRAINT fk_token_familia_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE CASCADE,
    CONSTRAINT fk_token_familia_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT chk_prioridad_token_familia
        CHECK (prioridad > 0),
    CONSTRAINT uq_token_familia
        UNIQUE (id_token, id_familia)
);

--Interpretación de tokens por familia
INSERT INTO public.token_familia
    (id_token, id_familia, id_caracteristica, tipo_interpretacion, nombre_mostrado, prioridad)
SELECT
    d.id_token,
    f.id_familia,
    c.id_caracteristica,
    x.tipo_interpretacion,
    x.nombre_mostrado,
    x.prioridad
FROM (
    VALUES
	--Ecualizador
	('TRONIX', 'EQL', 'MARCA', 'MARCA', 'TRONIX', 1),
	('DALY',   'EQL', 'MARCA', 'MARCA', 'DALY',   1),

	--BMS
	('RED',    'BMS', 'TIPO',  'TIPO',  'Rojo',       1),
	('BLUE',   'BMS', 'TIPO',  'TIPO',  'Azul',       1),
	('TRONIX', 'BMS', 'MARCA', 'MARCA', 'TRONIX',     1),
	('DALY',   'BMS', 'MARCA', 'MARCA', 'DALY',       1),
	('HI',     'BMS', 'MARCA', 'MARCA', 'HI',         1),
	('HEYO',   'BMS', 'MARCA', 'MARCA', 'HEYO',       1),
	('CS',     'BMS', 'EXTRAS','EXTRAS','Con sensor', 1),
	('SS',     'BMS', 'EXTRAS','EXTRAS','Sin sensor', 1),

	--Cargador
	('TRONIX', 'CDR', 'MARCA', 'MARCA', 'TRONIX', 1),

	--Cable
	('SIL',    'CAB', 'TIPO',         'TIPO',         'De silicona', 1),
	('BAL',    'CAB', 'TIPO',         'TIPO',         'Balanceador', 1),
	('TRONIX', 'CAB', 'MARCA',        'MARCA',        'TRONIX',      1),
	('P',      'CAB', 'ALIMENTACION', 'ALIMENTACION', 'Positiva',    1),
	('N',      'CAB', 'ALIMENTACION', 'ALIMENTACION', 'Negativa',    1),
	('BMS',    'CAB', 'USO',          'USO',          'BMS',         1),

	--Conector
	('BAN',    'CON', 'TIPO',    'TIPO',    'De banana plug', 1),
	('AMA',    'CON', 'TIPO',    'TIPO',    'Amarillo',       1),
	('TRONIX', 'CON', 'MARCA',   'MARCA',   'TRONIX',         1),
	('MT30',   'CON', 'MARCA',   'MARCA',   'MT30',           1),
	('QS8',    'CON', 'MARCA',   'MARCA',   'QS8',            1),
	('QS8PS',  'CON', 'MARCA',   'MARCA',   'QS8PS',          1),
	('QS8S',   'CON', 'MARCA',   'MARCA',   'QS8S',           1),
	('QS9L',   'CON', 'MARCA',   'MARCA',   'QS9L',           1),
	('QS9S',   'CON', 'MARCA',   'MARCA',   'QS9S',           1),
	('XT60',   'CON', 'MARCA',   'MARCA',   'XT60',           1),
	('XT60E',  'CON', 'MARCA',   'MARCA',   'XT60E',          1),
	('XT60H',  'CON', 'MARCA',   'MARCA',   'XT60H',          1),
	('XT90',   'CON', 'MARCA',   'MARCA',   'XT90',           1),
	('M',      'CON', 'ENTRADA', 'ENTRADA', 'Macho',          1),
	('F',      'CON', 'ENTRADA', 'ENTRADA', 'Hembra',         1),
	('CT',     'CON', 'EXTRAS',  'EXTRAS',  'Con tornillo',   1),
	('ST',     'CON', 'EXTRAS',  'EXTRAS',  'Sin tornillo',   1),

	--Capuchón
	('TRONIX', 'CAP', 'MARCA',   'MARCA',   'TRONIX',       1),
	('MT30',   'CAP', 'MARCA',   'MARCA',   'MT30',         1),
	('QS8',    'CAP', 'MARCA',   'MARCA',   'QS8',          1),
	('QS8S',   'CAP', 'MARCA',   'MARCA',   'QS8S',         1),
	('QS9LC',  'CAP', 'MARCA',   'MARCA',   'QS9LC',        1),
	('TX90',   'CAP', 'MARCA',   'MARCA',   'TX90',         1),
	('XT60',   'CAP', 'MARCA',   'MARCA',   'XT60',         1),
	('XT60E',  'CAP', 'MARCA',   'MARCA',   'XT60E',        1),
	('M',      'CAP', 'ENTRADA', 'ENTRADA', 'Macho',        1),
	('F',      'CAP', 'ENTRADA', 'ENTRADA', 'Hembra',       1),
	('CT',     'CAP', 'EXTRAS',  'EXTRAS',  'Con tornillo', 1),
	('ST',     'CAP', 'EXTRAS',  'EXTRAS',  'Sin tornillo', 1),

	--Controlador
	('TRONIX', 'CTL', 'MARCA', 'MARCA', 'TRONIX',         1),
	('SKT',    'CTL', 'MARCA', 'MARCA', 'SKT',            1),
	('CA',     'CTL', 'EXTRAS','EXTRAS','Con acelerador', 1),
	('SA',     'CTL', 'EXTRAS','EXTRAS','Sin acelerador', 1),

	--Bolsa
	('PIN',    'BOL', 'TIPO',    'TIPO',    'De pines', 1),
	('TRONIX', 'BOL', 'MARCA',   'MARCA',   'TRONIX',   1),
	('M',      'BOL', 'ENTRADA', 'ENTRADA', 'Macho',    1),
	('F',      'BOL', 'ENTRADA', 'ENTRADA', 'Hembra',   1),

	--Base
	('TRONIX', 'BAS', 'MARCA', 'MARCA', 'TRONIX',  1),
	('YAOREA', 'BAS', 'MARCA', 'MARCA', 'YAOREA',  1),
	('OHM',    'BAS', 'USO',   'USO',   'Óhmetro', 1),

	--Fishpaper
	('TRONIX', 'FSH', 'MARCA', 'MARCA', 'TRONIX', 1),

	--Thermofit
	('TRONIX', 'THF', 'MARCA', 'MARCA', 'TRONIX', 1),

	--Display
	('TRONIX', 'DSP', 'MARCA', 'MARCA', 'TRONIX', 1),
	('DALY',   'DSP', 'MARCA', 'MARCA', 'DALY',   1),

	--Rollo de níquel
	('TRONIX', 'NIQ', 'MARCA', 'MARCA', 'TRONIX', 1),

	--Módulo
	('BT',     'MOD', 'TIPO',  'TIPO',  'Bluetooth', 1),
	('WF',     'MOD', 'TIPO',  'TIPO',  'WiFi',      1),
	('GPS',    'MOD', 'TIPO',  'TIPO',  'GPS',       1),
	('TRONIX', 'MOD', 'MARCA', 'MARCA', 'TRONIX',    1),
	('DALY',   'MOD', 'MARCA', 'MARCA', 'DALY',      1),
	('100B',   'MOD', 'MARCA', 'MARCA', '100B',      1),
	('BMS',    'MOD', 'USO',   'USO',   'BMS',       1)
) AS x(
    codigo_token,
    codigo_familia,
    codigo_caracteristica,
    tipo_interpretacion,
    nombre_mostrado,
    prioridad
)
JOIN public.diccionario_tokens d
    ON d.codigo_token = x.codigo_token
JOIN public.familias_producto f
    ON f.codigo_familia = x.codigo_familia
JOIN public.caracteristicas_producto c
    ON c.codigo_caracteristica = x.codigo_caracteristica;



---SEPARAR EL ID UTILIZANDO EL GUION COMO SEPARADOR  
CREATE OR REPLACE FUNCTION public.separar_id_producto(
    p_id_codigo VARCHAR(150)
)
RETURNS TABLE (
    posicion INTEGER,
    bloque TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bloques TEXT[];
    v_total INTEGER;
    i INTEGER;
BEGIN
    -- Validar que el ID no sea nulo ni esté vacío.
    IF p_id_codigo IS NULL OR TRIM(p_id_codigo) = '' THEN
        RAISE EXCEPTION 'El ID del producto no puede estar vacío.';
    END IF;

    -- Separar el ID por guiones y convertirlo a mayúsculas.
    v_bloques := string_to_array(UPPER(TRIM(p_id_codigo)), '-');
    v_total := array_length(v_bloques, 1);

    -- Validar y devolver cada bloque en orden.
    FOR i IN 1..v_total LOOP
        IF TRIM(v_bloques[i]) = '' THEN
            RAISE EXCEPTION 'El ID del producto contiene un bloque vacío.';
        END IF;

        posicion := i;
        bloque := TRIM(v_bloques[i]);
        RETURN NEXT;
    END LOOP;
END;
$$;



---IDENTIFICAR LA FAMILIA A PARTIR DEL PRIMER SEGMENTO DEL ID
CREATE OR REPLACE FUNCTION public.obtener_familia_por_id(
    p_id_codigo CHARACTER VARYING
)
RETURNS TABLE(
    id_familia INTEGER,
    codigo_familia CHARACTER VARYING,
    nombre_familia CHARACTER VARYING,
    unidad CHARACTER VARYING
)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_codigo_busqueda TEXT;
BEGIN
    -- Obtener el primer segmento y validar el ID mediante la función del Bloque 12.
    SELECT s.bloque
    INTO v_codigo_busqueda
    FROM public.separar_id_producto(p_id_codigo) AS s
    WHERE s.posicion = 1;

    -- Buscar la familia y su unidad de medida.
    RETURN QUERY
    SELECT
        f.id_familia,
        f.codigo_familia,
        f.nombre_familia,
        f.unidad
    FROM public.familias_producto f
    WHERE f.codigo_familia = v_codigo_busqueda
      AND f.activo = TRUE;
END;
$function$;



---DESCOMPONER LOS TOKENS COMPUESTOS EN SUS PARTES ATÓMICAS 
CREATE TABLE public.token_componentes (
    id_token_componente SERIAL PRIMARY KEY,
    codigo_compuesto VARCHAR(100) NOT NULL,
    codigo_componente VARCHAR(50) NOT NULL,
    prioridad INTEGER NOT NULL DEFAULT 1,
	descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_token_componente
        UNIQUE (codigo_compuesto, codigo_componente),
    CONSTRAINT chk_prioridad_token_componente
        CHECK (prioridad > 0)
);

--Combinaciones para los módulos
INSERT INTO public.token_componentes
    (codigo_compuesto, codigo_componente, prioridad, activo)
VALUES
    ('BT',       'BT',  1, TRUE),
    ('WF',       'WF',  1, TRUE),
    ('GPS',      'GPS', 1, TRUE),
	
    ('BTWF',     'BT',  1, TRUE),
    ('BTWF',     'WF',  2, TRUE),
    ('BTGPS',    'BT',  1, TRUE),
    ('BTGPS',    'GPS', 2, TRUE),

    ('WFGPS',    'WF',  1, TRUE),
    ('WFGPS',    'GPS', 2, TRUE),
    ('WFBT',     'WF',  1, TRUE),
    ('WFBT',     'BT',  2, TRUE),

    ('GPSBT',    'GPS', 1, TRUE),
    ('GPSBT',    'BT',  2, TRUE),
    ('GPSWF',    'GPS', 1, TRUE),
    ('GPSWF',    'WF',  2, TRUE),

    ('BTWFGPS',  'BT',  1, TRUE),
    ('BTWFGPS',  'WF',  2, TRUE),
    ('BTWFGPS',  'GPS', 3, TRUE),
	
    ('BTGPSWF',  'BT',  1, TRUE),
    ('BTGPSWF',  'GPS', 2, TRUE),
	('BTGPSWF',  'WF',  3, TRUE),

    ('WFBTGPS',  'WF',  1, TRUE),
    ('WFBTGPS',  'BT',  2, TRUE),
	('WFBTGPS',  'GPS', 3, TRUE),

    ('WFGPSBT',  'WF',  1, TRUE),
    ('WFGPSBT',  'GPS', 2, TRUE),
	('WFGPSBT',  'BT',  3, TRUE),

    ('GPSWFBT',  'GPS', 1, TRUE),
    ('GPSWFBT',  'WF',  2, TRUE),
	('GPSWFBT',  'BT',  3, TRUE),
	
    ('GPSBTWF',  'GPS', 1, TRUE),
    ('GPSBTWF',  'BT',  2, TRUE),
	('GPSBTWF',  'WF',  3, TRUE)
ON CONFLICT DO NOTHING;



---SEPARAR EL PREFIJO MOD PARA MODELOS
CREATE TABLE public.prefijos_modelo (
    id_prefijo_modelo SERIAL PRIMARY KEY,
    codigo_prefijo VARCHAR(20) NOT NULL,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_prefijo_modelo
        UNIQUE (codigo_prefijo)
);
INSERT INTO public.prefijos_modelo
    (codigo_prefijo, descripcion)
VALUES
	('MOD','Prefijo que identifica que MOD forma parte del bloque de modelo.');



---CATÁLOGO DE QUÍMICAS DEL INVENTARIO
CREATE TABLE public.quimicas_inventario (
    id_quimica SERIAL PRIMARY KEY,
    nombre_quimica VARCHAR(100) NOT NULL UNIQUE,
	descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Químicas iniciales de productos
INSERT INTO public.quimicas_inventario (nombre_quimica)
VALUES
    ('NO_ESPECIFICADA'),
    ('LiFePO4');



---CATÁLOGO DE LAS UBICACIONES FÍSICAS
CREATE TABLE public.ubicaciones_inventario (
    id_ubicacion SERIAL PRIMARY KEY,
    nombre_ubicacion VARCHAR(100) NOT NULL UNIQUE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Ubicaciones iniciales de productos
INSERT INTO public.ubicaciones_inventario (nombre_ubicacion)
VALUES 
	('X-01-A'),
	('X-02-A'),
	('X-03-A'),
	('X-01-B'),
	('X-02-B'),
	('X-03-B'),
	('X-02-C'),
	('X-03-C'),
	('Y-01-A'),
	('W-02-A'),
	('W-03-A');



---CATÁLOGO DE LOS ALMACENES
CREATE TABLE public.almacenes_inventario (
    id_almacen SERIAL PRIMARY KEY,
    nombre_almacen VARCHAR(100) NOT NULL UNIQUE,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO public.almacenes_inventario (nombre_almacen, descripcion)
VALUES ('TXT-Z01', 'Almacén principal');



---INTERPRETAR UN TOKEN SEGÚN SU FAMILIA
CREATE OR REPLACE FUNCTION public.interpretar_token_contextual(
    p_codigo_familia VARCHAR(20),
    p_bloque TEXT
)
RETURNS TABLE (
    codigo_token VARCHAR(50),
    tipo_interpretacion VARCHAR(30),
    codigo_caracteristica VARCHAR(30),
    nombre_mostrado VARCHAR(150)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bloque TEXT;
    v_familia TEXT;
BEGIN
    v_bloque := UPPER(TRIM(p_bloque));
    v_familia := UPPER(TRIM(p_codigo_familia));

    -- Búsqueda contextual del token según su familia.
    RETURN QUERY
    SELECT
        d.codigo_token,
        tf.tipo_interpretacion,
        c.codigo_caracteristica,
        COALESCE(tf.nombre_mostrado, d.nombre_mostrado)
    FROM public.diccionario_tokens AS d
    JOIN public.token_familia AS tf
        ON tf.id_token = d.id_token
    JOIN public.familias_producto AS f
        ON f.id_familia = tf.id_familia
    LEFT JOIN public.caracteristicas_producto AS c
        ON c.id_caracteristica = tf.id_caracteristica
    WHERE f.codigo_familia = v_familia
      AND f.activo = TRUE
      AND d.codigo_token = v_bloque
      AND d.activo = TRUE
      AND tf.activo = TRUE
      AND (
          tf.id_caracteristica IS NULL
          OR c.activo = TRUE
      )
    ORDER BY tf.prioridad ASC
    LIMIT 1;
END;
$$;



---PROCESAR UNA CADENA DE TEXTO PARA DESCOMPONERLA USANDO EXPRESIONES REGULARES 
CREATE OR REPLACE FUNCTION public.interpretar_bloque_tecnico(p_bloque text)
RETURNS TABLE(
    tipo_token character varying,
    valor_original text,
    valor_interpretado text,
    codigo_caracteristica character varying
)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_patron RECORD;
    v_coincidencia TEXT[];
    v_texto TEXT;
BEGIN
    v_texto := UPPER(TRIM(p_bloque));
    IF v_texto IS NULL OR v_texto = '' THEN
        RETURN;
    END IF;

    v_coincidencia := regexp_match(v_texto, '^([0-9]+)S([0-9]+)A([0-9]+)A$');
    IF v_coincidencia IS NOT NULL THEN
        FOR tipo_token, codigo_caracteristica, valor_interpretado IN
            SELECT x.tipo_token, x.codigo, x.valor
            FROM (VALUES
                (1, 'CELDAS'::varchar, 'CELDAS'::varchar, v_coincidencia[1] || ' celdas'),
                (2, 'CORRIENTE'::varchar, 'CORRIENTE'::varchar, v_coincidencia[2] || 'A - ' || v_coincidencia[3] || 'A')
            ) AS x(orden, tipo_token, codigo, valor)
            JOIN public.caracteristicas_producto AS c ON c.codigo_caracteristica = x.codigo AND c.activo = TRUE
            ORDER BY x.orden
        LOOP
            valor_original := v_texto;
            RETURN NEXT;
        END LOOP;
        RETURN;
    END IF;

    v_coincidencia := regexp_match(v_texto, '^([0-9]+)S([0-9]+)A$');
    IF v_coincidencia IS NOT NULL THEN
        FOR tipo_token, codigo_caracteristica, valor_interpretado IN
            SELECT x.tipo_token, x.codigo, x.valor
            FROM (VALUES
                (1, 'CELDAS'::varchar, 'CELDAS'::varchar, v_coincidencia[1] || ' celdas'),
                (2, 'CORRIENTE'::varchar, 'CORRIENTE'::varchar, v_coincidencia[2] || 'A')
            ) AS x(orden, tipo_token, codigo, valor)
            JOIN public.caracteristicas_producto AS c ON c.codigo_caracteristica = x.codigo AND c.activo = TRUE
            ORDER BY x.orden
        LOOP
            valor_original := v_texto;
            RETURN NEXT;
        END LOOP;
        RETURN;
    END IF;

    v_coincidencia := regexp_match(v_texto, '^([0-9]+(?:\.[0-9]+)?)V([0-9]+(?:\.[0-9]+)?)A$');
    IF v_coincidencia IS NOT NULL THEN
        FOR tipo_token, codigo_caracteristica, valor_interpretado IN
            SELECT x.tipo_token, x.codigo, x.valor
            FROM (VALUES
                (1, 'VOLTAJE'::varchar, 'VOLTAJE'::varchar, v_coincidencia[1] || 'V'),
                (2, 'CORRIENTE'::varchar, 'CORRIENTE'::varchar, v_coincidencia[2] || 'A')
            ) AS x(orden, tipo_token, codigo, valor)
            JOIN public.caracteristicas_producto AS c ON c.codigo_caracteristica = x.codigo AND c.activo = TRUE
            ORDER BY x.orden
        LOOP
            valor_original := v_texto;
            RETURN NEXT;
        END LOOP;
        RETURN;
    END IF;

    v_coincidencia := regexp_match(v_texto, '^([0-9.]+)MM([0-9.]+)MM$');
    IF v_coincidencia IS NOT NULL THEN
        IF EXISTS (SELECT 1 FROM public.caracteristicas_producto AS c WHERE c.codigo_caracteristica = 'MEDIDA' AND c.activo = TRUE) THEN
            tipo_token := 'MEDIDA';
            valor_original := v_texto;
            valor_interpretado := v_coincidencia[1] || ' mm × ' || v_coincidencia[2] || ' mm';
            codigo_caracteristica := 'MEDIDA';
            RETURN NEXT;
        END IF;
        RETURN;
    END IF;

    v_coincidencia := regexp_match(v_texto, '^([0-9]+/[0-9.]+)MM$');
    IF v_coincidencia IS NOT NULL THEN
        IF EXISTS (SELECT 1 FROM public.caracteristicas_producto AS c WHERE c.codigo_caracteristica = 'MEDIDA' AND c.activo = TRUE) THEN
            tipo_token := 'MEDIDA';
            valor_original := v_texto;
            valor_interpretado := v_coincidencia[1] || ' mm';
            codigo_caracteristica := 'MEDIDA';
            RETURN NEXT;
        END IF;
        RETURN;
    END IF;

    FOR v_patron IN
        SELECT p.tipo_token, p.expresion_regular, p.sufijo_unidad, c.codigo_caracteristica
        FROM public.patrones_token AS p
        JOIN public.caracteristicas_producto AS c ON c.id_caracteristica = p.id_caracteristica AND c.activo = TRUE
        WHERE p.activo = TRUE AND p.tipo_token <> 'OTRO'
        ORDER BY p.prioridad ASC, p.id_patron ASC
    LOOP
        v_coincidencia := regexp_match(v_texto, v_patron.expresion_regular);
        IF v_coincidencia IS NOT NULL THEN
            tipo_token := v_patron.tipo_token;
            valor_original := v_texto;
            codigo_caracteristica := v_patron.codigo_caracteristica;
            valor_interpretado := v_coincidencia[1] || COALESCE(v_patron.sufijo_unidad, '');
            RETURN NEXT;
            RETURN;
        END IF;
    END LOOP;
    RETURN;
END;
$function$;



---TOMAR EL CÓDIGO COMPLETO DE UN PRODUCTO PARA SEPARARLO EN BLOQUES SECUENCIALES Y TRADUCIR CADA PARTE
CREATE OR REPLACE FUNCTION public.interpretar_id_producto(
    p_id_codigo character varying
)
RETURNS TABLE(
    posicion integer,
    bloque text,
    tipo_resultado character varying,
    codigo_caracteristica character varying,
    valor_original text,
    valor_interpretado text
)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_familia RECORD;
    v_bloque RECORD;
    v_contexto RECORD;
    v_tecnico RECORD;
    v_modelo TEXT;
    v_tecnico_encontrado BOOLEAN;
    v_resultados JSONB := '[]'::JSONB;
    v_componentes_total INTEGER;
    v_componentes_validos INTEGER;
    v_tecnicos_total INTEGER;
    v_tecnicos_esperados INTEGER;
	v_bms_celdas TEXT[];
BEGIN
    -- Obtener la familia a partir del primer bloque del ID.
    SELECT *
    INTO v_familia
    FROM public.obtener_familia_por_id(p_id_codigo)
    LIMIT 1;

    -- Reportar si el prefijo de familia no existe.
    IF v_familia.id_familia IS NULL THEN
        RAISE EXCEPTION
            'No se encontró una familia para el ID: %',
            p_id_codigo;
    END IF;

    FOR v_bloque IN
        SELECT *
        FROM public.separar_id_producto(p_id_codigo)
        ORDER BY posicion
    LOOP

        -- Primer bloque: familia del producto.
        IF v_bloque.posicion = 1 THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', 'PRODUCTO',
                    'codigo_caracteristica', NULL,
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_familia.nombre_familia
                )
            );
            CONTINUE;
        END IF;

        -- BMS como uso para las familias MOD y CAB.
        IF v_familia.codigo_familia IN ('MOD', 'CAB')
           AND (
               UPPER(TRIM(v_bloque.bloque)) = 'BMS'
               OR UPPER(TRIM(v_bloque.bloque)) ~ '^BMS([0-9]+)S$'
           )
        THEN
            SELECT *
            INTO v_contexto
            FROM public.interpretar_token_contextual(
                v_familia.codigo_familia,
                'BMS'
            )
            LIMIT 1;
            IF v_contexto.codigo_token IS NOT NULL THEN
                v_bms_celdas := regexp_match(UPPER(TRIM(v_bloque.bloque)), '^BMS([0-9]+)S$');
                v_resultados := v_resultados || jsonb_build_array(
                    jsonb_build_object(
                        'posicion', v_bloque.posicion,
                        'bloque', v_bloque.bloque,
                        'tipo_resultado', v_contexto.tipo_interpretacion,
                        'codigo_caracteristica',
                            v_contexto.codigo_caracteristica,
                        'valor_original', v_bloque.bloque,
                        'valor_interpretado',
                            CASE
                                WHEN v_bms_celdas IS NOT NULL
                                THEN v_contexto.nombre_mostrado || ' ' || v_bms_celdas[1] || 'S'
                                ELSE v_contexto.nombre_mostrado
                            END
                    )
                );
                CONTINUE;
            END IF;
        END IF;

        -- Interpretación contextual de tokens.
        SELECT *
        INTO v_contexto
        FROM public.interpretar_token_contextual(
            v_familia.codigo_familia,
            v_bloque.bloque
        )
        LIMIT 1;
        IF v_contexto.codigo_token IS NOT NULL THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', v_contexto.tipo_interpretacion,
                    'codigo_caracteristica',
                        v_contexto.codigo_caracteristica,
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_contexto.nombre_mostrado
                )
            );
            CONTINUE;
        END IF;

        -- Calibre numérico para cables.
        IF v_familia.codigo_familia = 'CAB'
           AND UPPER(TRIM(v_bloque.bloque)) ~ '^[0-9]+$'
        THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', 'CALIBRE',
                    'codigo_caracteristica', 'CALIBRE',
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_bloque.bloque
                )
            );
            CONTINUE;
        END IF;

        -- Interpretar tokens compuestos
        SELECT COUNT(*)
        INTO v_componentes_total
        FROM public.token_componentes AS tc
        WHERE tc.codigo_compuesto =
              UPPER(TRIM(v_bloque.bloque));
        IF v_componentes_total > 0 THEN
            SELECT COUNT(*)
            INTO v_componentes_validos
            FROM public.token_componentes AS tc
            JOIN public.diccionario_tokens AS d
                ON d.codigo_token = tc.codigo_componente
            JOIN public.caracteristicas_producto AS c
                ON c.id_caracteristica = d.id_caracteristica
            WHERE tc.codigo_compuesto =
                  UPPER(TRIM(v_bloque.bloque))
              AND tc.activo = TRUE
              AND d.activo = TRUE
              AND c.activo = TRUE;
            IF v_componentes_validos <> v_componentes_total THEN
                v_resultados := v_resultados || jsonb_build_array(
                    jsonb_build_object(
                        'posicion', v_bloque.posicion,
                        'bloque', v_bloque.bloque,
                        'tipo_resultado', 'DESCONOCIDO',
                        'codigo_caracteristica', NULL,
                        'valor_original', v_bloque.bloque,
                        'valor_interpretado', v_bloque.bloque
                    )
                );
                CONTINUE;
            END IF;
            FOR v_contexto IN
                SELECT
                    d.codigo_token,
                    d.tipo_token AS tipo_interpretacion,
                    c.codigo_caracteristica,
                    d.nombre_mostrado
                FROM public.token_componentes AS tc
                JOIN public.diccionario_tokens AS d
                    ON d.codigo_token = tc.codigo_componente
                JOIN public.caracteristicas_producto AS c
                    ON c.id_caracteristica = d.id_caracteristica
                WHERE tc.codigo_compuesto =
                      UPPER(TRIM(v_bloque.bloque))
                  AND tc.activo = TRUE
                  AND d.activo = TRUE
                  AND c.activo = TRUE
                ORDER BY tc.prioridad
            LOOP
                v_resultados := v_resultados || jsonb_build_array(
                    jsonb_build_object(
                        'posicion', v_bloque.posicion,
                        'bloque', v_bloque.bloque,
                        'tipo_resultado', v_contexto.tipo_interpretacion,
                        'codigo_caracteristica',
                            v_contexto.codigo_caracteristica,
                        'valor_original', v_bloque.bloque,
                        'valor_interpretado', v_contexto.nombre_mostrado
                    )
                );
            END LOOP;
            CONTINUE;
        END IF;

        --Prefijos de modelo
        SELECT SUBSTRING(
                   UPPER(TRIM(v_bloque.bloque))
                   FROM LENGTH(pm.codigo_prefijo) + 1
               )
        INTO v_modelo
        FROM public.prefijos_modelo AS pm
        WHERE pm.activo = TRUE
          AND UPPER(TRIM(v_bloque.bloque))
              LIKE UPPER(pm.codigo_prefijo) || '%'
          AND LENGTH(TRIM(v_bloque.bloque)) >
              LENGTH(pm.codigo_prefijo)
        ORDER BY LENGTH(pm.codigo_prefijo) DESC
        LIMIT 1;
        IF v_modelo IS NOT NULL THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', 'MODELO',
                    'codigo_caracteristica', 'MODELO',
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_modelo
                )
            );
            CONTINUE;
        END IF;
        v_tecnico_encontrado := FALSE;
        v_tecnicos_total := 0;
        v_tecnicos_esperados := 0;

        --Contar los resultados para evitar interpretaciones parciales.
        SELECT COUNT(*)
        INTO v_tecnicos_total
        FROM public.interpretar_bloque_tecnico(v_bloque.bloque);

        -- Los formatos con dos características necesitan ambas.
        IF UPPER(TRIM(v_bloque.bloque))
           ~ '^[0-9]+S[0-9]+A([0-9]+A)?$'
        THEN
            v_tecnicos_esperados := 2;
        ELSIF UPPER(TRIM(v_bloque.bloque))
              ~ '^[0-9]+V[0-9]+A$'
        THEN
            v_tecnicos_esperados := 2;
        END IF;
        IF v_tecnicos_esperados > 0
           AND v_tecnicos_total < v_tecnicos_esperados
        THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', 'DESCONOCIDO',
                    'codigo_caracteristica', NULL,
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_bloque.bloque
                )
            );
            CONTINUE;
        END IF;
		FOR v_tecnico IN
		    SELECT *
		    FROM public.interpretar_bloque_tecnico(v_bloque.bloque) AS t
		    ORDER BY
		        CASE t.tipo_token
		            WHEN 'CELDAS' THEN 1
		            WHEN 'VOLTAJE' THEN 1
		            WHEN 'CORRIENTE' THEN 2
		            ELSE 3
		        END
		LOOP
            v_tecnico_encontrado := TRUE;
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', v_tecnico.tipo_token,
                    'codigo_caracteristica',
                        v_tecnico.codigo_caracteristica,
                    'valor_original', v_tecnico.valor_original,
                    'valor_interpretado', v_tecnico.valor_interpretado
                )
            );
        END LOOP;

        -- Si no se interpretó como token, modelo ni bloque técnico.
        IF NOT v_tecnico_encontrado THEN
            v_resultados := v_resultados || jsonb_build_array(
                jsonb_build_object(
                    'posicion', v_bloque.posicion,
                    'bloque', v_bloque.bloque,
                    'tipo_resultado', 'DESCONOCIDO',
                    'codigo_caracteristica', NULL,
                    'valor_original', v_bloque.bloque,
                    'valor_interpretado', v_bloque.bloque
                )
            );
        END IF;
    END LOOP;

    --Las características activas deben estar relacionadas con la familia mediante familia_caracteristicas.
    RETURN QUERY
    SELECT
        (x.elemento ->> 'posicion')::INTEGER AS posicion,
        x.elemento ->> 'bloque' AS bloque,
        CASE
            WHEN x.elemento ->> 'codigo_caracteristica' IS NOT NULL
             AND NOT EXISTS (
                SELECT 1
                FROM public.caracteristicas_producto AS c
                WHERE c.codigo_caracteristica =
                      x.elemento ->> 'codigo_caracteristica'
                  AND c.activo = TRUE
            )
            THEN 'DESCONOCIDO'
            WHEN EXISTS (
                SELECT 1
                FROM public.caracteristicas_producto AS c
                WHERE c.codigo_caracteristica =
                      x.elemento ->> 'codigo_caracteristica'
                  AND c.activo = TRUE
            )
            AND NOT EXISTS (
                SELECT 1
                FROM public.familia_caracteristicas AS fc
                JOIN public.caracteristicas_producto AS c
                    ON c.id_caracteristica = fc.id_caracteristica
                WHERE fc.id_familia = v_familia.id_familia
                  AND c.codigo_caracteristica =
                      x.elemento ->> 'codigo_caracteristica'
                  AND fc.activo = TRUE
                  AND c.activo = TRUE
            )
            THEN 'CARACTERISTICA_NO_RELACIONADA'
            ELSE x.elemento ->> 'tipo_resultado'
        END::VARCHAR(30) AS tipo_resultado,
        CASE
            WHEN x.elemento ->> 'codigo_caracteristica' IS NOT NULL
             AND NOT EXISTS (
                SELECT 1
                FROM public.caracteristicas_producto AS c
                WHERE c.codigo_caracteristica =
                      x.elemento ->> 'codigo_caracteristica'
                  AND c.activo = TRUE
            )
            THEN NULL
            ELSE
                (x.elemento ->> 'codigo_caracteristica')::VARCHAR
        END AS codigo_caracteristica,
        x.elemento ->> 'valor_original'
            AS valor_original,
        x.elemento ->> 'valor_interpretado'
            AS valor_interpretado
    FROM jsonb_array_elements(v_resultados)
         WITH ORDINALITY AS x(elemento, orden)
    ORDER BY x.orden;
    RETURN;
END;
$function$;



---CATÁLOGO MAESTRO DE VALORES PARA LAS PROPIEDADES DE LOS PRODUCTOS
CREATE TABLE public.valores_caracteristica (
    id_valor SERIAL PRIMARY KEY,
    id_caracteristica INTEGER NOT NULL,
    codigo_valor VARCHAR(50) NOT NULL,
    nombre_valor VARCHAR(150) NOT NULL,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_valor_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_valor_por_caracteristica
        UNIQUE (id_caracteristica, codigo_valor)
);




---CONFIGURACIÓN DE MÍNIMOS DE STOCK
CREATE TABLE public.configuracion_minimos_stock (
    id_configuracion SERIAL PRIMARY KEY,
    id_familia INTEGER NOT NULL,
    id_valor_tipo INTEGER,
    id_quimica INTEGER NOT NULL,
    firma_tipos TEXT NOT NULL DEFAULT '',
    stock_minimo_critico NUMERIC(12,3) NOT NULL DEFAULT 0,
    stock_minimo_alerta NUMERIC(12,3) NOT NULL DEFAULT 0,
    configurada BOOLEAN NOT NULL DEFAULT FALSE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_config_minimos_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE RESTRICT,
    CONSTRAINT fk_config_minimos_tipo
        FOREIGN KEY (id_valor_tipo)
        REFERENCES public.valores_caracteristica(id_valor)
        ON DELETE RESTRICT,
    CONSTRAINT fk_config_minimos_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES public.quimicas_inventario(id_quimica)
        ON DELETE RESTRICT,
    CONSTRAINT chk_config_minimos_critico
        CHECK (stock_minimo_critico >= 0),
    CONSTRAINT chk_config_minimos_alerta
        CHECK (stock_minimo_alerta >= stock_minimo_critico)
);

-- Evita configuraciones duplicadas para la misma combinación.
CREATE UNIQUE INDEX uq_config_minimos_combinacion
ON public.configuracion_minimos_stock
(
    id_familia,
    id_quimica,
    firma_tipos
);



---CONFIGURACIÓN DE MÍNIMOS DE STOCK CON MÁS DE UN TIPO
CREATE TABLE public.configuracion_minimos_tipos (
    id_configuracion_tipo SERIAL PRIMARY KEY,
    id_configuracion INTEGER NOT NULL,
    id_valor_tipo INTEGER NOT NULL,
    CONSTRAINT fk_configuracion_minimos_tipos_config
        FOREIGN KEY (id_configuracion)
        REFERENCES public.configuracion_minimos_stock(id_configuracion)
        ON DELETE CASCADE,
    CONSTRAINT fk_configuracion_minimos_tipos_valor
        FOREIGN KEY (id_valor_tipo)
        REFERENCES public.valores_caracteristica(id_valor)
        ON DELETE RESTRICT,
    CONSTRAINT uq_configuracion_minimos_tipos
        UNIQUE (id_configuracion, id_valor_tipo)
);


---FUNCIÓN PARA LA CONFIGURACIÓN DE MÍNIMOS DE STOCK CON MÁS DE UN TIPO
CREATE OR REPLACE FUNCTION public.validar_tipo_configuracion_minimos_tipos()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM public.valores_caracteristica
        WHERE id_valor = NEW.id_valor_tipo
          AND id_caracteristica = 1
    ) THEN
        RAISE EXCEPTION
            'El valor seleccionado no pertenece a la característica TIPO.';
    END IF;

    RETURN NEW;
END;
$function$;
CREATE TRIGGER trg_validar_configuracion_minimos_tipos
BEFORE INSERT OR UPDATE OF id_valor_tipo
ON public.configuracion_minimos_tipos
FOR EACH ROW
EXECUTE FUNCTION public.validar_tipo_configuracion_minimos_tipos();



---FUNCIÓN DEL CAMPO HEREDADO
CREATE OR REPLACE FUNCTION public.validar_tipo_configuracion_minimos()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF NEW.id_valor_tipo IS NOT NULL
       AND NOT EXISTS (
            SELECT 1
            FROM public.valores_caracteristica
            WHERE id_valor = NEW.id_valor_tipo
              AND id_caracteristica = 1
       ) THEN
        RAISE EXCEPTION
            'El valor seleccionado no pertenece a la característica TIPO.';
    END IF;
    RETURN NEW;
END;
$function$;
CREATE TRIGGER trg_validar_tipo_configuracion_minimos
BEFORE INSERT OR UPDATE OF id_valor_tipo
ON public.configuracion_minimos_stock
FOR EACH ROW
EXECUTE FUNCTION public.validar_tipo_configuracion_minimos();



---ALMACENAR CADA ARTÍCULO ASOCIADO A UNA FAMILIA
CREATE TABLE public.productos (
    id_producto SERIAL PRIMARY KEY,
    id_familia INTEGER NOT NULL,
    id_codigo VARCHAR(150) UNIQUE NOT NULL,
    nombre_producto VARCHAR(200) NOT NULL,
    descripcion TEXT,
    unidad VARCHAR(20) NOT NULL DEFAULT 'PIEZA',
    extras JSONB,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    requiere_revision BOOLEAN NOT NULL DEFAULT FALSE, 
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_producto_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE RESTRICT,
    CONSTRAINT chk_unidad_producto
        CHECK (
            unidad IN (
                'PIEZA',
                'METRO'
            )
        )
);



---EXCLUIR ID DE LAS ALERTAS DE BAJO STOCK
CREATE TABLE public.exclusiones_alertas_producto (
    id_exclusion SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    id_quimica INTEGER NOT NULL,
    motivo VARCHAR(250),
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_exclusion_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE RESTRICT,
    CONSTRAINT fk_exclusion_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES public.quimicas_inventario(id_quimica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_exclusion_producto_quimica
        UNIQUE (id_producto, id_quimica)
);



---REVISAR EL ESTADO DE LOS PRODUCTOS PARA SUS ALERTAS
CREATE TABLE public.estado_alertas_stock (
    id_estado_alerta SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    id_quimica INTEGER NOT NULL,
    stock_total NUMERIC NOT NULL DEFAULT 0,
    stock_minimo_alerta NUMERIC NOT NULL DEFAULT 0,
    stock_minimo_critico NUMERIC NOT NULL DEFAULT 0,
    estado_actual VARCHAR(20) NOT NULL DEFAULT 'NORMAL',
    fecha_ultima_evaluacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_cambio_estado TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_estado_alerta_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE RESTRICT,
    CONSTRAINT fk_estado_alerta_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES public.quimicas_inventario(id_quimica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_estado_alerta_producto_quimica
        UNIQUE (id_producto, id_quimica),
    CONSTRAINT chk_estado_alerta_stock_total
        CHECK (stock_total >= 0),
    CONSTRAINT chk_estado_alerta_minimos
        CHECK (
            stock_minimo_critico >= 0
            AND stock_minimo_alerta >= stock_minimo_critico
        ),
    CONSTRAINT chk_estado_alerta_estado
        CHECK (
            estado_actual IN (
                'NORMAL',
                'BAJO_STOCK',
                'CRITICO',
                'EXCLUIDO'
            )
        )
);



---ENLAZAR CADA ARTÍCULO CON SUS PROPIEDADES
CREATE TABLE public.producto_caracteristicas (
    id_producto_caracteristica SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    id_caracteristica INTEGER NOT NULL,
    id_valor INTEGER,
    valor_texto TEXT,
    valor_numero NUMERIC,
    valor_booleano BOOLEAN,
    CONSTRAINT fk_producto_caracteristica_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE CASCADE,
    CONSTRAINT fk_producto_caracteristica_caracteristica
        FOREIGN KEY (id_caracteristica)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT fk_producto_caracteristica_valor
        FOREIGN KEY (id_valor)
        REFERENCES public.valores_caracteristica(id_valor)
        ON DELETE RESTRICT,
	CONSTRAINT chk_producto_caracteristica_valor
	    CHECK (
	        id_valor IS NOT NULL
	        OR valor_texto IS NOT NULL
	        OR valor_numero IS NOT NULL
	        OR valor_booleano IS NOT NULL),
    CONSTRAINT uq_producto_caracteristica
        UNIQUE (id_producto, id_caracteristica, id_valor)
);



---CALCULAR CARACTERÍSTICAS DINÁMICAS
CREATE TABLE public.reglas_calculo_caracteristica (
    id_regla_calculo SERIAL PRIMARY KEY,
    id_familia INTEGER NOT NULL,
    id_caracteristica_origen INTEGER NOT NULL,
    id_caracteristica_destino INTEGER NOT NULL,
    operacion VARCHAR(30) NOT NULL,
    valor_operacion NUMERIC(12,4) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_regla_calculo_familia
        FOREIGN KEY (id_familia)
        REFERENCES public.familias_producto(id_familia)
        ON DELETE CASCADE,
    CONSTRAINT fk_regla_calculo_origen
        FOREIGN KEY (id_caracteristica_origen)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT fk_regla_calculo_destino
        FOREIGN KEY (id_caracteristica_destino)
        REFERENCES public.caracteristicas_producto(id_caracteristica)
        ON DELETE RESTRICT,
    CONSTRAINT chk_operacion_calculo
        CHECK (operacion IN ('MULTIPLICAR','SUMAR','RESTAR','DIVIDIR')),
	CONSTRAINT chk_valor_operacion
	    CHECK (
	        operacion <> 'DIVIDIR'
	        OR valor_operacion <> 0
	    )
);

--Reglas del cálculo de voltaje para Ecualizadores y BMS
INSERT INTO public.reglas_calculo_caracteristica
    (id_familia, id_caracteristica_origen, id_caracteristica_destino, operacion, valor_operacion, descripcion)
SELECT
    f.id_familia,
    co.id_caracteristica,
    cd.id_caracteristica,
    'MULTIPLICAR',
    3,
    'Calcula voltaje nominal multiplicando celdas por 3V'
FROM public.familias_producto f
JOIN public.caracteristicas_producto co ON co.codigo_caracteristica = 'CELDAS'
JOIN public.caracteristicas_producto cd ON cd.codigo_caracteristica = 'VOLTAJE'
WHERE f.codigo_familia IN ('EQL', 'BMS');



---AGREGAR LOS CÁLCULOS DENTRO DE LA INTERPRETACIÓN
CREATE OR REPLACE FUNCTION public.interpretar_id_producto_con_calculos(
    p_id_codigo CHARACTER VARYING
)
RETURNS TABLE(
    posicion INTEGER,
    bloque TEXT,
    tipo_resultado CHARACTER VARYING,
    codigo_caracteristica CHARACTER VARYING,
    valor_original TEXT,
    valor_interpretado TEXT
)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_familia RECORD;
    v_regla RECORD;
    v_texto_origen TEXT;
    v_valor_origen NUMERIC;
    v_resultado NUMERIC;
    v_posicion INTEGER := 0;
    v_destinos_agregados TEXT[] := ARRAY[]::TEXT[];
BEGIN
    -- Identificar la familia del producto.
    SELECT *
    INTO v_familia
    FROM public.obtener_familia_por_id(p_id_codigo)
    LIMIT 1;

    IF v_familia.id_familia IS NULL THEN
        RAISE EXCEPTION
            'No se encontró una familia para el ID: %',
            p_id_codigo;
    END IF;

    -- Devolver primero la interpretación original.
    RETURN QUERY
    SELECT
        i.posicion,
        i.bloque,
        i.tipo_resultado,
        i.codigo_caracteristica,
        i.valor_original,
        i.valor_interpretado
    FROM public.interpretar_id_producto(p_id_codigo) AS i
    ORDER BY i.posicion;

    SELECT COALESCE(MAX(i.posicion), 0)
    INTO v_posicion
    FROM public.interpretar_id_producto(p_id_codigo) AS i;

    -- Recorrer las reglas activas y relacionadas con la familia.
    FOR v_regla IN
        SELECT
            r.id_regla_calculo,
            r.operacion,
            r.valor_operacion,
            co.codigo_caracteristica AS codigo_origen,
            cd.codigo_caracteristica AS codigo_destino
        FROM public.reglas_calculo_caracteristica AS r
        JOIN public.caracteristicas_producto AS co
            ON co.id_caracteristica = r.id_caracteristica_origen
           AND co.activo = TRUE
        JOIN public.caracteristicas_producto AS cd
            ON cd.id_caracteristica = r.id_caracteristica_destino
           AND cd.activo = TRUE
        JOIN public.familia_caracteristicas AS fco
            ON fco.id_familia = r.id_familia
           AND fco.id_caracteristica = r.id_caracteristica_origen
           AND fco.activo = TRUE
        JOIN public.familia_caracteristicas AS fcd
            ON fcd.id_familia = r.id_familia
           AND fcd.id_caracteristica = r.id_caracteristica_destino
           AND fcd.activo = TRUE
        WHERE r.id_familia = v_familia.id_familia
          AND r.activo = TRUE
        ORDER BY r.id_regla_calculo
    LOOP

        -- Evitar duplicar características ya interpretadas o calculadas.
        IF EXISTS (
            SELECT 1
            FROM public.interpretar_id_producto(p_id_codigo) AS i
            WHERE i.codigo_caracteristica = v_regla.codigo_destino
        ) OR v_regla.codigo_destino = ANY(v_destinos_agregados) THEN
            CONTINUE;
        END IF;

        -- Obtener el texto y el valor numérico de la característica origen.
        SELECT
            i.valor_interpretado,
            substring(
                i.valor_interpretado
                FROM '^[0-9]+(?:[.][0-9]+)?'
            )::NUMERIC
        INTO
            v_texto_origen,
            v_valor_origen
        FROM public.interpretar_id_producto(p_id_codigo) AS i
        WHERE i.codigo_caracteristica = v_regla.codigo_origen
          AND i.valor_interpretado ~ '^[0-9]+(?:[.][0-9]+)?'
        ORDER BY i.posicion
        LIMIT 1;
        IF v_valor_origen IS NULL THEN
            CONTINUE;
        END IF;

        -- Aplicar la operación configurada.
        CASE v_regla.operacion
            WHEN 'MULTIPLICAR' THEN
                v_resultado :=
                    v_valor_origen * v_regla.valor_operacion;
            WHEN 'SUMAR' THEN
                v_resultado :=
                    v_valor_origen + v_regla.valor_operacion;
            WHEN 'RESTAR' THEN
                v_resultado :=
                    v_valor_origen - v_regla.valor_operacion;
            WHEN 'DIVIDIR' THEN
                IF v_regla.valor_operacion = 0 THEN
                    CONTINUE;
                END IF;
                v_resultado :=
                    v_valor_origen / v_regla.valor_operacion;
            ELSE
                CONTINUE;
        END CASE;
        v_posicion := v_posicion + 1;

        -- Agregar la característica calculada al resultado.
        RETURN QUERY
        SELECT
            v_posicion,
            'CALCULADO'::TEXT,
            v_regla.codigo_destino::VARCHAR,
            v_regla.codigo_destino::VARCHAR,
            v_texto_origen,
            (
				regexp_replace(
				    regexp_replace(v_resultado::TEXT, '(\.[0-9]*?)0+$', '\1'),
				    '\.$',
				    ''
				) ||
                CASE
                    WHEN v_regla.codigo_destino = 'VOLTAJE'
                    THEN 'V'
                    ELSE ''
                END
            )::TEXT;
        v_destinos_agregados :=
            array_append(
                v_destinos_agregados,
                v_regla.codigo_destino
            );
    END LOOP;
    RETURN;
END;
$function$;



---AGRUPAR MÚLTIPLES MOVIMIENTOS DE INVENTARIO BAJO UN ÚNICO TICKET USANDO LA GENERACIÓN AUTOMÁTICA DE LOS FOLIOS 
CREATE TABLE public.operaciones_inventario (
    id_operacion INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    folio_ticket BIGINT NOT NULL UNIQUE DEFAULT nextval('public.secuencia_folios_tronix'::regclass),
    usuario VARCHAR(100) NOT NULL,
    fecha_inicio TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_fin TIMESTAMP NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'INICIADA',
    observaciones TEXT NULL,
	area_destino VARCHAR(100),
	uso_movimiento TEXT,
	almacen VARCHAR(100) NOT NULL DEFAULT 'TXT-Z01',
    CONSTRAINT chk_estado_operacion
        CHECK (estado IN ('INICIADA', 'CONFIRMADA', 'CANCELADA'))
);



---VALIDAR EL CUMPLIMIENTO DE LAS REGLAS DE NEGOCIO PARA DETERMINAR LA FAMILIA 
CREATE OR REPLACE FUNCTION public.registrar_producto_desde_id(
    p_id_codigo character varying
)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_familia RECORD;
    v_interpretacion RECORD;
    v_producto_id INTEGER;
    v_caracteristica_id INTEGER;
    v_valor_id INTEGER;
    v_valor_activo BOOLEAN;
    v_unidad VARCHAR(20);
    v_tipo_dato VARCHAR(20);
    v_codigo_valor VARCHAR(100);
    v_nombre_valor TEXT;
    v_valor_numero NUMERIC;
    v_codigo_caracteristica VARCHAR(30);
    v_tiene_desconocidos BOOLEAN := FALSE;
    v_bloque_extrano TEXT := '';
BEGIN
    -- Obtener la familia
    SELECT *
    INTO v_familia
    FROM public.obtener_familia_por_id(p_id_codigo)
    LIMIT 1;
    IF v_familia.id_familia IS NULL THEN
        RAISE EXCEPTION
            'No se encontró una familia para el ID: %',
            p_id_codigo;
    END IF;

    -- Asignar unidad base de la familia
    v_unidad := v_familia.unidad;

    -- Evitar productos duplicados físicos
    SELECT id_producto
    INTO v_producto_id
    FROM public.productos
    WHERE id_codigo = p_id_codigo;
    IF v_producto_id IS NOT NULL THEN
        RAISE EXCEPTION
            'El producto con ID % ya existe',
            p_id_codigo;
    END IF;

    -- Evaluar fragmentos desconocidos para activar la revisión
    FOR v_interpretacion IN
        SELECT *
        FROM public.interpretar_id_producto(p_id_codigo)
        WHERE tipo_resultado = 'DESCONOCIDO'
    LOOP
        v_tiene_desconocidos := TRUE;
        v_bloque_extrano := v_interpretacion.bloque;
    END LOOP;

    -- Comprobar que las características reconocidas estén relacionadas y activas para la familia correspondiente.
    FOR v_interpretacion IN
        SELECT i.*
        FROM public.interpretar_id_producto(p_id_codigo) AS i
        JOIN public.caracteristicas_producto AS c
            ON c.codigo_caracteristica = i.codigo_caracteristica
        WHERE i.tipo_resultado <> 'PRODUCTO'
          AND i.tipo_resultado <> 'DESCONOCIDO'
          AND i.codigo_caracteristica IS NOT NULL
          AND c.activo = TRUE
          AND NOT EXISTS (
              SELECT 1
              FROM public.familia_caracteristicas AS fc
              WHERE fc.id_familia = v_familia.id_familia
                AND fc.id_caracteristica = c.id_caracteristica
                AND fc.activo = TRUE
          )
    LOOP
        RAISE EXCEPTION
            'Característica no permitida para la familia %: % (bloque %). Configure la relación en familia_caracteristicas.',
            v_familia.codigo_familia,
            v_interpretacion.codigo_caracteristica,
            v_interpretacion.bloque;
    END LOOP;

    -- Registrar el producto base
    INSERT INTO public.productos (
        id_familia,
        id_codigo,
        nombre_producto,
        unidad,
        requiere_revision
    )
    VALUES (
        v_familia.id_familia,
        p_id_codigo,
        v_familia.nombre_familia,
        v_unidad,
        v_tiene_desconocidos
    )
    RETURNING id_producto
    INTO v_producto_id;

    -- Registrar exclusivamente las características interpretadas
    FOR v_interpretacion IN
        SELECT *
        FROM public.interpretar_id_producto(p_id_codigo)
        WHERE tipo_resultado <> 'PRODUCTO'
          AND tipo_resultado <> 'DESCONOCIDO'
    LOOP
        v_codigo_caracteristica :=
            COALESCE(
                v_interpretacion.codigo_caracteristica,
                v_interpretacion.tipo_resultado
            );
        IF v_codigo_caracteristica = 'UNIDAD' THEN
            CONTINUE;
        END IF;
        SELECT
            c.id_caracteristica,
            c.tipo_dato
        INTO
            v_caracteristica_id,
            v_tipo_dato
        FROM public.caracteristicas_producto AS c
        JOIN public.familia_caracteristicas AS fc
            ON fc.id_caracteristica = c.id_caracteristica
        WHERE c.codigo_caracteristica = v_codigo_caracteristica
          AND c.activo = TRUE
          AND fc.id_familia = v_familia.id_familia
          AND fc.activo = TRUE
        LIMIT 1;
        IF v_caracteristica_id IS NULL THEN
            CONTINUE;
        END IF;

        -- Desglose del glosario de tokens
        IF v_codigo_caracteristica = 'TIPO'
           AND v_familia.codigo_familia = 'MOD' THEN
            SELECT
                d.codigo_token,
                d.nombre_mostrado
            INTO
                v_codigo_valor,
                v_nombre_valor
            FROM public.diccionario_tokens AS d
            WHERE d.id_caracteristica = v_caracteristica_id
              AND UPPER(d.nombre_mostrado) =
                  UPPER(v_interpretacion.valor_interpretado)
              AND d.activo = TRUE
            LIMIT 1;
            IF v_codigo_valor IS NULL THEN
                CONTINUE;
            END IF;
        ELSIF v_codigo_caracteristica = 'CELDAS' THEN
            v_codigo_valor :=
                REGEXP_REPLACE(
                    UPPER(TRIM(v_interpretacion.valor_interpretado)),
                    '\s*CELDAS$',
                    'S'
                );
            v_nombre_valor := v_interpretacion.valor_interpretado;
        ELSIF v_codigo_caracteristica IN ('CORRIENTE', 'VOLTAJE') THEN
            v_codigo_valor :=
                UPPER(TRIM(v_interpretacion.valor_interpretado));
            v_nombre_valor := v_interpretacion.valor_interpretado;

        ELSE
            v_codigo_valor :=
                UPPER(TRIM(v_interpretacion.valor_original));
            v_nombre_valor := v_interpretacion.valor_interpretado;
        END IF;

        -- No reutilizar valores inactivos.
        v_valor_id := NULL;
        v_valor_activo := NULL;
        SELECT
            vc.id_valor,
            vc.activo
        INTO
            v_valor_id,
            v_valor_activo
        FROM public.valores_caracteristica AS vc
        WHERE vc.id_caracteristica = v_caracteristica_id
          AND vc.codigo_valor = v_codigo_valor
        LIMIT 1;
        IF v_valor_id IS NOT NULL
           AND v_valor_activo = FALSE THEN
            RAISE EXCEPTION
                'El valor % de la característica % está inactivo. No se puede registrar el producto % hasta que se revise el catálogo.',
                v_codigo_valor,
                v_codigo_caracteristica,
                p_id_codigo;
        END IF;
        IF v_valor_id IS NULL THEN
            INSERT INTO public.valores_caracteristica (
                id_caracteristica,
                codigo_valor,
                nombre_valor
            )
            VALUES (
                v_caracteristica_id,
                v_codigo_valor,
                v_nombre_valor
            )
            ON CONFLICT (id_caracteristica, codigo_valor)
            DO NOTHING
            RETURNING id_valor
            INTO v_valor_id;

            -- Resolver posibles conflictos concurrentes
            IF v_valor_id IS NULL THEN
                SELECT
                    vc.id_valor,
                    vc.activo
                INTO
                    v_valor_id,
                    v_valor_activo
                FROM public.valores_caracteristica AS vc
                WHERE vc.id_caracteristica = v_caracteristica_id
                  AND vc.codigo_valor = v_codigo_valor
                LIMIT 1;
                IF v_valor_id IS NULL THEN
                    RAISE EXCEPTION
                        'No fue posible recuperar el valor % de la característica %.',
                        v_codigo_valor,
                        v_codigo_caracteristica;
                END IF;
                IF v_valor_activo = FALSE THEN
                    RAISE EXCEPTION
                        'El valor % de la característica % está inactivo. No se puede registrar el producto %.',
                        v_codigo_valor,
                        v_codigo_caracteristica,
                        p_id_codigo;
                END IF;
            END IF;
        END IF;

        -- Registrar la característica según su tipo de dato
        IF v_codigo_caracteristica = 'CELDAS' THEN

            v_valor_numero :=
                substring(
                    v_interpretacion.valor_interpretado
                    FROM '^[0-9]+'
                )::NUMERIC;
            INSERT INTO public.producto_caracteristicas (
                id_producto,
                id_caracteristica,
                id_valor,
                valor_texto,
                valor_numero
            )
            VALUES (
                v_producto_id,
                v_caracteristica_id,
                v_valor_id,
                v_valor_numero::INTEGER || 'S',
                v_valor_numero
            )
            ON CONFLICT DO NOTHING;
        ELSIF v_tipo_dato = 'NUMERO' THEN
            INSERT INTO public.producto_caracteristicas (
                id_producto,
                id_caracteristica,
                id_valor,
                valor_numero
            )
            VALUES (
                v_producto_id,
                v_caracteristica_id,
                v_valor_id,
                substring(
                    v_interpretacion.valor_interpretado
                    FROM '^[0-9]+'
                )::NUMERIC
            )
            ON CONFLICT DO NOTHING;
        ELSIF v_tipo_dato = 'BOOLEANO' THEN
            INSERT INTO public.producto_caracteristicas (
                id_producto,
                id_caracteristica,
                id_valor,
                valor_booleano
            )
            VALUES (
                v_producto_id,
                v_caracteristica_id,
                v_valor_id,
                TRUE
            )
            ON CONFLICT DO NOTHING;
        ELSE
            INSERT INTO public.producto_caracteristicas (
                id_producto,
                id_caracteristica,
                id_valor,
                valor_texto
            )
            VALUES (
                v_producto_id,
                v_caracteristica_id,
                v_valor_id,
                v_interpretacion.valor_interpretado
            )
            ON CONFLICT DO NOTHING;
        END IF;
    END LOOP;
	
    -- Comprobar que el origen y el destino de cada regla esté activa y relacionada con la familia.
    FOR v_interpretacion IN
        SELECT
            r.id_caracteristica_origen,
            co.codigo_caracteristica AS codigo_origen,
            r.id_caracteristica_destino,
            cd.codigo_caracteristica AS codigo_destino
        FROM public.reglas_calculo_caracteristica AS r
        JOIN public.caracteristicas_producto AS co
            ON co.id_caracteristica = r.id_caracteristica_origen
        JOIN public.caracteristicas_producto AS cd
            ON cd.id_caracteristica = r.id_caracteristica_destino
        WHERE r.id_familia = v_familia.id_familia
          AND r.activo = TRUE
          AND (
              co.activo = FALSE
              OR cd.activo = FALSE
              OR NOT EXISTS (
                  SELECT 1
                  FROM public.familia_caracteristicas AS fc
                  WHERE fc.id_familia = v_familia.id_familia
                    AND fc.id_caracteristica = co.id_caracteristica
                    AND fc.activo = TRUE
              )
              OR NOT EXISTS (
                  SELECT 1
                  FROM public.familia_caracteristicas AS fc
                  WHERE fc.id_familia = v_familia.id_familia
                    AND fc.id_caracteristica = cd.id_caracteristica
                    AND fc.activo = TRUE
              )
          )
    LOOP
        RAISE EXCEPTION
            'Regla de cálculo activa inválida para la familia %: origen % o destino % inactivo o sin relación activa en familia_caracteristicas.',
            v_familia.codigo_familia,
            v_interpretacion.codigo_origen,
            v_interpretacion.codigo_destino;
    END LOOP;

    -- Ejecutar los cálculos dinámicos configurados
    FOR v_interpretacion IN
        SELECT
            r.id_caracteristica_destino,
            cd.codigo_caracteristica AS codigo_destino,
            r.operacion,
            r.valor_operacion,
            pc.valor_numero AS valor_origen
        FROM public.producto_caracteristicas AS pc
        JOIN public.caracteristicas_producto AS c
            ON c.id_caracteristica = pc.id_caracteristica
        JOIN public.reglas_calculo_caracteristica AS r
            ON r.id_caracteristica_origen = c.id_caracteristica
        JOIN public.caracteristicas_producto AS cd
            ON cd.id_caracteristica = r.id_caracteristica_destino
        JOIN public.familia_caracteristicas AS fco
            ON fco.id_caracteristica = c.id_caracteristica
        JOIN public.familia_caracteristicas AS fc
            ON fc.id_caracteristica = cd.id_caracteristica
        WHERE pc.id_producto = v_producto_id
          AND r.id_familia = v_familia.id_familia
          AND r.activo = TRUE
          AND c.activo = TRUE
          AND cd.activo = TRUE
          AND fco.id_familia = v_familia.id_familia
          AND fco.activo = TRUE
          AND fc.id_familia = v_familia.id_familia
          AND fc.activo = TRUE
    LOOP
        v_valor_numero := NULL;
        IF v_interpretacion.operacion = 'MULTIPLICAR' THEN
            v_valor_numero :=
                v_interpretacion.valor_origen *
                v_interpretacion.valor_operacion;
        ELSIF v_interpretacion.operacion = 'SUMAR' THEN
            v_valor_numero :=
                v_interpretacion.valor_origen +
                v_interpretacion.valor_operacion;
        ELSIF v_interpretacion.operacion = 'RESTAR' THEN
            v_valor_numero :=
                v_interpretacion.valor_origen -
                v_interpretacion.valor_operacion;
        ELSIF v_interpretacion.operacion = 'DIVIDIR'
              AND v_interpretacion.valor_operacion <> 0 THEN
            v_valor_numero :=
                v_interpretacion.valor_origen /
                v_interpretacion.valor_operacion;
        END IF;
        IF v_valor_numero IS NOT NULL THEN
            v_codigo_valor :=
                TRIM(
                    TO_CHAR(
                        v_valor_numero,
                        'FM999999990.####'
                    )
                ) ||
                CASE
                    WHEN v_interpretacion.codigo_destino = 'VOLTAJE'
                    THEN 'V'
                    ELSE ''
                END;

            -- No reutilizar valores calculados inactivos.
            v_valor_id := NULL;
            v_valor_activo := NULL;
            SELECT
                vc.id_valor,
                vc.activo
            INTO
                v_valor_id,
                v_valor_activo
            FROM public.valores_caracteristica AS vc
            WHERE vc.id_caracteristica =
                  v_interpretacion.id_caracteristica_destino
              AND vc.codigo_valor = v_codigo_valor
            LIMIT 1;
            IF v_valor_id IS NOT NULL
               AND v_valor_activo = FALSE THEN
                RAISE EXCEPTION
                    'El valor calculado % de la característica % está inactivo. No se puede registrar el producto %.',
                    v_codigo_valor,
                    v_interpretacion.codigo_destino,
                    p_id_codigo;
            END IF;
            IF v_valor_id IS NULL THEN
                INSERT INTO public.valores_caracteristica (
                    id_caracteristica,
                    codigo_valor,
                    nombre_valor
                )
                VALUES (
                    v_interpretacion.id_caracteristica_destino,
                    v_codigo_valor,
                    v_codigo_valor
                )
                ON CONFLICT (id_caracteristica, codigo_valor)
                DO NOTHING
                RETURNING id_valor
                INTO v_valor_id;
                IF v_valor_id IS NULL THEN
                    SELECT
                        vc.id_valor,
                        vc.activo
                    INTO
                        v_valor_id,
                        v_valor_activo
                    FROM public.valores_caracteristica AS vc
                    WHERE vc.id_caracteristica =
                          v_interpretacion.id_caracteristica_destino
                      AND vc.codigo_valor = v_codigo_valor
                    LIMIT 1;
                    IF v_valor_id IS NULL THEN
                        RAISE EXCEPTION
                            'No fue posible recuperar el valor calculado % de la característica %.',
                            v_codigo_valor,
                            v_interpretacion.codigo_destino;
                    END IF;
                    IF v_valor_activo = FALSE THEN
                        RAISE EXCEPTION
                            'El valor calculado % de la característica % está inactivo. No se puede registrar el producto %.',
                            v_codigo_valor,
                            v_interpretacion.codigo_destino,
                            p_id_codigo;
                    END IF;
                END IF;
            END IF;
            INSERT INTO public.producto_caracteristicas (
                id_producto,
                id_caracteristica,
                id_valor,
                valor_texto,
                valor_numero
            )
            VALUES (
                v_producto_id,
                v_interpretacion.id_caracteristica_destino,
                v_valor_id,
                v_codigo_valor,
                v_valor_numero
            )
            ON CONFLICT DO NOTHING;
        END IF;
    END LOOP;
    RETURN v_producto_id;
END;
$$;



---CREAR LA TABLA DE EXISTENCIAS FÍSICAS DE ALMACÉN ASOCIANDO LOS PRODUCTOS CON SU UBICACIÓN Y PROPIEDADES
CREATE TABLE public.inventario (
    id_inventario SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    ubicacion VARCHAR(100) NOT NULL,
    quimica VARCHAR(100) NOT NULL DEFAULT 'NO_ESPECIFICADA',
    cantidad_disponible NUMERIC(12,3) NOT NULL DEFAULT 0,
    stock_minimo_critico NUMERIC(12,3) NOT NULL DEFAULT 0,
    stock_minimo_alerta NUMERIC(12,3) NOT NULL DEFAULT 0,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventario_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE RESTRICT,
    CONSTRAINT chk_cantidad_disponible
        CHECK (cantidad_disponible >= 0),
    CONSTRAINT chk_stock_minimo_critico
        CHECK (stock_minimo_critico >= 0),
    CONSTRAINT chk_stock_minimo_alerta
        CHECK (stock_minimo_alerta >= 0),
    CONSTRAINT chk_stock_alerta_mayor_critico
        CHECK (stock_minimo_alerta >= stock_minimo_critico),
    CONSTRAINT uq_producto_ubicacion_quimica
        UNIQUE (id_producto, ubicacion, quimica)
);



---RECALCULAR LOS ESTADOS DE ALERTA
CREATE OR REPLACE FUNCTION public.disparar_evaluacion_alertas_stock()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    PERFORM public.evaluar_alertas_stock();
    RETURN NULL;
END;
$function$;



---PROPAGAR LA REGLA DE MÍNIMOS
CREATE OR REPLACE FUNCTION public.propagar_minimos_por_producto_tipo()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_id_familia INTEGER;
    v_tipo_origen VARCHAR(150);
BEGIN
    IF pg_trigger_depth() > 1 THEN
        RETURN NEW;
    END IF;
    SELECT id_familia
    INTO v_id_familia
    FROM public.productos
    WHERE id_producto = NEW.id_producto;
    SELECT COALESCE(
        (
            SELECT vc.nombre_valor
            FROM public.producto_caracteristicas pc
            JOIN public.valores_caracteristica vc
                ON vc.id_valor = pc.id_valor
            JOIN public.caracteristicas_producto c
                ON c.id_caracteristica = pc.id_caracteristica
            WHERE pc.id_producto = NEW.id_producto
              AND c.codigo_caracteristica = 'TIPO'
            LIMIT 1
        ),
        'GENERAL'
    )
    INTO v_tipo_origen;
    UPDATE public.inventario
    SET
        stock_minimo_alerta = NEW.stock_minimo_alerta,
        stock_minimo_critico = NEW.stock_minimo_critico,
        fecha_actualizacion = CURRENT_TIMESTAMP
    WHERE id_inventario <> NEW.id_inventario
      AND id_producto IN (
          SELECT p_sub.id_producto
          FROM public.productos p_sub
          WHERE p_sub.id_familia = v_id_familia
            AND EXISTS (
                SELECT 1
                FROM public.producto_caracteristicas pc_sub
                JOIN public.caracteristicas_producto c_sub
                    ON c_sub.id_caracteristica = pc_sub.id_caracteristica
                JOIN public.valores_caracteristica vc_sub
                    ON vc_sub.id_valor = pc_sub.id_valor
                WHERE pc_sub.id_producto = p_sub.id_producto
                  AND c_sub.codigo_caracteristica = 'TIPO'
                  AND COALESCE(
                      pc_sub.valor_texto,
                      vc_sub.nombre_valor,
                      'GENERAL'
                  ) = v_tipo_origen
            )
      );

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_propagar_minimos_inventario
AFTER UPDATE OF stock_minimo_alerta, stock_minimo_critico
ON public.inventario
FOR EACH ROW
EXECUTE FUNCTION public.propagar_minimos_por_producto_tipo();



---EVALUAR LAS ALERTAS DE STOCK DE CADA ID
CREATE OR REPLACE FUNCTION public.evaluar_alertas_stock()
RETURNS void
LANGUAGE plpgsql
AS $function$
DECLARE
    r RECORD;
    v_estado_anterior VARCHAR(20);
    v_estado_nuevo VARCHAR(20);
BEGIN
    WITH tipos_producto AS (
        SELECT
            pc.id_producto,
            STRING_AGG(
                DISTINCT pc.id_valor::TEXT,
                ',' ORDER BY pc.id_valor::TEXT
            ) AS firma_tipos
        FROM public.producto_caracteristicas pc
        WHERE pc.id_caracteristica = 1
          AND pc.id_valor IS NOT NULL
        GROUP BY pc.id_producto
    ),
    productos_elegibles AS (
        SELECT
            s.id_producto,
            s.id_quimica
        FROM public.vista_stock_por_producto_quimica s
        WHERE EXISTS (
            SELECT 1
            FROM public.configuracion_minimos_stock c
            WHERE c.id_familia = s.id_familia
              AND c.id_quimica = s.id_quimica
              AND c.firma_tipos = COALESCE(
                    (
                        SELECT tp.firma_tipos
                        FROM tipos_producto tp
                        WHERE tp.id_producto = s.id_producto
                    ),
                    ''
              )
              AND c.activo = TRUE
              AND c.configurada = TRUE
        )
        OR EXISTS (
            SELECT 1
            FROM public.exclusiones_alertas_producto e
            WHERE e.id_producto = s.id_producto
              AND e.id_quimica = s.id_quimica
              AND e.activo = TRUE
        )
    )
    DELETE FROM public.estado_alertas_stock ea
    WHERE NOT EXISTS (
        SELECT 1
        FROM productos_elegibles pe
        WHERE pe.id_producto = ea.id_producto
          AND pe.id_quimica = ea.id_quimica
    );

    -- Evaluar cada producto y química por separado.
    FOR r IN
        WITH tipos_producto AS (
            SELECT
                pc.id_producto,
                STRING_AGG(
                    DISTINCT pc.id_valor::TEXT,
                    ',' ORDER BY pc.id_valor::TEXT
                ) AS firma_tipos
            FROM public.producto_caracteristicas pc
            WHERE pc.id_caracteristica = 1
              AND pc.id_valor IS NOT NULL
            GROUP BY pc.id_producto
        )
        SELECT
            s.id_producto,
            s.id_codigo,
            s.id_quimica,
            s.stock_total,
            c.stock_minimo_alerta,
            c.stock_minimo_critico,
            EXISTS (
                SELECT 1
                FROM public.exclusiones_alertas_producto e
                WHERE e.id_producto = s.id_producto
                  AND e.id_quimica = s.id_quimica
                  AND e.activo = TRUE
            ) AS excluido
        FROM public.vista_stock_por_producto_quimica s
        LEFT JOIN public.configuracion_minimos_stock c
            ON c.id_familia = s.id_familia
           AND c.id_quimica = s.id_quimica
           AND c.firma_tipos = COALESCE(
                (
                    SELECT tp.firma_tipos
                    FROM tipos_producto tp
                    WHERE tp.id_producto = s.id_producto
                ),
                ''
           )
           AND c.activo = TRUE
           AND c.configurada = TRUE
        WHERE c.id_familia IS NOT NULL
           OR EXISTS (
                SELECT 1
                FROM public.exclusiones_alertas_producto e
                WHERE e.id_producto = s.id_producto
                  AND e.id_quimica = s.id_quimica
                  AND e.activo = TRUE
           )
        ORDER BY s.id_codigo, s.id_quimica
    LOOP
        -- Determinar el estado correspondiente.
        IF r.excluido THEN
            v_estado_nuevo := 'EXCLUIDO';
        ELSIF r.stock_total <= r.stock_minimo_critico THEN
            v_estado_nuevo := 'CRITICO';
        ELSIF r.stock_total <= r.stock_minimo_alerta THEN
            v_estado_nuevo := 'BAJO_STOCK';
        ELSE
            v_estado_nuevo := 'NORMAL';
        END IF;

        -- Consultar el estado anterior.
        SELECT ea.estado_actual
        INTO v_estado_anterior
        FROM public.estado_alertas_stock ea
        WHERE ea.id_producto = r.id_producto
          AND ea.id_quimica = r.id_quimica;

        -- Insertar o actualizar el estado vigente.
        INSERT INTO public.estado_alertas_stock (
            id_producto,
            id_quimica,
            stock_total,
            stock_minimo_alerta,
            stock_minimo_critico,
            estado_actual,
            fecha_ultima_evaluacion,
            fecha_cambio_estado
        )
        VALUES (
            r.id_producto,
            r.id_quimica,
            r.stock_total,
            COALESCE(r.stock_minimo_alerta, 0),
            COALESCE(r.stock_minimo_critico, 0),
            v_estado_nuevo,
            CURRENT_TIMESTAMP,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (id_producto, id_quimica)
        DO UPDATE SET
            stock_total = EXCLUDED.stock_total,
            stock_minimo_alerta = EXCLUDED.stock_minimo_alerta,
            stock_minimo_critico = EXCLUDED.stock_minimo_critico,
            estado_actual = EXCLUDED.estado_actual,
            fecha_ultima_evaluacion = CURRENT_TIMESTAMP,
            fecha_cambio_estado =
                CASE
                    WHEN public.estado_alertas_stock.estado_actual
                         IS DISTINCT FROM EXCLUDED.estado_actual
                    THEN CURRENT_TIMESTAMP
                    ELSE public.estado_alertas_stock.fecha_cambio_estado
                END;

        -- Notificar únicamente cambios hacia alertas reales.
        IF NOT r.excluido
           AND v_estado_nuevo IN ('BAJO_STOCK', 'CRITICO')
           AND v_estado_anterior IS DISTINCT FROM v_estado_nuevo
        THEN
            INSERT INTO public.notificaciones_sistema (
                id_producto,
                id_quimica,
                tipo_alerta,
                mensaje_corto,
                leida,
                fecha_hora
            )
            VALUES (
                r.id_producto,
                r.id_quimica,
                v_estado_nuevo,
                LEFT(
                    CASE
                        WHEN v_estado_nuevo = 'CRITICO' THEN
                            'Stock crítico: '
                        ELSE
                            'Stock bajo: '
                    END
                    || r.id_codigo
                    || '. Disponible: '
                    || TRIM(TO_CHAR(
                        r.stock_total,
                        'FM999999990.###'
                    )),
                    250
                ),
                FALSE,
                CURRENT_TIMESTAMP
            );
        END IF;
    END LOOP;
END;
$function$;

CREATE TRIGGER trg_evaluar_alertas_exclusion_insert
AFTER INSERT ON public.exclusiones_alertas_producto
FOR EACH ROW
WHEN (NEW.activo = TRUE)
EXECUTE FUNCTION public.disparar_evaluacion_alertas_stock();

CREATE TRIGGER trg_evaluar_alertas_exclusion_update
AFTER UPDATE OF activo ON public.exclusiones_alertas_producto
FOR EACH ROW
WHEN (OLD.activo IS DISTINCT FROM NEW.activo)
EXECUTE FUNCTION public.disparar_evaluacion_alertas_stock();



---REVISAR QUÉ PRODUCTOS TIENEN BAJO STOCK
CREATE OR REPLACE FUNCTION public.evaluar_bajo_stock_global_familia()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_codigo_prod VARCHAR(150);
    v_tipo_prod VARCHAR(150);
BEGIN
    -- Si la cantidad disponible de este ID es menor o igual a su umbral, preparamos la alerta
    IF NEW.cantidad_disponible <= NEW.stock_minimo_alerta THEN

        -- Extraemos el código e información
        SELECT id_codigo
        INTO v_codigo_prod
        FROM public.productos
        WHERE id_producto = NEW.id_producto;

        SELECT COALESCE(
            (
                SELECT vc.nombre_valor
                FROM public.producto_caracteristicas pc
                JOIN public.valores_caracteristica vc
                    ON vc.id_valor = pc.id_valor
                WHERE pc.id_producto = NEW.id_producto
                  AND pc.id_caracteristica = 1
                LIMIT 1
            ),
            'GENERAL'
        )
        INTO v_tipo_prod;

        -- Control de duplicación
        IF NOT EXISTS (
            SELECT 1
            FROM public.notificaciones_sistema
            WHERE tipo_alerta = 'BAJO_STOCK'
              AND leida = FALSE
              AND id_producto = NEW.id_producto
        ) THEN
            INSERT INTO public.notificaciones_sistema (
                id_producto,
                tipo_alerta,
                mensaje_corto,
                leida,
                fecha_hora
            )
            VALUES (
                NEW.id_producto,
                'BAJO_STOCK',
                'Alerta de Inventario: El artículo [' || v_codigo_prod ||
                '] tiene bajo stock. Disponible: ' ||
                TRIM(TO_CHAR(NEW.cantidad_disponible, 'FM999990.###')),
                FALSE,
                CURRENT_TIMESTAMP
            );
        END IF;
    END IF;
    RETURN NEW;
END;
$$;



---CREAR EL HISTORIAL DE ENTRADAS Y SALIDAS USANDO FOLIOS AUTOMÁTICOS
CREATE TABLE public.movimientos_inventario (
    id_movimiento SERIAL PRIMARY KEY,
    id_operacion INTEGER NOT NULL,
    folio_ticket BIGINT NOT NULL,
    id_producto INTEGER NOT NULL,
    ubicacion VARCHAR(100) NOT NULL,
    quimica VARCHAR(100) NOT NULL DEFAULT 'NO_ESPECIFICADA',
    accion VARCHAR(20) NOT NULL,
    cantidad_operacion NUMERIC(12,3) NOT NULL,
    usuario VARCHAR(50) NOT NULL,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    observaciones TEXT,
    area_destino VARCHAR(100),
    uso_movimiento TEXT,
    CONSTRAINT fk_movimiento_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE RESTRICT,
    CONSTRAINT fk_movimiento_operacion
        FOREIGN KEY (id_operacion)
        REFERENCES public.operaciones_inventario(id_operacion)
        ON DELETE RESTRICT,
    CONSTRAINT chk_accion_movimiento
        CHECK (accion IN ('AÑADIR', 'RETIRAR')),
    CONSTRAINT chk_cantidad_movimiento
        CHECK (cantidad_operacion > 0)
);



---VALIDAR QUE CADA MOVIMIENTO PERTENEZCA A UNA OPERACIÓN ACTIVA
CREATE OR REPLACE FUNCTION public.procesar_movimiento_inventario()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
DECLARE
    v_folio_ticket BIGINT;
    v_estado VARCHAR(20);
BEGIN
    -- Obtener folio y estado de la operación
    SELECT folio_ticket, estado
    INTO v_folio_ticket, v_estado
    FROM public.operaciones_inventario
    WHERE id_operacion = NEW.id_operacion;

    -- Verificar que la operación exista
    IF NOT FOUND THEN
        RAISE EXCEPTION
            'No se pudo obtener la operación %',
            NEW.id_operacion;
    END IF;

    -- Solo permitir movimientos en operaciones iniciadas
    IF v_estado <> 'INICIADA' THEN
        RAISE EXCEPTION
            'La operación % no permite movimientos porque está en estado %',
            NEW.id_operacion,
            v_estado;
    END IF;

    -- Asignar automáticamente el folio
    NEW.folio_ticket := v_folio_ticket;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER trigger_procesar_movimiento_inventario
BEFORE INSERT ON public.movimientos_inventario
FOR EACH ROW
EXECUTE FUNCTION public.procesar_movimiento_inventario();



---VALIDAR QUE LOS PRODUCTOS SE ACTUALICEN SOLO CON OPERACIONES CONFIRMADAS
CREATE OR REPLACE FUNCTION public.validar_productos_activos_cierre()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
DECLARE
    v_codigo_producto VARCHAR(150);
    v_producto_activo BOOLEAN;
    v_familia_activa BOOLEAN;
    v_quimica VARCHAR(100);
    v_quimica_activa BOOLEAN;
    v_quimica_existe BOOLEAN;
    v_ubicacion VARCHAR(100);
    v_ubicacion_activa BOOLEAN;
    v_ubicacion_existe BOOLEAN;
BEGIN

    -- Solo validar cuando una operación pasa de INICIADA a CONFIRMADA.
    IF OLD.estado = 'INICIADA'
       AND NEW.estado = 'CONFIRMADA' THEN

        --Validar que el producto y su familia sigan activos.
        SELECT
            p.id_codigo,
            p.activo,
            f.activo
        INTO
            v_codigo_producto,
            v_producto_activo,
            v_familia_activa
        FROM public.movimientos_inventario m
        INNER JOIN public.productos p
            ON p.id_producto = m.id_producto
        INNER JOIN public.familias_producto f
            ON f.id_familia = p.id_familia
        WHERE m.id_operacion = NEW.id_operacion
          AND (
              p.activo IS NOT TRUE
              OR f.activo IS NOT TRUE
          )
        ORDER BY m.id_movimiento
        LIMIT 1;
        IF FOUND THEN
            IF v_producto_activo IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: el producto % está inactivo.',
                    v_codigo_producto;
            END IF;
            IF v_familia_activa IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: el producto % pertenece a una familia inactiva.',
                    v_codigo_producto;
            END IF;
        END IF;

        --Validar que las químicas de los movimientos existan y sigan activas.
        SELECT
            m.quimica,
            q.activo,
            (q.id_quimica IS NOT NULL)
        INTO
            v_quimica,
            v_quimica_activa,
            v_quimica_existe
        FROM public.movimientos_inventario m
        LEFT JOIN public.quimicas_inventario q
            ON UPPER(BTRIM(q.nombre_quimica)) =
               UPPER(BTRIM(m.quimica))
        WHERE m.id_operacion = NEW.id_operacion
          AND (
              q.id_quimica IS NULL
              OR q.activo IS NOT TRUE
          )
        ORDER BY m.id_movimiento
        LIMIT 1;
        IF FOUND THEN
            IF v_quimica_existe IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: la química "%" ya no existe en el catálogo.',
                    v_quimica;
            END IF;
            IF v_quimica_activa IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: la química "%" está inactiva.',
                    v_quimica;
            END IF;
        END IF;

        -- Validar que las ubicaciones existan y sigan activas.
        SELECT
            m.ubicacion,
            u.activo,
            (u.id_ubicacion IS NOT NULL)
        INTO
            v_ubicacion,
            v_ubicacion_activa,
            v_ubicacion_existe
        FROM public.movimientos_inventario m
        LEFT JOIN public.ubicaciones_inventario u
            ON UPPER(BTRIM(u.nombre_ubicacion)) =
               UPPER(BTRIM(m.ubicacion))
        WHERE m.id_operacion = NEW.id_operacion
          AND (
              u.id_ubicacion IS NULL
              OR u.activo IS NOT TRUE
          )
        ORDER BY m.id_movimiento
        LIMIT 1;
        IF FOUND THEN
            IF v_ubicacion_existe IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: la ubicación "%" ya no existe en el catálogo.',
                    v_ubicacion;
            END IF;
            IF v_ubicacion_activa IS NOT TRUE THEN
                RAISE EXCEPTION
                    'No se puede confirmar el ticket: la ubicación "%" está inactiva.',
                    v_ubicacion;
            END IF;
        END IF;
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER trigger_validar_productos_activos_cierre
BEFORE UPDATE OF estado ON public.operaciones_inventario
FOR EACH ROW
EXECUTE FUNCTION public.validar_productos_activos_cierre();



---BLOQUEAR TRANSACCIONES DE PRODUCTOS SIN CONFIGURAR
CREATE OR REPLACE FUNCTION public.validar_candado_revision_producto()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
DECLARE
    v_requiere_revision BOOLEAN;
    v_codigo_producto VARCHAR(150);
    v_producto_activo BOOLEAN;
    v_familia_activa BOOLEAN;
    v_id_quimica INTEGER;
    v_quimica_activa BOOLEAN;
    v_id_ubicacion INTEGER;
    v_ubicacion_activa BOOLEAN;
BEGIN
    -- Consultar producto y familia
    SELECT
        p.requiere_revision,
        p.id_codigo,
        p.activo,
        f.activo
    INTO
        v_requiere_revision,
        v_codigo_producto,
        v_producto_activo,
        v_familia_activa
    FROM public.productos p
    INNER JOIN public.familias_producto f
        ON f.id_familia = p.id_familia
    WHERE p.id_producto = NEW.id_producto;
    IF NOT FOUND THEN
        RAISE EXCEPTION
            'No se encontró el producto asociado al movimiento.';
    END IF;

    -- Bloquear productos inactivos
    IF v_producto_activo IS NOT TRUE THEN
        RAISE EXCEPTION
            'Movimiento rechazado: el producto % está inactivo.',
            v_codigo_producto;
    END IF;

    -- Bloquear familias inactivas
    IF v_familia_activa IS NOT TRUE THEN
        RAISE EXCEPTION
            'Movimiento rechazado: el producto % pertenece a una familia inactiva.',
            v_codigo_producto;
    END IF;

    -- Validar química
    SELECT id_quimica, activo
    INTO v_id_quimica, v_quimica_activa
    FROM public.quimicas_inventario
    WHERE UPPER(BTRIM(nombre_quimica)) =
          UPPER(BTRIM(NEW.quimica));
    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Movimiento rechazado: la química "%" no existe en el catálogo.',
            NEW.quimica;
    END IF;
    IF v_quimica_activa IS NOT TRUE THEN
        RAISE EXCEPTION
            'Movimiento rechazado: la química "%" está inactiva.',
            NEW.quimica;
    END IF;

    -- Validar ubicación
    SELECT id_ubicacion, activo
    INTO v_id_ubicacion, v_ubicacion_activa
    FROM public.ubicaciones_inventario
    WHERE UPPER(BTRIM(nombre_ubicacion)) =
          UPPER(BTRIM(NEW.ubicacion));
    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Movimiento rechazado: la ubicación "%" no existe en el catálogo.',
            NEW.ubicacion;
    END IF;
    IF v_ubicacion_activa IS NOT TRUE THEN
        RAISE EXCEPTION
            'Movimiento rechazado: la ubicación "%" está inactiva.',
            NEW.ubicacion;
    END IF;

    -- Conservar el comportamiento de productos pendientes
    IF v_requiere_revision = TRUE THEN
        IF NEW.accion = 'RETIRAR' THEN
            RAISE EXCEPTION
                'Operación cancelada: El producto % está retenido en el limbo contable y no tiene stock disponible para retiro hasta ser configurado por un administrador.',
                v_codigo_producto;
        END IF;
        IF NEW.accion = 'AÑADIR' THEN
            INSERT INTO public.notificaciones_sistema (
                id_producto,
                tipo_alerta,
                mensaje_corto
            )
            VALUES (
                NEW.id_producto,
                'DESCONOCIDO',
                'Aviso: Se añadieron '
                || NEW.cantidad_operacion
                || ' pza(s) adicionales al producto retenido '
                || v_codigo_producto
                || '. Sigue pendiente de configuración.'
            );
        END IF;
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER trigger_validar_candado_revision_producto
BEFORE INSERT ON public.movimientos_inventario
FOR EACH ROW
EXECUTE FUNCTION public.validar_candado_revision_producto();



---PROTEGER LA TABLA DE OPERACIONES CONTRA ACTUALIZACIONES MANUALES O ACCIDENTALES
CREATE OR REPLACE FUNCTION public.proteger_estado_operacion()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN

    --Permitir el cambio solo si está autorizado
    IF current_setting('app.cerrar_operacion', true) = 'SI' THEN
        RETURN NEW;
    END IF;

    --Bloquear cualquier cambio directo de estado
    IF NEW.estado IS DISTINCT FROM OLD.estado THEN
        RAISE EXCEPTION
            'No se puede modificar directamente el estado de la operación %.',
            OLD.id_operacion;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trigger_proteger_estado_operacion
BEFORE UPDATE ON public.operaciones_inventario
FOR EACH ROW
EXECUTE FUNCTION public.proteger_estado_operacion();



---CAMBIAR EL ESTADO DE LA OPERACIÓN PENDIENTE 
CREATE OR REPLACE FUNCTION public.cerrar_operacion_inventario(
    p_id_operacion integer,
    p_estado_final character varying
)
RETURNS void
LANGUAGE plpgsql
AS $function$
DECLARE
    v_estado_actual VARCHAR(20);
    v_movimiento RECORD;
    v_id_inventario INTEGER;
    v_stock_actual NUMERIC(12,3);
    v_folio BIGINT;
    v_usuario VARCHAR;
BEGIN
    SELECT estado, folio_ticket, usuario
    INTO v_estado_actual, v_folio, v_usuario
    FROM public.operaciones_inventario
    WHERE id_operacion = p_id_operacion
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'No existe la operación %', p_id_operacion;
    END IF;
    IF p_estado_final NOT IN ('CONFIRMADA', 'CANCELADA') THEN
        RAISE EXCEPTION 'Estado final no válido: %', p_estado_final;
    END IF;
    IF v_estado_actual <> 'INICIADA' THEN
        RAISE EXCEPTION
            'La operación % ya está en estado % y no puede cerrarse nuevamente',
            p_id_operacion, v_estado_actual;
    END IF;
    IF p_estado_final = 'CONFIRMADA' THEN
        FOR v_movimiento IN
            SELECT
                id_producto,
                ubicacion,
                quimica,
                accion,
                cantidad_operacion
            FROM public.movimientos_inventario
            WHERE id_operacion = p_id_operacion
            ORDER BY id_movimiento
        LOOP
            SELECT id_inventario, cantidad_disponible
            INTO v_id_inventario, v_stock_actual
            FROM public.inventario
            WHERE id_producto = v_movimiento.id_producto
              AND ubicacion = v_movimiento.ubicacion
              AND quimica = v_movimiento.quimica
            FOR UPDATE;
            IF NOT FOUND THEN
                IF v_movimiento.accion = 'RETIRAR' THEN
                    RAISE EXCEPTION
                        'No existe inventario para retirar el producto %, ubicación % y química %',
                        v_movimiento.id_producto,
                        v_movimiento.ubicacion,
                        v_movimiento.quimica;
                END IF;
                INSERT INTO public.inventario (
                    id_producto,
                    ubicacion,
                    quimica,
                    cantidad_disponible,
                    stock_minimo_critico,
                    stock_minimo_alerta,
                    fecha_actualizacion
                )
                VALUES (
                    v_movimiento.id_producto,
                    v_movimiento.ubicacion,
                    v_movimiento.quimica,
                    0, 0, 0,
                    CURRENT_TIMESTAMP
                )
                RETURNING id_inventario, cantidad_disponible
                INTO v_id_inventario, v_stock_actual;
            END IF;
            IF v_movimiento.accion = 'AÑADIR' THEN
                UPDATE public.inventario
                SET cantidad_disponible =
                        cantidad_disponible + v_movimiento.cantidad_operacion,
                    fecha_actualizacion = CURRENT_TIMESTAMP
                WHERE id_inventario = v_id_inventario;
            ELSIF v_movimiento.accion = 'RETIRAR' THEN
                IF v_stock_actual < v_movimiento.cantidad_operacion THEN
                    RAISE EXCEPTION
                        'Stock insuficiente para el producto %. Disponible: %, solicitado: %',
                        v_movimiento.id_producto,
                        v_stock_actual,
                        v_movimiento.cantidad_operacion;
                END IF;
                UPDATE public.inventario
                SET cantidad_disponible =
                        cantidad_disponible - v_movimiento.cantidad_operacion,
                    fecha_actualizacion = CURRENT_TIMESTAMP
                WHERE id_inventario = v_id_inventario;
            ELSE
                RAISE EXCEPTION
                    'Acción de movimiento no válida: %',
                    v_movimiento.accion;
            END IF;
        END LOOP;
        PERFORM public.evaluar_alertas_stock();
        INSERT INTO public.notificaciones_sistema (
            id_producto,
            id_quimica,
            tipo_alerta,
            mensaje_corto
        )
        SELECT DISTINCT
            p.id_producto,
            e.id_quimica,
            'EXCLUSION_STOCK',
            LEFT(
                'El producto ' || p.id_codigo ||
                CASE
                    WHEN UPPER(BTRIM(q.nombre_quimica)) = 'NO_ESPECIFICADA'
                    THEN ''
                    ELSE ' (' || q.nombre_quimica || ')'
                END ||
                ' está actualmente excluido.',
                250
            )
        FROM public.movimientos_inventario m
        INNER JOIN public.productos p
            ON p.id_producto = m.id_producto
        INNER JOIN public.exclusiones_alertas_producto e
            ON e.id_producto = m.id_producto
           AND e.activo = TRUE
        INNER JOIN public.quimicas_inventario q
            ON q.id_quimica = e.id_quimica
           AND UPPER(BTRIM(q.nombre_quimica)) =
               UPPER(BTRIM(m.quimica))
        WHERE m.id_operacion = p_id_operacion;
    ELSIF p_estado_final = 'CANCELADA' THEN
        INSERT INTO public.notificaciones_sistema (
            id_operacion,
            tipo_alerta,
            mensaje_corto,
            leida,
            fecha_hora
        )
        VALUES (
            p_id_operacion,
            'OPERACION_CANCELADA',
            LEFT(
                FORMAT(
                    'La operación con folio %s del usuario %s fue cancelada. Sus movimientos no se aplicaron al inventario.',
                    COALESCE(v_folio::TEXT, 'SIN FOLIO'),
                    COALESCE(v_usuario, 'SIN USUARIO')
                ),
                250
            ),
            FALSE,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (id_operacion)
        WHERE tipo_alerta = 'OPERACION_CANCELADA'
          AND id_operacion IS NOT NULL
        DO UPDATE SET
            leida = FALSE,
            fecha_hora = CURRENT_TIMESTAMP,
            mensaje_corto = EXCLUDED.mensaje_corto;
    END IF;
    BEGIN
        PERFORM set_config('app.cerrar_operacion', 'SI', true);
        UPDATE public.operaciones_inventario
        SET estado = p_estado_final,
            fecha_fin = CURRENT_TIMESTAMP
        WHERE id_operacion = p_id_operacion;
        PERFORM set_config('app.cerrar_operacion', 'NO', true);
    EXCEPTION
        WHEN OTHERS THEN
            PERFORM set_config('app.cerrar_operacion', 'NO', true);
            RAISE;
    END;
END;
$function$;



---SINCRONIZACIÓN ENTRE PRODUCTOS, CONFIGURACIONES DE MÍNIMOS, EXCLUSIONES Y NOTIFICACIONES
CREATE OR REPLACE FUNCTION public.sincronizar_configuracion_alertas_producto(
    p_id_producto INTEGER,
    p_id_quimica INTEGER
)
RETURNS void
LANGUAGE plpgsql
AS $function$
DECLARE
    v_id_familia INTEGER;
    v_firma_tipos TEXT;
    v_id_configuracion INTEGER;
    v_configurada BOOLEAN;
BEGIN
    -- Validar que la química exista en el catálogo.
    PERFORM 1
    FROM public.quimicas_inventario
    WHERE id_quimica = p_id_quimica;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'La química % no existe en el catálogo', p_id_quimica;
    END IF;

    -- Obtener familia y firma de tipos del producto.
    SELECT
        p.id_familia,
        COALESCE(
            STRING_AGG(
                DISTINCT pc.id_valor::TEXT,
                ',' ORDER BY pc.id_valor::TEXT
            ),
            ''
        )
    INTO v_id_familia, v_firma_tipos
    FROM public.productos p
    LEFT JOIN public.producto_caracteristicas pc
        ON pc.id_producto = p.id_producto
       AND pc.id_caracteristica = 1
       AND pc.id_valor IS NOT NULL
    WHERE p.id_producto = p_id_producto
    GROUP BY p.id_familia;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'No existe el producto %', p_id_producto;
    END IF;

    -- Crear la configuración general si todavía no existe.
    INSERT INTO public.configuracion_minimos_stock (
        id_familia,
        id_valor_tipo,
        id_quimica,
        stock_minimo_critico,
        stock_minimo_alerta,
        activo,
        firma_tipos,
        configurada
    )
    VALUES (
        v_id_familia,
        NULL,
        p_id_quimica,
        0,
        0,
        TRUE,
        v_firma_tipos,
        FALSE
    )
    ON CONFLICT (id_familia, id_quimica, firma_tipos)
    DO NOTHING;

    -- Obtener la configuración correspondiente.
    SELECT
        id_configuracion,
        configurada
    INTO
        v_id_configuracion,
        v_configurada
    FROM public.configuracion_minimos_stock
    WHERE id_familia = v_id_familia
      AND id_quimica = p_id_quimica
      AND firma_tipos = v_firma_tipos;

    IF v_id_configuracion IS NULL THEN
        RAISE EXCEPTION
            'No se pudo recuperar la configuración para producto % y química %',
            p_id_producto,
            p_id_quimica;
    END IF;

    -- Registrar los tipos que pertenecen a esta configuración.
    INSERT INTO public.configuracion_minimos_tipos (
        id_configuracion,
        id_valor_tipo
    )
    SELECT DISTINCT
        v_id_configuracion,
        pc.id_valor
    FROM public.producto_caracteristicas pc
    WHERE pc.id_producto = p_id_producto
      AND pc.id_caracteristica = 1
      AND pc.id_valor IS NOT NULL
    ON CONFLICT (id_configuracion, id_valor_tipo)
    DO NOTHING;

    -- Crear la exclusión individual si todavía no existe.
    INSERT INTO public.exclusiones_alertas_producto (
        id_producto,
        id_quimica,
        activo
    )
    VALUES (
        p_id_producto,
        p_id_quimica,
        FALSE
    )
    ON CONFLICT (id_producto, id_quimica)
    DO NOTHING;

    -- Generar o actualizar el recordatorio mientras siga pendiente.
    IF v_configurada = FALSE THEN
        INSERT INTO public.notificaciones_sistema (
            id_producto,
            id_quimica,
            id_configuracion,
            tipo_alerta,
            mensaje_corto,
            leida,
            fecha_hora
        )
        VALUES (
            p_id_producto,
            p_id_quimica,
            v_id_configuracion,
            'PENDIENTE_CONFIG',
            'Configuración de alertas de stock pendiente para la combinación del ID '
            || (
                SELECT p.id_codigo
                FROM public.productos p
                WHERE p.id_producto = p_id_producto
            ),
            FALSE,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (id_producto, id_quimica)
        WHERE tipo_alerta = 'PENDIENTE_CONFIG'
          AND leida = FALSE
        DO UPDATE
        SET id_configuracion = EXCLUDED.id_configuracion;

    ELSE

        -- Cerrar recordatorios anteriores si ya fue configurada.
        UPDATE public.notificaciones_sistema
        SET leida = TRUE
        WHERE id_producto = p_id_producto
          AND id_quimica = p_id_quimica
          AND tipo_alerta = 'PENDIENTE_CONFIG'
          AND leida = FALSE;
    END IF;
END;
$function$;



---TRIGGER AUTOMÁTICO PARA SINCRONIZAR ALERTAS Y EXCLUSIONES AL INGRESAR INVENTARIO
CREATE OR REPLACE FUNCTION public.trg_fn_sincronizar_alertas_inventario()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
DECLARE
    v_id_quimica INTEGER;
BEGIN
    SELECT id_quimica
    INTO v_id_quimica
    FROM public.quimicas_inventario
    WHERE UPPER(BTRIM(nombre_quimica)) = UPPER(BTRIM(NEW.quimica))
    LIMIT 1;
    IF v_id_quimica IS NOT NULL THEN
        PERFORM public.sincronizar_configuracion_alertas_producto(
            NEW.id_producto,
            v_id_quimica
        );
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER trg_sincronizar_alertas_inventario
AFTER INSERT OR UPDATE OF quimica ON public.inventario
FOR EACH ROW
EXECUTE FUNCTION public.trg_fn_sincronizar_alertas_inventario();



---REGISTRAR TODAS LAS ACCIONES IMPORTANTES QUE HACEN LOS USUARIOS
CREATE TABLE public.auditoria_sistema (
    id_auditoria BIGSERIAL PRIMARY KEY,
    id_usuario INTEGER,
    accion VARCHAR(30) NOT NULL,
    tabla_afectada VARCHAR(100) NOT NULL,
    id_registro_afectado BIGINT,
    datos_anteriores JSONB,
    datos_nuevos JSONB,
    descripcion TEXT,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_auditoria_usuario
        FOREIGN KEY (id_usuario)
        REFERENCES public.usuarios_sistema(id_usuario)
        ON DELETE SET NULL,
    CONSTRAINT chk_accion_auditoria
        CHECK (
            accion IN (
                'CREAR',
                'MODIFICAR',
                'ELIMINAR',
                'ACTIVAR',
                'DESACTIVAR',
                'LOGIN',
                'LOGOUT'
            )
        )
); 



---REGISTRO PARAMÉTRICO DE NOTIFICACIONES Y ALERTAS
CREATE TABLE public.notificaciones_sistema (
    id_notificacion SERIAL PRIMARY KEY,
    id_producto INTEGER,
    id_usuario INTEGER,
    id_quimica INTEGER,
    id_operacion INTEGER,
    id_auditoria BIGINT,
    id_configuracion INTEGER,
    tipo_alerta VARCHAR(50) NOT NULL DEFAULT 'INFO',
    mensaje_corto VARCHAR(250) NOT NULL,
    leida BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notificacion_producto
        FOREIGN KEY (id_producto)
        REFERENCES public.productos(id_producto)
        ON DELETE CASCADE,
    CONSTRAINT fk_notificacion_usuario
        FOREIGN KEY (id_usuario)
        REFERENCES public.usuarios_sistema(id_usuario)
        ON DELETE SET NULL,
    CONSTRAINT fk_notificacion_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES public.quimicas_inventario(id_quimica)
        ON DELETE SET NULL,
    CONSTRAINT fk_notificaciones_operacion
        FOREIGN KEY (id_operacion)
        REFERENCES public.operaciones_inventario(id_operacion),
    CONSTRAINT fk_notificacion_auditoria
        FOREIGN KEY (id_auditoria)
        REFERENCES public.auditoria_sistema(id_auditoria)
        ON DELETE SET NULL,
    CONSTRAINT fk_notificacion_configuracion
        FOREIGN KEY (id_configuracion)
        REFERENCES public.configuracion_minimos_stock(id_configuracion)
        ON DELETE SET NULL,
    CONSTRAINT chk_tipo_alerta_notificacion
        CHECK (
            tipo_alerta IN (
                'INFO',
                'BAJO_STOCK',
                'DESCONOCIDO',
                'AUDITORIA',
                'CRITICO',
                'PENDIENTE_CONFIG',
                'EXCLUSION_STOCK',
                'OPERACION_PENDIENTE',
                'OPERACION_CANCELADA'
            )
        )
);

CREATE UNIQUE INDEX uq_notificacion_pendiente_config
ON public.notificaciones_sistema (id_producto, id_quimica)
WHERE tipo_alerta = 'PENDIENTE_CONFIG'
  AND leida = FALSE;

CREATE UNIQUE INDEX uq_notif_operacion_pendiente
ON public.notificaciones_sistema (id_operacion)
WHERE tipo_alerta = 'OPERACION_PENDIENTE'
  AND id_operacion IS NOT NULL;

CREATE UNIQUE INDEX uq_notif_operacion_cancelada
ON public.notificaciones_sistema (id_operacion)
WHERE tipo_alerta = 'OPERACION_CANCELADA'
  AND id_operacion IS NOT NULL;

CREATE INDEX idx_notificaciones_auditoria
ON public.notificaciones_sistema (id_auditoria)
WHERE id_auditoria IS NOT NULL;

CREATE INDEX idx_notificaciones_configuracion
ON public.notificaciones_sistema (id_configuracion)
WHERE id_configuracion IS NOT NULL;



---NOTIFICAR LOS MOVIMEINTOS DE AUDITORÍA
CREATE OR REPLACE FUNCTION public.notificar_auditoria_muro()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF NEW.tabla_afectada IN (
        'usuarios_sistema',
        'familias_producto',
        'caracteristicas_producto',
        'diccionario_tokens',
        'patrones_token',
        'reglas_calculo_caracteristica',
        'reglas_id_familia',
        'token_componentes',
        'token_familia',
        'inventario',
        'configuracion_minimos_stock',
        'configuracion_minimos_tipos',
        'exclusiones_alertas_producto',
        'quimicas_inventario',
        'ubicaciones_inventario',
        'familia_caracteristicas',
		'almacenes_inventario',
        'celdas.catalogo_quimicas',
        'celdas.catalogo_tam',
        'celdas.celdas_inventario'
    )
    AND NEW.accion IN (
        'CREAR',
        'MODIFICAR',
        'ACTIVAR',
        'DESACTIVAR'
    ) THEN
        INSERT INTO public.notificaciones_sistema (
            tipo_alerta,
            mensaje_corto,
            id_auditoria
        )
        VALUES (
            'AUDITORIA',
            'Alerta de Control: '
            || COALESCE(NEW.descripcion, 'Cambio administrativo')
            || ' ('
            || UPPER(NEW.accion)
            || ') en la tabla ['
            || NEW.tabla_afectada
            || '], registro ID: '
            || COALESCE(NEW.id_registro_afectado::TEXT, 'NO DISPONIBLE')
            || '.',
            NEW.id_auditoria
        );
    END IF;
    RETURN NEW;
END;
$function$;

CREATE TRIGGER trg_notificar_auditoria_muro
AFTER INSERT ON public.auditoria_sistema
FOR EACH ROW
EXECUTE FUNCTION public.notificar_auditoria_muro();



---CAPTURAR EL ANTES Y DESPUÉS DE LAS OPERACIONES DE AUDITORÍA 
CREATE OR REPLACE FUNCTION public.registrar_auditoria()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_accion VARCHAR(30);
    v_id_registro BIGINT;
    v_datos_anteriores JSONB;
    v_datos_nuevos JSONB;
    v_old JSONB;
    v_new JSONB;
BEGIN

    -- Convertir registros a JSON
    v_old := CASE
        WHEN TG_OP IN ('UPDATE', 'DELETE') THEN to_jsonb(OLD)
        ELSE '{}'::jsonb
    END;
    v_new := CASE
        WHEN TG_OP IN ('INSERT', 'UPDATE') THEN to_jsonb(NEW)
        ELSE '{}'::jsonb
    END;

    -- Determinar acción
    IF TG_OP = 'INSERT' THEN
        v_accion := 'CREAR';
    ELSIF TG_OP = 'DELETE' THEN
        v_accion := 'ELIMINAR';
    ELSIF TG_OP = 'UPDATE' THEN
        IF (v_old ? 'activo')
           AND (v_new ? 'activo')
           AND (v_old ->> 'activo')::BOOLEAN
               IS DISTINCT FROM
               (v_new ->> 'activo')::BOOLEAN THEN
            IF (v_new ->> 'activo')::BOOLEAN IS TRUE THEN
                v_accion := 'ACTIVAR';
            ELSE
                v_accion := 'DESACTIVAR';
            END IF;
        ELSE
            v_accion := 'MODIFICAR';
        END IF;
    END IF;

    -- Obtener ID según la tabla
    IF TG_TABLE_NAME = 'usuarios_sistema' THEN
        v_id_registro := COALESCE(NEW.id_usuario, OLD.id_usuario);
    ELSIF TG_TABLE_NAME = 'productos' THEN
        v_id_registro := COALESCE(NEW.id_producto, OLD.id_producto);
    ELSIF TG_TABLE_NAME = 'familias_producto' THEN
        v_id_registro := COALESCE(NEW.id_familia, OLD.id_familia);
    ELSIF TG_TABLE_NAME = 'caracteristicas_producto' THEN
        v_id_registro := COALESCE(NEW.id_caracteristica, OLD.id_caracteristica);
    ELSIF TG_TABLE_NAME = 'valores_caracteristica' THEN
        v_id_registro := COALESCE(NEW.id_valor, OLD.id_valor);
    ELSIF TG_TABLE_NAME = 'diccionario_tokens' THEN
        v_id_registro := COALESCE(NEW.id_token, OLD.id_token);
    ELSIF TG_TABLE_NAME = 'patrones_token' THEN
        v_id_registro := COALESCE(NEW.id_patron, OLD.id_patron);
    ELSIF TG_TABLE_NAME = 'familia_caracteristicas' THEN
        v_id_registro := COALESCE(
            NEW.id_familia_caracteristica,
            OLD.id_familia_caracteristica
        );
    ELSIF TG_TABLE_NAME = 'token_familia' THEN
        v_id_registro := COALESCE(
            NEW.id_token_familia,
            OLD.id_token_familia
        );
    ELSIF TG_TABLE_NAME = 'token_componentes' THEN
        v_id_registro := COALESCE(
            NEW.id_token_componente,
            OLD.id_token_componente
        );
    ELSIF TG_TABLE_NAME = 'quimicas_inventario' THEN
        v_id_registro := COALESCE(NEW.id_quimica, OLD.id_quimica);
    ELSIF TG_TABLE_NAME = 'ubicaciones_inventario' THEN
        v_id_registro := COALESCE(NEW.id_ubicacion, OLD.id_ubicacion);
    ELSIF TG_TABLE_NAME = 'reglas_id_familia' THEN
        v_id_registro := COALESCE(NEW.id_regla, OLD.id_regla);
    ELSIF TG_TABLE_NAME = 'reglas_calculo_caracteristica' THEN
        v_id_registro := COALESCE(
            NEW.id_regla_calculo,
            OLD.id_regla_calculo
        );
    ELSIF TG_TABLE_NAME = 'prefijos_modelo' THEN
        v_id_registro := COALESCE(
            NEW.id_prefijo_modelo,
            OLD.id_prefijo_modelo
        );
    ELSIF TG_TABLE_NAME = 'inventario' THEN
        v_id_registro := COALESCE(
            NEW.id_inventario,
            OLD.id_inventario
        );
    ELSIF TG_TABLE_NAME = 'configuracion_minimos_stock' THEN
        v_id_registro := COALESCE(
            NEW.id_configuracion,
            OLD.id_configuracion
        );
    ELSIF TG_TABLE_NAME = 'configuracion_minimos_tipos' THEN
        v_id_registro := COALESCE(
            NEW.id_configuracion_tipo,
            OLD.id_configuracion_tipo
        );
    ELSIF TG_TABLE_NAME = 'exclusiones_alertas_producto' THEN
        v_id_registro := COALESCE(
            NEW.id_exclusion,
            OLD.id_exclusion
        );
    ELSIF TG_TABLE_NAME = 'producto_caracteristicas' THEN
        v_id_registro := COALESCE(
            NEW.id_producto,
            OLD.id_producto
        );
	ELSIF TG_TABLE_NAME = 'almacenes_inventario' THEN
	    v_id_registro := COALESCE(NEW.id_almacen, OLD.id_almacen);
    ELSE
        v_id_registro := NULL;
    END IF;

    -- INSERTAR: guardar datos nuevos
    IF TG_OP = 'INSERT' THEN
        v_datos_nuevos := v_new;

    -- ELIMINAR: guardar datos anteriores
    ELSIF TG_OP = 'DELETE' THEN
        v_datos_anteriores := v_old;

    -- MODIFICAR: guardar solo campos modificados
    ELSIF TG_OP = 'UPDATE' THEN

        SELECT COALESCE(
            jsonb_object_agg(o.key, o.value),
            '{}'::jsonb
        )
        INTO v_datos_anteriores
        FROM jsonb_each(v_old) AS o
        WHERE NOT (
            (v_new -> o.key) IS NOT DISTINCT FROM o.value
        );

        SELECT COALESCE(
            jsonb_object_agg(n.key, n.value),
            '{}'::jsonb
        )
        INTO v_datos_nuevos
        FROM jsonb_each(v_new) AS n
        WHERE NOT (
            (v_old -> n.key) IS NOT DISTINCT FROM n.value
        );
    END IF;

    -- No guardar información sensible de usuarios
	IF TG_TABLE_NAME = 'usuarios_sistema' THEN
	    v_datos_anteriores :=
	        COALESCE(v_datos_anteriores, '{}'::jsonb)
	        - 'password_web_hash'
	        - 'password_tarjeta_hash'
	        - 'pin_admin_hash'
	        - 'codigo_tarjeta';
	    v_datos_nuevos :=
	        COALESCE(v_datos_nuevos, '{}'::jsonb)
	        - 'password_web_hash'
	        - 'password_tarjeta_hash'
	        - 'pin_admin_hash'
	        - 'codigo_tarjeta';
	END IF;

    -- Registrar auditoría
    INSERT INTO public.auditoria_sistema (
        id_usuario,
        accion,
        tabla_afectada,
        id_registro_afectado,
        datos_anteriores,
        datos_nuevos,
        descripcion
    )
    VALUES (
        NULLIF(current_setting('tronix.usuario_id', true), '')::BIGINT,
        v_accion,
        TG_TABLE_NAME,
        v_id_registro,
        v_datos_anteriores,
        v_datos_nuevos,
        CASE TG_OP
            WHEN 'INSERT' THEN 'Se creó un registro en ' || TG_TABLE_NAME
            WHEN 'UPDATE' THEN 'Se modificó un registro en ' || TG_TABLE_NAME
            WHEN 'DELETE' THEN 'Se eliminó un registro de ' || TG_TABLE_NAME
        END
    );
    RETURN COALESCE(NEW, OLD);
END;
$$;

-- Auditoría automática en tablas del sistema
CREATE TRIGGER trg_auditoria_usuarios
AFTER INSERT OR UPDATE OF
    username,
    password_web_hash,
    codigo_tarjeta,
    password_tarjeta_hash,
    pin_admin_hash,
    nombre_completo,
    area,
    rol,
    activo
ON public.usuarios_sistema
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_familias
AFTER INSERT OR UPDATE ON public.familias_producto
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_caracteristicas
AFTER INSERT OR UPDATE ON public.caracteristicas_producto
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_tokens
AFTER INSERT OR UPDATE ON public.diccionario_tokens
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_patrones
AFTER INSERT OR UPDATE ON public.patrones_token
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_familia_caracteristicas
AFTER INSERT OR UPDATE ON public.familia_caracteristicas
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_token_familia
AFTER INSERT OR UPDATE ON public.token_familia
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_reglas_id_familia
AFTER INSERT OR UPDATE ON public.reglas_id_familia
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_reglas_calculo
AFTER INSERT OR UPDATE ON public.reglas_calculo_caracteristica
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_token_componentes
AFTER INSERT OR UPDATE ON public.token_componentes
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_quimicas
AFTER INSERT OR UPDATE ON public.quimicas_inventario
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_ubicaciones
AFTER INSERT OR UPDATE ON public.ubicaciones_inventario
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_almacenes
AFTER INSERT OR UPDATE ON public.almacenes_inventario
FOR EACH ROW EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_inventario_minimos
AFTER UPDATE OF stock_minimo_alerta, stock_minimo_critico
ON public.inventario
FOR EACH ROW
EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_configuracion_minimos
AFTER UPDATE OF
    stock_minimo_alerta,
    stock_minimo_critico,
    configurada
ON public.configuracion_minimos_stock
FOR EACH ROW
WHEN (
    OLD.stock_minimo_alerta IS DISTINCT FROM NEW.stock_minimo_alerta
    OR OLD.stock_minimo_critico IS DISTINCT FROM NEW.stock_minimo_critico
    OR OLD.configurada IS DISTINCT FROM NEW.configurada
)
EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_configuracion_minimos_tipos
AFTER INSERT OR UPDATE OR DELETE
ON public.configuracion_minimos_tipos
FOR EACH ROW
EXECUTE FUNCTION public.registrar_auditoria();

CREATE TRIGGER trg_auditoria_exclusiones_alertas
AFTER INSERT OR UPDATE OR DELETE
ON public.exclusiones_alertas_producto
FOR EACH ROW
EXECUTE FUNCTION public.registrar_auditoria();



---ACTUALIZA LOS LÍMITES DE STOCK MÍNIMO
CREATE OR REPLACE FUNCTION public.actualizar_minimos_inventario(
    p_id_inventario INTEGER,
    p_stock_minimo_alerta NUMERIC(12,3),
    p_stock_minimo_critico NUMERIC(12,3)
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $function$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM public.inventario
        WHERE id_inventario = p_id_inventario
    ) THEN
        RAISE EXCEPTION
            'No existe el inventario con ID %',
            p_id_inventario;
    END IF;
    IF p_stock_minimo_alerta < 0
       OR p_stock_minimo_critico < 0 THEN
        RAISE EXCEPTION
            'Los mínimos de inventario no pueden ser negativos';
    END IF;
    IF p_stock_minimo_alerta < p_stock_minimo_critico THEN
        RAISE EXCEPTION
            'El mínimo de alerta (%) no puede ser menor que el mínimo crítico (%)',
            p_stock_minimo_alerta,
            p_stock_minimo_critico;
    END IF;
    UPDATE public.inventario
    SET
        stock_minimo_alerta = p_stock_minimo_alerta,
        stock_minimo_critico = p_stock_minimo_critico,
        fecha_actualizacion = CURRENT_TIMESTAMP
    WHERE id_inventario = p_id_inventario;
    RETURN TRUE;
END;
$function$;



---BLOQUEO DE DELETE O TRUNCATE
CREATE OR REPLACE FUNCTION public.impedir_eliminacion_catalogos_maestros()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    RAISE EXCEPTION 'Operación cancelada: No se permite eliminar físicamente registros de los catálogos maestros. Para dar de baja un elemento, desactívelo cambiando su estado a inactivo (activo = false).';
END;
$function$;

CREATE TRIGGER trg_proteger_familias
BEFORE DELETE OR TRUNCATE ON public.familias_producto
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();

CREATE TRIGGER trg_proteger_caracteristicas
BEFORE DELETE OR TRUNCATE ON public.caracteristicas_producto
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();

CREATE TRIGGER trg_proteger_quimicas
BEFORE DELETE OR TRUNCATE ON public.quimicas_inventario
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();

CREATE TRIGGER trg_proteger_ubicaciones
BEFORE DELETE OR TRUNCATE ON public.ubicaciones_inventario
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();

CREATE TRIGGER trg_proteger_almacenes
BEFORE DELETE OR TRUNCATE ON public.almacenes_inventario
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();



---FUNCIÓN QUE PROPAGA CAMBIOS FÍSICOS HACIA EL HISTORIAL CONTABLE
CREATE OR REPLACE FUNCTION public.propagar_cambios_coordenadas_inventario()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.ubicacion IS DISTINCT FROM OLD.ubicacion THEN
        UPDATE public.movimientos_inventario
        SET ubicacion = NEW.ubicacion,
            observaciones = COALESCE(observaciones, '') || ' [Ubicación actualizada por reestructuración de catálogos el ' || CURRENT_DATE || ']'
        WHERE id_producto = NEW.id_producto
          AND ubicacion = OLD.ubicacion
          AND quimica = OLD.quimica;
    END IF;
    IF NEW.quimica IS DISTINCT FROM OLD.quimica THEN
        UPDATE public.movimientos_inventario
        SET quimica = NEW.quimica,
            observaciones = COALESCE(observaciones, '') || ' [Química actualizada por reestructuración de catálogos el ' || CURRENT_DATE || ']'
        WHERE id_producto = NEW.id_producto
          AND ubicacion = OLD.ubicacion
          AND quimica = OLD.quimica;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_propagar_cambios_coordenadas
AFTER UPDATE OF ubicacion, quimica ON public.inventario
FOR EACH ROW
EXECUTE FUNCTION public.propagar_cambios_coordenadas_inventario();



---FUNCIÓN AUXILIAR PARA ARMAR DINÁMICAMENTE LAS ESPECIFICACIONES DE CUALQUIER PRODUCTO 
CREATE OR REPLACE FUNCTION public.formatear_especificaciones_producto(
    p_id_producto INTEGER,
    p_quimica TEXT DEFAULT NULL
)
RETURNS TEXT
LANGUAGE sql
STABLE
AS $$
    SELECT concat_ws(' | ',
        (
            SELECT string_agg(
                c.nombre_caracteristica || ': ' ||
                CASE
                    WHEN c.codigo_caracteristica = 'CELDAS' AND pc.valor_numero IS NOT NULL
                        THEN pc.valor_numero::integer::text || 'S'
                    ELSE COALESCE(pc.valor_texto, pc.valor_numero::text, vc.nombre_valor::text)
                END,
                ' | ' ORDER BY COALESCE(fc.prioridad, 999), c.id_caracteristica
            )
            FROM public.producto_caracteristicas pc
            JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
            LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
            LEFT JOIN public.productos p ON p.id_producto = pc.id_producto
            LEFT JOIN public.familia_caracteristicas fc
                ON fc.id_familia = p.id_familia AND fc.id_caracteristica = c.id_caracteristica
            WHERE pc.id_producto = p_id_producto
              AND c.codigo_caracteristica NOT IN ('TIPO', 'UNIDAD')
        ),
        CASE
            WHEN p_quimica IS NOT NULL AND BTRIM(p_quimica) <> ''
            THEN 'Química: ' || p_quimica
            ELSE NULL
        END
    );
$$;



--VISTA: AÑADIR / RETIRAR INVENTARIO
CREATE OR REPLACE VIEW public.vista_add_retirar AS
SELECT
    p.id_codigo AS id,
    f.nombre_familia AS familia,
    COALESCE(string_agg(DISTINCT
        CASE WHEN c.codigo_caracteristica = 'TIPO'
             THEN COALESCE(pc.valor_texto, vc.nombre_valor::text)
             ELSE NULL::text
        END, ' | '::text), ''::text) AS tipo,
    public.formatear_especificaciones_producto(p.id_producto, NULL) AS especificaciones,
    i.quimica,
    i.ubicacion,
    0::numeric(12,3) AS conteo,
    (i.cantidad_disponible::double precision::text || ' '::text) ||
        CASE WHEN f.unidad = 'METRO' THEN 'm'::text ELSE 'pza(s)'::text END AS cantidad
FROM public.productos p
JOIN public.familias_producto f ON f.id_familia = p.id_familia
JOIN public.inventario i ON i.id_producto = p.id_producto
LEFT JOIN public.producto_caracteristicas pc ON pc.id_producto = p.id_producto
LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
GROUP BY
    p.id_producto, p.id_codigo, f.nombre_familia, f.codigo_familia,
    f.unidad, i.id_inventario, i.quimica, i.ubicacion, i.cantidad_disponible;


--VISTA: ALERTAS DE STOCK
CREATE OR REPLACE VIEW public.vista_alertas_stock AS
SELECT
    p.id_codigo AS id,
    f.nombre_familia AS familia,
    COALESCE(string_agg(DISTINCT
        CASE WHEN c.codigo_caracteristica::text = 'TIPO'::text
             THEN COALESCE(pc.valor_texto, vc.nombre_valor::text)
             ELSE NULL::text
        END, ' | '::text), ''::text) AS tipo,
    public.formatear_especificaciones_producto(p.id_producto, q.nombre_quimica::text) AS especificaciones,
    q.nombre_quimica AS quimica,
    COALESCE((
        SELECT string_agg(DISTINCT inv.ubicacion::text, ' | '::text ORDER BY inv.ubicacion::text)
        FROM public.inventario inv
        WHERE inv.id_producto = p.id_producto
          AND inv.quimica::text = q.nombre_quimica::text
    ), 'SIN ASIGNAR'::text) AS ubicacion,
    ea.stock_total AS cantidad,
    CASE WHEN ea.estado_actual::text = 'CRITICO'::text THEN 'CRÍTICO'::text ELSE 'ALERTA'::text END AS estado
FROM public.estado_alertas_stock ea
JOIN public.productos p ON p.id_producto = ea.id_producto
JOIN public.familias_producto f ON f.id_familia = p.id_familia
JOIN public.quimicas_inventario q ON q.id_quimica = ea.id_quimica
LEFT JOIN public.producto_caracteristicas pc ON pc.id_producto = p.id_producto
LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
WHERE ea.estado_actual::text = ANY (ARRAY['BAJO_STOCK'::character varying, 'CRITICO'::character varying]::text[])
GROUP BY
    p.id_producto, p.id_codigo, f.nombre_familia, f.codigo_familia,
    q.nombre_quimica, ea.stock_total, ea.estado_actual;



--VISTA: AUDITORÍA
CREATE OR REPLACE VIEW public.vista_auditoria AS
SELECT
    a.id_auditoria,
    COALESCE(u.username, 'Sistema'::character varying) AS id_usuario,
    a.accion,
    a.tabla_afectada,
    CASE
        WHEN a.tabla_afectada = 'usuarios_sistema' THEN
            COALESCE((SELECT usr.nombre_completo FROM public.usuarios_sistema usr
                WHERE usr.id_usuario = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'familias_producto' THEN
            COALESCE((SELECT fam.nombre_familia FROM public.familias_producto fam
                WHERE fam.id_familia = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'caracteristicas_producto' THEN
            COALESCE((SELECT car.nombre_caracteristica FROM public.caracteristicas_producto car
                WHERE car.id_caracteristica = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'diccionario_tokens' THEN
            COALESCE((SELECT tok.nombre_mostrado FROM public.diccionario_tokens tok
                WHERE tok.id_token = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'patrones_token' THEN
            COALESCE((SELECT pat.nombre_patron FROM public.patrones_token pat
                WHERE pat.id_patron = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'inventario' THEN
            COALESCE((SELECT f.nombre_familia
                FROM public.inventario inv
                JOIN public.productos prod ON prod.id_producto = inv.id_producto
                JOIN public.familias_producto f ON f.id_familia = prod.id_familia
                WHERE inv.id_inventario = a.id_registro_afectado
                LIMIT 1),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'quimicas_inventario' THEN
            COALESCE((SELECT
                CASE
                    WHEN upper(btrim(q.nombre_quimica::text)) <> 'NO_ESPECIFICADA'
                    THEN q.nombre_quimica
                    ELSE NULL::character varying
                END
                FROM public.quimicas_inventario q
                WHERE q.id_quimica = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'ubicaciones_inventario' THEN
            COALESCE((SELECT ub.nombre_ubicacion FROM public.ubicaciones_inventario ub
                WHERE ub.id_ubicacion = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'almacenes_inventario' THEN
            COALESCE((SELECT alm.nombre_almacen FROM public.almacenes_inventario alm
                WHERE alm.id_almacen = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'celdas.catalogo_quimicas' THEN
            COALESCE((SELECT cq.nombre_quimica FROM celdas.catalogo_quimicas cq
                WHERE cq.id_quimica = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'celdas.catalogo_tam' THEN
            COALESCE((SELECT ct.codigo_tamano FROM celdas.catalogo_tam ct
                WHERE ct.id_tamano = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'celdas.celdas_inventario' THEN
            COALESCE((SELECT ci.id_celda_codigo FROM celdas.celdas_inventario ci
                WHERE ci.id_celda = a.id_registro_afectado),
                a.id_registro_afectado::text::character varying)::text
        WHEN a.tabla_afectada = 'reglas_id_familia' THEN
            COALESCE((SELECT fam.nombre_familia
                FROM public.reglas_id_familia r
                JOIN public.familias_producto fam ON fam.id_familia = r.id_familia
                WHERE r.id_regla = a.id_registro_afectado),
                ('Regla #'::text || a.id_registro_afectado::text)::character varying)::text
        WHEN a.tabla_afectada = 'reglas_calculo_caracteristica' THEN
            COALESCE((SELECT fam.nombre_familia
                FROM public.reglas_calculo_caracteristica rc
                JOIN public.familias_producto fam ON fam.id_familia = rc.id_familia
                WHERE rc.id_regla_calculo = a.id_registro_afectado),
                ('Cálculo #'::text || a.id_registro_afectado::text)::character varying)::text
        WHEN a.tabla_afectada = 'token_familia' THEN
            COALESCE((SELECT dt.codigo_token
                FROM public.token_familia tf
                JOIN public.diccionario_tokens dt ON dt.id_token = tf.id_token
                WHERE tf.id_token_familia = a.id_registro_afectado),
                ('Contexto #'::text || a.id_registro_afectado::text)::character varying)::text
        WHEN a.tabla_afectada = 'configuracion_minimos_stock' THEN
            COALESCE((SELECT concat_ws(' / '::text,
                fam.nombre_familia::text,
                (SELECT string_agg(vc.nombre_valor::text, ', '::text ORDER BY vc.nombre_valor)
                    FROM public.configuracion_minimos_tipos cmt
                    JOIN public.valores_caracteristica vc ON vc.id_valor = cmt.id_valor_tipo
                    WHERE cmt.id_configuracion = cms.id_configuracion),
                CASE
                    WHEN upper(btrim(q.nombre_quimica::text)) <> 'NO_ESPECIFICADA'
                    THEN q.nombre_quimica::text
                    ELSE NULL::text
                END)
                FROM public.configuracion_minimos_stock cms
                JOIN public.familias_producto fam ON fam.id_familia = cms.id_familia
                JOIN public.quimicas_inventario q ON q.id_quimica = cms.id_quimica
                WHERE cms.id_configuracion = a.id_registro_afectado),
                'Configuración #'::text || a.id_registro_afectado::text)
        WHEN a.tabla_afectada = 'configuracion_minimos_tipos' THEN
            COALESCE((SELECT concat_ws(' / '::text,
                fam.nombre_familia::text,
                vc.nombre_valor::text,
                CASE
                    WHEN upper(btrim(q.nombre_quimica::text)) <> 'NO_ESPECIFICADA'
                    THEN q.nombre_quimica::text
                    ELSE NULL::text
                END)
                FROM public.configuracion_minimos_tipos cmt
                JOIN public.valores_caracteristica vc ON vc.id_valor = cmt.id_valor_tipo
                JOIN public.configuracion_minimos_stock cms ON cms.id_configuracion = cmt.id_configuracion
                JOIN public.familias_producto fam ON fam.id_familia = cms.id_familia
                JOIN public.quimicas_inventario q ON q.id_quimica = cms.id_quimica
                WHERE cmt.id_configuracion_tipo = a.id_registro_afectado),
                (('Tipo #'::text || a.id_registro_afectado::text)::character varying)::text)
        WHEN a.tabla_afectada = 'exclusiones_alertas_producto' THEN
            COALESCE((SELECT prod.id_codigo::text ||
                CASE
                    WHEN upper(btrim(q.nombre_quimica::text)) <> 'NO_ESPECIFICADA'
                    THEN ' / '::text || q.nombre_quimica::text
                    ELSE ''::text
                END
                FROM public.exclusiones_alertas_producto eap
                JOIN public.productos prod ON prod.id_producto = eap.id_producto
                JOIN public.quimicas_inventario q ON q.id_quimica = eap.id_quimica
                WHERE eap.id_exclusion = a.id_registro_afectado),
                'Exclusión #'::text || a.id_registro_afectado::text)
        ELSE a.id_registro_afectado::text
    END AS id_registro_afectado,
    CASE
        WHEN a.tabla_afectada = 'reglas_id_familia' THEN
            replace(replace(replace(replace(
                (a.datos_anteriores - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_regla')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica": 14', '"id_caracteristica": "Química"'),
                '"id_caracteristica": 15', '"id_caracteristica": "Unidad de medida"')::jsonb
        WHEN a.tabla_afectada = 'reglas_calculo_caracteristica' THEN
            replace(replace(replace(replace(replace(
                (a.datos_anteriores - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_regla_calculo')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica_origen": 4', '"id_caracteristica_origen": "Celdas"'),
                '"id_caracteristica_destino": 6', '"id_caracteristica_destino": "Voltaje"'),
                '"id_caracteristica_destino": 5', '"id_caracteristica_destino": "Voltaje"')::jsonb
        WHEN a.tabla_afectada = 'token_familia' THEN
            replace(replace(replace(
                (a.datos_anteriores - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_token_familia')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica": 14', '"id_caracteristica": "Química"')::jsonb
        ELSE
            a.datos_anteriores - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso'
    END AS datos_anteriores,
    CASE
        WHEN a.tabla_afectada = 'reglas_id_familia' THEN
            replace(replace(replace(replace(
                (a.datos_nuevos - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_regla')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica": 14', '"id_caracteristica": "Química"'),
                '"id_caracteristica": 15', '"id_caracteristica": "Unidad de medida"')::jsonb
        WHEN a.tabla_afectada = 'reglas_calculo_caracteristica' THEN
            replace(replace(replace(replace(replace(
                (a.datos_nuevos - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_regla_calculo')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica_origen": 4', '"id_caracteristica_origen": "Celdas"'),
                '"id_caracteristica_destino": 6', '"id_caracteristica_destino": "Voltaje"'),
                '"id_caracteristica_destino": 5', '"id_caracteristica_destino": "Voltaje"')::jsonb
        WHEN a.tabla_afectada = 'token_familia' THEN
            replace(replace(replace(
                (a.datos_nuevos - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso' - 'id_token_familia')::text,
                '"id_familia": 1', '"id_familia": "Ecualizador"'),
                '"id_familia": 2', '"id_familia": "BMS"'),
                '"id_caracteristica": 14', '"id_caracteristica": "Química"')::jsonb
        ELSE
            a.datos_nuevos - 'fecha_actualizacion' - 'fecha_creacion' - 'ultimo_acceso'
    END AS datos_nuevos,
    a.descripcion,
    a.fecha_hora::date AS fecha,
    a.fecha_hora::time without time zone AS hora
FROM public.auditoria_sistema a
LEFT JOIN public.usuarios_sistema u ON u.id_usuario = a.id_usuario
WHERE a.tabla_afectada = ANY (ARRAY[
    'usuarios_sistema', 'familias_producto', 'caracteristicas_producto',
    'diccionario_tokens', 'patrones_token', 'reglas_calculo_caracteristica',
    'reglas_id_familia', 'token_componentes', 'token_familia', 'inventario',
    'quimicas_inventario', 'ubicaciones_inventario', 'almacenes_inventario', 'configuracion_minimos_stock',
    'configuracion_minimos_tipos', 'exclusiones_alertas_producto', 'familia_caracteristicas',
    'celdas.catalogo_quimicas', 'celdas.catalogo_tam', 'celdas.celdas_inventario'
]::text[])
AND CASE
    WHEN a.tabla_afectada = 'inventario' THEN
        NOT (a.datos_anteriores ? 'cantidad_disponible'
             OR a.datos_nuevos ? 'cantidad_disponible')
    ELSE true
END;



--VISTA: GESTIÓN DE INVENTARIO / CATÁLOGO
CREATE OR REPLACE VIEW public.vista_gestion_inventario_catalogo AS
SELECT
    min(i.id_inventario) AS id_inventario,
    f.nombre_familia AS producto,
    COALESCE((
        SELECT pc_sub.valor_texto
        FROM public.producto_caracteristicas pc_sub
        JOIN public.caracteristicas_producto c_sub
            ON c_sub.id_caracteristica = pc_sub.id_caracteristica
        WHERE pc_sub.id_producto = i.id_producto
          AND c_sub.codigo_caracteristica::text = 'TIPO'::text
        LIMIT 1
    ), ''::text) AS tipo,
    i.ubicacion,
    i.quimica,
    max(i.stock_minimo_alerta) AS alerta,
    max(i.stock_minimo_critico) AS critico,
    bool_or(i.id_producto IN (
        SELECT productos.id_producto
        FROM public.productos
        WHERE productos.activo = true
    )) AS activo
FROM public.inventario i
JOIN public.productos p ON p.id_producto = i.id_producto
JOIN public.familias_producto f ON f.id_familia = p.id_familia
GROUP BY
    f.nombre_familia,
    COALESCE((
        SELECT pc_sub.valor_texto
        FROM public.producto_caracteristicas pc_sub
        JOIN public.caracteristicas_producto c_sub
            ON c_sub.id_caracteristica = pc_sub.id_caracteristica
        WHERE pc_sub.id_producto = i.id_producto
          AND c_sub.codigo_caracteristica::text = 'TIPO'::text
        LIMIT 1
    ), ''::text),
    i.ubicacion,
    i.quimica;


--VISTA: INVENTARIO ACTUAL
CREATE OR REPLACE VIEW public.vista_inventario_actual AS
SELECT
    p.id_codigo AS id,
    f.nombre_familia AS familia,
    COALESCE(string_agg(DISTINCT
        CASE WHEN c.codigo_caracteristica::text = 'TIPO'::text
             THEN COALESCE(pc.valor_texto, vc.nombre_valor::text)
             ELSE NULL::text
        END, ' | '::text), ''::text) AS tipo,
    public.formatear_especificaciones_producto(p.id_producto, i.quimica::text) AS especificaciones,
    i.quimica,
    i.ubicacion,
    (i.cantidad_disponible::double precision::text || ' '::text) ||
        CASE WHEN f.unidad::text = 'METRO'::text THEN 'm'::text ELSE 'pza(s)'::text END AS cantidad_disponible,
    COALESCE((
        SELECT CASE
            WHEN ea.estado_actual::text = 'CRITICO'::text THEN 'CRÍTICO'::text
            WHEN ea.estado_actual::text = 'BAJO_STOCK'::text THEN 'ALERTA'::text
            WHEN ea.estado_actual::text = 'EXCLUIDO'::text THEN 'EXCLUIDO'::text
            ELSE 'NORMAL'::text
        END
        FROM public.estado_alertas_stock ea
        JOIN public.quimicas_inventario q_inv ON q_inv.id_quimica = ea.id_quimica
        WHERE ea.id_producto = p.id_producto
          AND lower(q_inv.nombre_quimica::text) = lower(i.quimica::text)
        LIMIT 1
    ), 'NORMAL'::text) AS estado
FROM public.productos p
JOIN public.familias_producto f ON f.id_familia = p.id_familia
JOIN public.inventario i ON i.id_producto = p.id_producto
LEFT JOIN public.producto_caracteristicas pc ON pc.id_producto = p.id_producto
LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
GROUP BY
    p.id_producto, p.id_codigo, f.nombre_familia, f.codigo_familia,
    f.unidad, i.id_inventario, i.quimica, i.ubicacion,
    i.cantidad_disponible, i.stock_minimo_critico, i.stock_minimo_alerta;


--VISTA: HISTORIAL DE MOVIMIENTOS
CREATE OR REPLACE VIEW public.vista_movimientos_historial AS
SELECT
    p.id_codigo AS id,
    m.id_operacion,
    f.nombre_familia AS familia,
    COALESCE(string_agg(DISTINCT
        CASE WHEN c.codigo_caracteristica::text = 'TIPO'::text
             THEN COALESCE(pc.valor_texto, vc.nombre_valor::text)
             ELSE NULL::text
        END, ' | '::text), ''::text) AS tipo,
    public.formatear_especificaciones_producto(p.id_producto, m.quimica::text) AS especificaciones,
    CASE WHEN f.unidad::text = 'METRO'::text THEN 'm'::text ELSE 'pza(s)'::text END AS unidad,
    m.quimica,
    m.ubicacion,
    m.accion,
    m.cantidad_operacion AS cantidad,
    m.usuario,
    m.fecha_hora::date AS fecha,
    m.fecha_hora::time without time zone AS hora,
    lpad(m.folio_ticket::text, 8, '0'::text) AS ticket,
    o.estado AS estado_operacion
FROM public.movimientos_inventario m
JOIN public.productos p ON p.id_producto = m.id_producto
JOIN public.familias_producto f ON f.id_familia = p.id_familia
JOIN public.operaciones_inventario o ON o.id_operacion = m.id_operacion
LEFT JOIN public.producto_caracteristicas pc ON pc.id_producto = p.id_producto
LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
WHERE o.estado::text = ANY (ARRAY['CONFIRMADA'::character varying, 'CANCELADA'::character varying]::text[])
GROUP BY
    m.id_movimiento, m.id_operacion, p.id_producto, p.id_codigo,
    f.nombre_familia, f.codigo_familia, f.unidad, m.ubicacion,
    m.quimica, m.accion, m.cantidad_operacion, m.usuario,
    m.fecha_hora, m.folio_ticket, o.estado;
	


--VISTA: REPORTE PDF
CREATE OR REPLACE VIEW public.vista_reporte_pdf AS
SELECT
    lpad(m.folio_ticket::text, 8, '0'::text) AS ticket,
    m.fecha_hora::date AS fecha,
    m.fecha_hora::time without time zone AS hora,
    o.usuario,
    o.almacen,
    o.area_destino,
    o.uso_movimiento AS uso_material,
    m.accion,
    p.id_codigo AS id_producto,
    f.nombre_familia AS familia,
    CASE WHEN f.unidad::text = 'METRO'::text THEN 'm'::text ELSE 'pza(s)'::text END AS unidad,
    COALESCE(string_agg(DISTINCT
        CASE WHEN c.codigo_caracteristica::text = 'TIPO'::text
             THEN COALESCE(pc.valor_texto, vc.nombre_valor::text)
             ELSE NULL::text
        END, ' | '::text), ''::text) AS tipo,
    public.formatear_especificaciones_producto(p.id_producto, m.quimica::text) AS especificaciones,
    m.quimica,
    m.ubicacion AS ubicacion_fisica,
    m.cantidad_operacion AS cantidad,
    m.observaciones
FROM public.movimientos_inventario m
JOIN public.operaciones_inventario o ON o.id_operacion = m.id_operacion
JOIN public.productos p ON p.id_producto = m.id_producto
JOIN public.familias_producto f ON f.id_familia = p.id_familia
LEFT JOIN public.producto_caracteristicas pc ON pc.id_producto = p.id_producto
LEFT JOIN public.caracteristicas_producto c ON c.id_caracteristica = pc.id_caracteristica
LEFT JOIN public.valores_caracteristica vc ON vc.id_valor = pc.id_valor
WHERE o.estado::text = 'CONFIRMADA'::text
GROUP BY
    m.id_movimiento, m.folio_ticket, m.fecha_hora, o.usuario, o.almacen,
    o.area_destino, o.uso_movimiento, m.accion, p.id_producto,
    p.id_codigo, f.nombre_familia, f.codigo_familia, f.unidad,
    m.quimica, m.ubicacion, m.cantidad_operacion, m.observaciones;


--VISTA: STOCK TOTAL POR PRODUCTO Y QUÍMICA
CREATE OR REPLACE VIEW public.vista_stock_por_producto_quimica AS
SELECT
    p.id_producto,
    p.id_codigo,
    p.id_familia,
    f.codigo_familia,
    i.quimica,
    q.id_quimica,
    sum(i.cantidad_disponible) AS stock_total,
    string_agg(
        (i.ubicacion::text || ': '::text) ||
        trim(both FROM to_char(i.cantidad_disponible, 'FM999999990.000'::text)),
        ' | '::text ORDER BY i.ubicacion
    ) AS existencias_por_ubicacion
FROM public.inventario i
JOIN public.productos p ON p.id_producto = i.id_producto
JOIN public.familias_producto f ON f.id_familia = p.id_familia
JOIN public.quimicas_inventario q
    ON q.nombre_quimica::text = i.quimica::text
WHERE i.quimica::text <> 'OTRA'::text
  AND q.activo = true
GROUP BY
    p.id_producto, p.id_codigo, p.id_familia,
    f.codigo_familia, i.quimica, q.id_quimica;



---CREAR NUEVO USUARIO SIN PRIVILEGIOS DE UN SUPERUSER
CREATE ROLE usuario_nuevo --Nombre del nuevo usuario
WITH
    LOGIN
    PASSWORD 'contraseña_nueva' --Contraseña del nuevo usuario
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS
    INHERIT;

--Permisos sobre la base de datos
GRANT CONNECT ON DATABASE "Nombre_BaseDeDatos"
TO usuario_nuevo;
GRANT USAGE ON SCHEMA public
TO usuario_nuevo;
GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public
TO usuario_nuevo;
GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA public
TO usuario_nuevo;
GRANT EXECUTE
ON ALL FUNCTIONS IN SCHEMA public
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_inventario_actual
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_alertas_stock
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_movimientos_historial
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_reporte_pdf
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_add_retirar
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_auditoria
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_gestion_inventario_catalogo
TO usuario_nuevo;
GRANT SELECT ON TABLE
    public.vista_stock_por_producto_quimica
TO usuario_nuevo;



---CREAR EL PRIMER USUARIO CON PERMISOS DE ADMINISTRADOR
INSERT INTO public.usuarios_sistema
    (username, password_web_hash, codigo_tarjeta, password_tarjeta_hash, nombre_completo, area, rol, activo, pin_admin_hash)
VALUES
    ('usuario_admin', '$argon2id$v=19$m=65536,t=3,p=4$o2ZJiF/RbwPdPGLqzzogwQ$MhFGluMJP9eVVgO+yU7Orb63pmxj0/akggj5Pi+uh1M',
     'usuario_admin_tarjeta', '$argon2id$v=19$m=65536,t=3,p=4$o2ZJiF/RbwPdPGLqzzogwQ$MhFGluMJP9eVVgO+yU7Orb63pmxj0/akggj5Pi+uh1M',
     'Nombre Completo', 'ÁREA', 'ADMINISTRADOR', TRUE, '$argon2id$v=19$m=65536,t=3,p=4$o2ZJiF/RbwPdPGLqzzogwQ$MhFGluMJP9eVVgO+yU7Orb63pmxj0/akggj5Pi+uh1M');

-------------------------------------------------------------------------------------------------------------------------

---ESQUEMA CELDAS

---CREAR ESQUEMA CELDAS Y SU SECUENCIA DE FOLIOS INDEPENDIENTE
CREATE SCHEMA celdas;

CREATE SEQUENCE celdas.secuencia_folios_tronix
    START WITH 1
    INCREMENT BY 1
    NO MAXVALUE
    NO CYCLE;



---CATÁLOGO DE QUÍMICAS ADMITIDAS EN CELDAS
CREATE TABLE celdas.catalogo_quimicas (
    id_quimica SERIAL PRIMARY KEY,
    nombre_quimica VARCHAR(50) UNIQUE NOT NULL,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO celdas.catalogo_quimicas (nombre_quimica, descripcion)
VALUES
    ('LiFePO4', 'Litio Ferrofosfato'),
    ('Li-ion',  'Ion de Litio'),
    ('LiPo',    'Polímero de Litio');



---CATÁLOGO DE TAMAÑOS Y CONCORDANCIA 
CREATE TABLE celdas.catalogo_tam (
    id_tamano SERIAL PRIMARY KEY,
    id_quimica INTEGER NOT NULL,
    codigo_tamano VARCHAR(30) NOT NULL,
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tam_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES celdas.catalogo_quimicas(id_quimica)
        ON DELETE RESTRICT,
    CONSTRAINT uq_quimica_tamano
        UNIQUE (id_quimica, codigo_tamano)
);

INSERT INTO celdas.catalogo_tam (id_quimica, codigo_tamano, descripcion)
SELECT q.id_quimica, x.codigo_tamano, x.descripcion
FROM (
    VALUES
        ('LiFePO4', '32140', 'Celda cilíndrica LiFePO4 32140'),
        ('LiFePO4', '32700', 'Celda cilíndrica LiFePO4 32700'),
        ('LiFePO4', '26650', 'Celda cilíndrica LiFePO4 26650'),
        ('Li-ion',  '21700', 'Celda cilíndrica Li-ion 21700'),
        ('Li-ion',  '18650', 'Celda cilíndrica Li-ion 18650')
) AS x(nombre_quimica, codigo_tamano, descripcion)
JOIN celdas.catalogo_quimicas q
    ON q.nombre_quimica = x.nombre_quimica;



---INVENTARIO INDIVIDUAL DE CELDAS
CREATE TABLE celdas.celdas_inventario (
    id_celda SERIAL PRIMARY KEY,
    id_celda_codigo VARCHAR(100) UNIQUE NOT NULL,
    numero_celda INTEGER NOT NULL,
    id_quimica INTEGER NOT NULL,
    tamano VARCHAR(30) NOT NULL,
    resistencia_interna NUMERIC(10,4) NOT NULL,
    capacidad_nominal NUMERIC(12,3) NOT NULL,
    capacidad_1 NUMERIC(12,3) NOT NULL,
    capacidad_2 NUMERIC(12,3) NULL,
    capacidad_3 NUMERIC(12,3) NULL,
    capacidad_total NUMERIC(12,3) NOT NULL,
    performance VARCHAR(20) NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'DISPONIBLE',
    observaciones TEXT,
    id_usuario_registro INTEGER NOT NULL,
    fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_celda_quimica
        FOREIGN KEY (id_quimica)
        REFERENCES celdas.catalogo_quimicas(id_quimica)
        ON DELETE RESTRICT,
    CONSTRAINT fk_celda_quimica_tamano
        FOREIGN KEY (id_quimica, tamano)
        REFERENCES celdas.catalogo_tam(id_quimica, codigo_tamano)
        ON DELETE RESTRICT,
    CONSTRAINT fk_celda_usuario_registro
        FOREIGN KEY (id_usuario_registro)
        REFERENCES public.usuarios_sistema(id_usuario)
        ON DELETE RESTRICT,
    CONSTRAINT chk_celda_numero_pos CHECK (numero_celda > 0),
    CONSTRAINT chk_celda_resistencia_pos CHECK (resistencia_interna > 0),
    CONSTRAINT chk_celda_cap_nominal_pos CHECK (capacidad_nominal > 0),
    CONSTRAINT chk_celda_cap_1_nonneg CHECK (capacidad_1 >= 0),
    CONSTRAINT chk_celda_cap_2_nonneg CHECK (capacidad_2 IS NULL OR capacidad_2 >= 0),
    CONSTRAINT chk_celda_cap_3_nonneg CHECK (capacidad_3 IS NULL OR capacidad_3 >= 0),
    CONSTRAINT chk_celda_performance
        CHECK (performance IS NULL OR performance IN ('ALTO', 'MEDIO', 'BAJO')),
    CONSTRAINT chk_celda_estado
        CHECK (estado IN ('DISPONIBLE', 'RESERVADA', 'RECHAZADA', 'RETIRADA'))
);



---HISTORIAL DE EVENTOS POR CELDA
CREATE TABLE celdas.historial_celdas (
    id_historial BIGSERIAL PRIMARY KEY,
    folio_movimiento BIGINT NOT NULL DEFAULT nextval('celdas.secuencia_folios_tronix'::regclass),
    id_celda INTEGER NOT NULL,
    evento VARCHAR(20) NOT NULL,
    estado_anterior VARCHAR(20),
    estado_nuevo VARCHAR(20) NOT NULL,
    id_esquema INTEGER NULL,
    folio_tronix BIGINT NULL,
    id_usuario INTEGER NOT NULL,
    observaciones TEXT,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_hist_celda
        FOREIGN KEY (id_celda)
        REFERENCES celdas.celdas_inventario(id_celda)
        ON DELETE RESTRICT,
    CONSTRAINT fk_hist_usuario
        FOREIGN KEY (id_usuario)
        REFERENCES public.usuarios_sistema(id_usuario)
        ON DELETE RESTRICT,
	CONSTRAINT chk_hist_evento
	    CHECK (evento IN ('REGISTRO', 'ASIGNACIÓN', 'RETIRO', 'DEVOLUCIÓN', 'RECHAZO'))
);



---VALIDACIÓN Y CÁLCULO AUTOMÁTICO AL REGISTRAR O EDITAR UNA CELDA
CREATE OR REPLACE FUNCTION celdas.fn_preparar_celda_inventario()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_partes TEXT[];
    v_tam_extraido TEXT;
    v_num_extraido INTEGER;
    v_tam_activo BOOLEAN;
BEGIN
    NEW.id_celda_codigo := UPPER(BTRIM(NEW.id_celda_codigo));
    v_partes := regexp_match(NEW.id_celda_codigo, '^([A-Z0-9]+)-([0-9]+)$');
    IF v_partes IS NULL THEN
        RAISE EXCEPTION
            'Formato de ID inválido ("%"). Debe tener la estructura TAMAÑO-NÚMERO (ej. 26650-2).',
            NEW.id_celda_codigo;
    END IF;
    v_tam_extraido := v_partes[1];
    v_num_extraido := v_partes[2]::INTEGER;
    IF v_num_extraido <= 0 THEN
        RAISE EXCEPTION 'El número de celda debe ser mayor a 0.';
    END IF;
    NEW.tamano := v_tam_extraido;
    NEW.numero_celda := v_num_extraido;
    SELECT ct.activo
    INTO v_tam_activo
    FROM celdas.catalogo_tam ct
    JOIN celdas.catalogo_quimicas cq ON cq.id_quimica = ct.id_quimica
    WHERE ct.id_quimica = NEW.id_quimica
      AND ct.codigo_tamano = NEW.tamano
      AND cq.activo = TRUE;
    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Concordancia inválida: El tamaño "%" no corresponde a la química seleccionada.',
            NEW.tamano;
    END IF;
    IF v_tam_activo IS NOT TRUE THEN
        RAISE EXCEPTION
            'La combinación de química y tamaño "%" está inactiva en el catálogo.',
            NEW.tamano;
    END IF;
    NEW.capacidad_total :=
        NEW.capacidad_1
        + COALESCE(NEW.capacidad_2, 0)
        + COALESCE(NEW.capacidad_3, 0);
    IF TG_OP = 'UPDATE' THEN
        NEW.fecha_actualizacion := CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_preparar_celda_inventario
BEFORE INSERT OR UPDATE OF
    id_celda_codigo, id_quimica, capacidad_1, capacidad_2, capacidad_3,
    resistencia_interna, capacidad_nominal, estado, performance
ON celdas.celdas_inventario
FOR EACH ROW
EXECUTE FUNCTION celdas.fn_preparar_celda_inventario();



---REGISTRAR AUTOMÁTICAMENTE EL EVENTO 'REGISTRO' EN EL HISTORIAL
CREATE OR REPLACE FUNCTION celdas.fn_registrar_historial_alta_celda()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO celdas.historial_celdas (
        id_celda,
        evento,
        estado_anterior,
        estado_nuevo,
        id_usuario,
        observaciones
    )
    VALUES (
        NEW.id_celda,
        'REGISTRO',
        NULL,
        NEW.estado,
        NEW.id_usuario_registro,
        COALESCE(NEW.observaciones, 'Registro inicial de celda en inventario.')
    );
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_historial_alta_celda
AFTER INSERT ON celdas.celdas_inventario
FOR EACH ROW
EXECUTE FUNCTION celdas.fn_registrar_historial_alta_celda();



---FUNCIÓN DE ALTA DE CELDA PARA LA APLICACIÓN
CREATE OR REPLACE FUNCTION celdas.registrar_celda(
    p_id_celda_codigo VARCHAR,
    p_nombre_quimica VARCHAR,
    p_resistencia_interna NUMERIC,
    p_capacidad_nominal NUMERIC,
    p_capacidad_1 NUMERIC,
    p_capacidad_2 NUMERIC DEFAULT NULL,
    p_capacidad_3 NUMERIC DEFAULT NULL,
    p_id_usuario INTEGER DEFAULT NULL,
    p_observaciones TEXT DEFAULT NULL
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_id_quimica INTEGER;
    v_id_celda INTEGER;
BEGIN
    SELECT id_quimica
    INTO v_id_quimica
    FROM celdas.catalogo_quimicas
    WHERE UPPER(BTRIM(nombre_quimica)) = UPPER(BTRIM(p_nombre_quimica))
      AND activo = TRUE
    LIMIT 1;
    IF v_id_quimica IS NULL THEN
        RAISE EXCEPTION 'La química "%" no existe o está inactiva.', p_nombre_quimica;
    END IF;
    INSERT INTO celdas.celdas_inventario (
        id_celda_codigo,
        id_quimica,
        tamano,
        numero_celda,
        resistencia_interna,
        capacidad_nominal,
        capacidad_1,
        capacidad_2,
        capacidad_3,
        capacidad_total,
        id_usuario_registro,
        observaciones
    )
    VALUES (
        p_id_celda_codigo,
        v_id_quimica,
        'TEMP',
        1,
        p_resistencia_interna,
        p_capacidad_nominal,
        p_capacidad_1,
        p_capacidad_2,
        p_capacidad_3,
        0,
        p_id_usuario,
        p_observaciones
    )
    RETURNING id_celda INTO v_id_celda;
    RETURN v_id_celda;
END;
$$;



---FUNCIÓN PARA RECHAZAR UNA CELDA DEFECTUOSA
CREATE OR REPLACE FUNCTION celdas.rechazar_celda(
    p_id_celda INTEGER,
    p_id_usuario INTEGER,
    p_motivo TEXT
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_estado_actual VARCHAR(20);
BEGIN
    IF p_motivo IS NULL OR BTRIM(p_motivo) = '' THEN
        RAISE EXCEPTION 'Debes especificar el motivo del rechazo.';
    END IF;
    SELECT estado
    INTO v_estado_actual
    FROM celdas.celdas_inventario
    WHERE id_celda = p_id_celda
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'La celda seleccionada no existe.';
    END IF;
    IF v_estado_actual <> 'DISPONIBLE' THEN
        RAISE EXCEPTION 'Solo se pueden rechazar celdas en estado DISPONIBLE (estado actual: %).', v_estado_actual;
    END IF;
    UPDATE celdas.celdas_inventario
    SET estado = 'RECHAZADA',
        observaciones = 'Motivo: ' || BTRIM(p_motivo),
        fecha_actualizacion = CURRENT_TIMESTAMP
    WHERE id_celda = p_id_celda;
    INSERT INTO celdas.historial_celdas (
        id_celda,
        evento,
        estado_anterior,
        estado_nuevo,
        id_usuario,
        observaciones
    )
    VALUES (
        p_id_celda,
        'RECHAZO',
        'DISPONIBLE',
        'RECHAZADA',
        p_id_usuario,
        'Motivo: ' || BTRIM(p_motivo)
    );
    RETURN TRUE;
END;
$$;



---PROTEGER CATÁLOGOS DE CELDAS CONTRA ELIMINACIÓN FÍSICA
CREATE TRIGGER trg_proteger_celdas_quimicas
BEFORE DELETE OR TRUNCATE ON celdas.catalogo_quimicas
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();

CREATE TRIGGER trg_proteger_celdas_tam
BEFORE DELETE OR TRUNCATE ON celdas.catalogo_tam
FOR EACH STATEMENT EXECUTE FUNCTION public.impedir_eliminacion_catalogos_maestros();



---AUDITORÍA DEL ESQUEMA CELDAS HACIA PUBLIC
CREATE OR REPLACE FUNCTION celdas.registrar_auditoria_celdas()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_accion VARCHAR(30);
    v_id_registro BIGINT;
    v_datos_anteriores JSONB;
    v_datos_nuevos JSONB;
    v_old JSONB;
    v_new JSONB;
    v_tabla_nombre TEXT := 'celdas.' || TG_TABLE_NAME;
    v_descripcion TEXT;
BEGIN
    v_old := CASE WHEN TG_OP IN ('UPDATE', 'DELETE') THEN to_jsonb(OLD) ELSE '{}'::jsonb END;
    v_new := CASE WHEN TG_OP IN ('INSERT', 'UPDATE') THEN to_jsonb(NEW) ELSE '{}'::jsonb END;
    IF TG_OP = 'INSERT' THEN
        v_accion := 'CREAR';
    ELSIF TG_OP = 'DELETE' THEN
        v_accion := 'ELIMINAR';
    ELSIF TG_OP = 'UPDATE' THEN
        IF (v_old ? 'activo') AND (v_new ? 'activo')
           AND (v_old ->> 'activo')::BOOLEAN IS DISTINCT FROM (v_new ->> 'activo')::BOOLEAN THEN
            v_accion := CASE WHEN (v_new ->> 'activo')::BOOLEAN IS TRUE THEN 'ACTIVAR' ELSE 'DESACTIVAR' END;
        ELSE
            v_accion := 'MODIFICAR';
        END IF;
    END IF;
    IF TG_TABLE_NAME = 'catalogo_quimicas' THEN
        v_id_registro := COALESCE(NEW.id_quimica, OLD.id_quimica);
    ELSIF TG_TABLE_NAME = 'catalogo_tam' THEN
        v_id_registro := COALESCE(NEW.id_tamano, OLD.id_tamano);
    ELSIF TG_TABLE_NAME = 'celdas_inventario' THEN
        v_id_registro := COALESCE(NEW.id_celda, OLD.id_celda);
    END IF;
    IF TG_OP = 'UPDATE' THEN
        SELECT COALESCE(jsonb_object_agg(o.key, o.value), '{}'::jsonb)
        INTO v_datos_anteriores
        FROM jsonb_each(v_old) AS o
        WHERE NOT ((v_new -> o.key) IS NOT DISTINCT FROM o.value);
        SELECT COALESCE(jsonb_object_agg(n.key, n.value), '{}'::jsonb)
        INTO v_datos_nuevos
        FROM jsonb_each(v_new) AS n
        WHERE NOT ((v_old -> n.key) IS NOT DISTINCT FROM n.value);
    END IF;
    IF TG_TABLE_NAME = 'celdas_inventario' AND TG_OP = 'UPDATE' AND NEW.estado = 'RECHAZADA' THEN
        v_descripcion := 'Celda rechazada (' || NEW.id_celda_codigo || '). ' || COALESCE(NEW.observaciones, '');
    ELSE
        v_descripcion := CASE TG_OP
            WHEN 'INSERT' THEN 'Se creó un registro en ' || v_tabla_nombre
            WHEN 'UPDATE' THEN 'Se modificó un registro en ' || v_tabla_nombre
            WHEN 'DELETE' THEN 'Se eliminó un registro de ' || v_tabla_nombre
        END;
    END IF;
    INSERT INTO public.auditoria_sistema (
        id_usuario,
        accion,
        tabla_afectada,
        id_registro_afectado,
        datos_anteriores,
        datos_nuevos,
        descripcion
    )
    VALUES (
        NULLIF(current_setting('tronix.usuario_id', true), '')::BIGINT,
        v_accion,
        v_tabla_nombre,
        v_id_registro,
        v_datos_anteriores,
        v_datos_nuevos,
        v_descripcion
    );
    RETURN COALESCE(NEW, OLD);
END;
$$;

CREATE TRIGGER trg_auditoria_celdas_quimicas
AFTER INSERT OR UPDATE ON celdas.catalogo_quimicas
FOR EACH ROW EXECUTE FUNCTION celdas.registrar_auditoria_celdas();

CREATE TRIGGER trg_auditoria_celdas_tam
AFTER INSERT OR UPDATE ON celdas.catalogo_tam
FOR EACH ROW EXECUTE FUNCTION celdas.registrar_auditoria_celdas();

CREATE TRIGGER trg_auditoria_celdas_inventario
AFTER UPDATE OF estado, resistencia_interna, capacidad_nominal, capacidad_1, capacidad_2, capacidad_3, performance
ON celdas.celdas_inventario
FOR EACH ROW EXECUTE FUNCTION celdas.registrar_auditoria_celdas();



---VISTA DE INVENTARIO DE CELDAS
CREATE VIEW celdas.vista_celdas_inventario AS
SELECT
    ci.id_celda,
    ci.id_celda_codigo AS id,
    ci.numero_celda,
    cq.nombre_quimica AS quimica,
    ci.tamano,
    ci.resistencia_interna,
    ci.capacidad_nominal,
    ci.capacidad_1,
    ci.capacidad_2,
    ci.capacidad_3,
    ci.capacidad_total,
    COALESCE(ci.performance, 'PENDIENTE') AS performance,
    ci.estado,
    u.nombre_completo AS registrado_por,
    ci.fecha_registro
FROM celdas.celdas_inventario ci
JOIN celdas.catalogo_quimicas cq ON cq.id_quimica = ci.id_quimica
JOIN public.usuarios_sistema u ON u.id_usuario = ci.id_usuario_registro;



---VISTA DE HISTORIAL DE CELDAS
CREATE OR REPLACE VIEW celdas.vista_historial_celdas AS
SELECT
    MAX(hc.id_historial) AS id_historial,
    lpad(hc.folio_movimiento::text, 8, '0') AS folio,
    hc.folio_movimiento,
    CASE
        WHEN COUNT(*) = 1 THEN MAX(ci.id_celda_codigo)
        ELSE MIN(ci.id_celda_codigo) || ' (+' || (COUNT(*) - 1)::text || ' celdas)'
    END AS id,
    STRING_AGG(ci.id_celda_codigo, ', ' ORDER BY ci.id_celda_codigo) AS ids_detalle,
    COUNT(*) AS total_celdas,
    hc.evento,
    MAX(hc.estado_anterior) AS estado_anterior,
    MAX(hc.estado_nuevo) AS estado_nuevo,
    hc.id_esquema,
    hc.folio_tronix,
    u.nombre_completo AS usuario,
    MAX(hc.fecha_hora)::date AS fecha,
    MAX(hc.fecha_hora)::time without time zone AS hora,
    MAX(hc.observaciones) AS observaciones
FROM celdas.historial_celdas hc
JOIN celdas.celdas_inventario ci ON ci.id_celda = hc.id_celda
JOIN public.usuarios_sistema u ON u.id_usuario = hc.id_usuario
GROUP BY
    hc.folio_movimiento,
    hc.evento,
    CASE WHEN hc.evento = 'RECHAZO' THEN hc.id_historial ELSE 0 END,
    hc.id_esquema,
    hc.folio_tronix,
    u.nombre_completo;



---PERMISOS SOBRE EL ESQUEMA CELDAS
GRANT USAGE ON SCHEMA celdas TO usuario_nuevo;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA celdas TO usuario_nuevo;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA celdas TO usuario_nuevo;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA celdas TO usuario_nuevo;
GRANT SELECT ON TABLE celdas.vista_celdas_inventario TO usuario_nuevo;
GRANT SELECT ON TABLE celdas.vista_historial_celdas TO usuario_nuevo;

















































	