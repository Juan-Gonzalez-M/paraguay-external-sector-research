# Validación técnica y estado de revisión

> Nota de la versión pública: las rutas de este documento (`codigo/`, `datos/`, `resultados/...`) son las del entorno original. En este repositorio: `code/`, `data/`, `results/` (tablas agregadas) y `results/_runs/<corrida>/` (corridas nuevas). Véase `README.md` de esta carpeta.

**PASS técnico para el alcance descriptivo declarado.** Autor y verificador son la misma persona: no se afirma revisión independiente ni certificación. Este documento registra comprobaciones, no sustituye una revisión económica independiente.

## Qué se comprobó

- Extracción streaming de 120 archivos,13.360.960 registros,10.309 filas de los productos seleccionados. Coinciden los SHA-256 comprimidos y descomprimidos con el inventario previo. Cero líneas NUL, cero filas malformadas y cero posiciones no clasificables.
- Contabilidad por archivo y causa: filas fuera de productos, fuera de operación/destinación, admitidas o rechazadas. Se conservan todas las filas seleccionadas, sus coordenadas y originales. No se deduplican colisiones para obtener una clave artificial.
-66 etiquetas de origen se corresponden explícitamente con 41 códigos. Los códigos y prefijos publicados se contrastan con el HTML M49 adquirido por hash. La asignación de nombres sin prefijo es técnica y explícita, no revisión humana.
- `codigo/verificar.py` utiliza csv/Decimal, sin importar funciones de extracción o análisis. Reconstruye soporte, sumas por país/año, HHI, líderes previos y los 168 candidatos de las siete variantes. **48.094 aserciones pasan**, muchas de ellas repetidas por fila; no son 48.094 pruebas económicas independientes.
- Relectura de seis coordenadas de cuatro CSV originales: ejemplos de cada producto, cantidad cero, colisión y observación 2024. Todos los campos JSON coinciden exactamente con las filas originales. La trazabilidad de otras filas queda por hash/archivo/ordinal, no como cotejo humano exhaustivo.
- Se detectan y excluyen dos producto-años: urea 2019 por una cantidad cero y cloruro de potasio 2024 por dos claves repetidas, cuatro filas. Los 28 restantes son admisibles; los candidatos que requieren años bloqueados se excluyen. Los cinco episodios sin superposición siguen la regla cronológica sin eliminar filas del listado completo de seis.
- La identidad de descomposición de valor unitario reproduce los seis cambios con residuo absoluto menor a 10⁻²⁰. Esto valida álgebra, no una interpretación como inflación pura.
- Tres pruebas focales de gramática numérica y códigos HS pasan. [Frase omitida en la versión pública: pruebas de herramientas internas de investigación, no incluidas en este repositorio. Las pruebas de `code/test_45.py` se ampliaron después; véase `CHANGELOG.md`.]

## Reproducción de las comprobaciones

Desde el proyecto:

```sh
python3 codigo/verificar.py resultados/analisis_v3
python3 -m unittest discover -s codigo -p test_45.py
```

`resultados/analisis_v3/VERIFICACION.json` conserva el detalle, hashes del verificador y ejecución. `resultados/descomposicion_v1/VERIFICACION.json` registra la identidad adicional. Los manifiestos separan entradas, código, contrato y productos.

## Revisión visual

Se inspeccionó `concentracion_sustitucion.png`: unidades, etiquetas, límites y escala legibles. Los años bloqueados se muestran como interrupciones, sin unir una línea que atraviese 2019 para urea ni publicar 2024 para cloruro de potasio. El gráfico muestra todos los episodios, incluidos los superpuestos, y no transforma la fracción observada en frecuencia poblacional.

[Párrafo omitido en la versión pública: revisión visual de un anexo de presentación interno no publicado.]

## Qué no se comprobó ni se cambia

No se ejecutó la regresión completa de la base: este trabajo no modifica ingestión de plataforma, esquema, identidades canónicas, publicación o vistas, y no abrió DuckDB. No se certifican importaciones totales oficiales, uso agrícola, inventarios, pureza de fertilizante, precios homogéneos, disponibilidad histórica en tiempo real o causalidad. No se contactó a terceros ni se publicó el material. Las incidencias v1/v2 se preservan y no se oculta que los ajustes de implementación fueron posteriores a resultados preliminares.
