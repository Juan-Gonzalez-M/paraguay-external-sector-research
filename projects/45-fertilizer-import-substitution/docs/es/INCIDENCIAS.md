# Incidencias de implementación

## Extracción v1 y análisis v1

La extracción v1 verificó los 120 hashes y seleccionó 10.309 filas, pero la gramática numérica rechazó 26 celdas con coma inicial (por ejemplo `,25`, que representa 0,25 según la convención decimal del archivo). La evidencia original se preserva, junto a `archivo/extraer_v1.py`. Se amplía explícitamente la gramática para aceptar decimales sin cero inicial, conservando el texto original y la validación de signo. No se acepta cadena vacía como cero. Una cantidad `,0` sigue siendo cero y no satisface la regla de cantidad positiva.

La corrección se realiza después de inspeccionar la contabilidad y las tablas preliminares de v1; no cambia productos, umbrales, fechas, estimandos ni reglas económicas. `extraccion_v2` relee los mismos 120 archivos inmutables y vuelve a verificar sus hashes. El contrato inicial se preserva byte a byte; este documento registra la ampliación de la gramática aceptada.

El análisis v1 calculó tablas, pero falló al escribir el manifiesto por mezclar una ruta relativa con una absoluta. No es una corrida gobernante. Se conserva `archivo/analizar_v1.py`; la corrección resuelve la ruta al inicio. El análisis v2 completa los productos y manifiestos.

Se detectaron además dos claves despacho/ítem repetidas en cloruro de potasio de 2024, cada una con dos filas. No se deduplican ni se resuelven por igualdad de valores: el producto-año queda bloqueado conforme al contrato. Cualquier publicación de un total definitivo 2024 para ese producto requiere resolver antes esa colisión con evidencia de fuente.

## Identidad geográfica: v2 sustituida por v3

El análisis v2 pasó los controles aritméticos de etiquetas literales, pero no es válido como análisis de países: `RUSIA` y `RU - RUSIA`, entre otras variantes, se contaban por separado. En particular, la aparente desaparición de RUSIA en2020 no podía interpretarse como ausencia del país. El problema fue detectado al revisar la identidad de los líderes y la distribución de etiquetas por año. ADENDA_ORIGEN.md y la correspondencia explícita resuelven esa capa de identidad con evidencia M49 y códigos publicados. V3 recalcula todo sin cambiar reglas de selección económica; v2 y su verificación aritmética no se borran ni se presentan como resultados vigentes.
