# Contrato del proyecto 45 — fijado antes de calcular los resultados

Fecha del encargo: 11 de octubre de 2026, America/Asuncion. Piloto retrospectivo descriptivo; no identifica shocks exógenos ni estima resiliencia causal. No constituye preregistración histórica. Se inspeccionaron previamente encabezados, disponibilidad de archivos y una muestra de enero de 2024 para decidir factibilidad y población, sin calcular episodios ni sus resultados.

## Pregunta y población

Cuando cae el volumen registrado desde un país de origen previamente dominante, ¿aumenta el registrado desde otros orígenes y se sostiene el total del mismo producto? País de origen no equivale a procedencia, país exportador o proveedor empresarial. No se mide dependencia sobre consumo nacional porque faltan producción e inventarios domésticos.

Tres subpartidas HS6, examinadas separadamente: 310210 (urea, incluso en disolución acuosa), 310420 (cloruro de potasio), 310530 (fosfato diamónico). Los kilos son de mercancía, no de nutriente; dentro de cada HS6 pueden cambiar calidad, concentración o uso. No se certifica destino agrícola efectivo. Se conserva el código nacional completo y sus descripciones. La correspondencia HS se contrasta con fuentes OMC; no se empalman códigos nacionales por semejanza de etiquetas.

Archivos mensuales DNA/SOFIA adquiridos en septiembre de 2026 y registrados por SHA en el inventario compartido, enero de 2015–diciembre de 2024 (120 archivos existentes). No se usa 2025, cuyo diciembre no está disponible localmente. Cada archivo debe verificar su hash comprimido; se registra además hash descomprimido y comparación con inventario. Se conserva toda fila de los tres HS6, incluyendo operaciones/regímenes fuera del análisis, con archivo, fila CSV, línea física y campos originales. Toda otra fila recibe clasificación contable explícita. No se usan ni modifican DuckDB o evidencia sellada.

Población primaria: OPERACION=IMPORTACION y DESTINACION=IC04, importación a consumo con documento de transporte. IC09 se añade sólo como sensibilidad administrativa separada (nacionalización desde depósito); no se declara equivalente a IC04. Los demás códigos, incluidos IFC1, quedan conservados y cuantificados, sin sumarlos al estimando principal. IC04 mide declaraciones bajo ese régimen, no todos los ingresos físicos ni importaciones definitivas únicas. Las claves despacho/ítem repetidas no se deduplican: se reportan y bloquean los producto-años afectados para inferencia del piloto hasta explicar la colisión.

## Controles de admisión y contabilidad

Decodificación latin-1 según archivo adquirido; los textos se preservan, incluso mojibake. Se conserva encabezado original; se admite el alias conocido AÃ\u0091O para el campo año y POSICION con espacio final. El código HS6 se deriva sólo de patrón explícito cuatro dígitos, punto, dos dígitos, punto, o una cadena numérica nacional. Números aceptados por gramática decimal con coma y eventual agrupación de miles documentada; no se sustituye falta o error por cero.

Cada registro: observado fuera de HS, fila HS seleccionada, fila malformada o línea con NUL. Cualquier fila no clasificable o con NUL bloquea el mes y los años que lo usan. Cada fila seleccionada recibe una razón primaria (otro régimen/operación, origen faltante, número inválido/no positivo, fecha inconsistente, o admitida). Cantidad neta debe ser positiva y FOB no negativo. Todo rechazo dentro de IC04 bloquea ese producto-año. Países conservan etiqueta exacta; no se fusionan alias por parecido. Se informa la diversidad de etiquetas y se inspeccionan las de los líderes.

La ausencia de una fila país-producto en un archivo admisible aporta cero únicamente a la **suma de registros observados**. No se imputa una observación fuente de cero ni se afirma comercio real nulo. Mes sin archivo o con rechazo no es cero. Las salidas diferencian presencia de registros, exclusión y agregado. Un producto-año exige 12 archivos completos y cantidad anual positiva, pero no doce meses con compras positivas.

## Medición y episodios

Por producto y año: kilos, FOB USD nominal, valor unitario FOB USD/kg, cuotas en kilos y valor, HHI en kilos, mayor cuota y origen líder. No se suman kilos de distintos productos. No se denomina precio al valor unitario ni se interpreta FOB como costo puesto en Paraguay.

Para año t=2017,…,2024, referencia = promedio anual de t−2 y t−1, por país y total. El líder se elige por kilos de esa referencia; empate exacto excluye el candidato. Episodio primario: cuota previa del líder >=50% y caída de sus kilos respecto de referencia >=30%. La regla recorre todos los candidatos, sin seleccionar países o fechas según recuperación posterior.

D = kilos previos del líder − kilos actuales del líder; G = kilos actuales de otros − kilos previos de otros. Sustitución contable R=G/D, sin truncar valores negativos ni superiores a uno. Variación total = (G−D)/total previo. R>=1 equivale aritméticamente a total no menor; no son dos pruebas independientes. También se informa el cambio del valor unitario agregado y composición por origen/código nacional. No se atribuye la caída a sanción, guerra, logística o demanda sin evidencia adicional.

Se reportan todos los episodios. Para una síntesis no superpuesta, por producto se conserva el primer episodio cronológico y se exige distancia mínima de tres años respecto del último retenido: evita solapar sus ventanas t−2…t. Los episodios de productos distintos pueden compartir shocks y no se tratan como independientes. Sin pruebas t, errores estándar ni afirmaciones poblacionales. Seguimiento t+1 sólo si existe año completo, con la misma referencia y líder; el resto es censurado, no fracaso.

Sensibilidades fijadas: umbral de caída 20% y 40%, liderazgo 40% y 60% (cambios de uno en uno), referencia sólo t−1 y población IC04+IC09 separada. Se publican aunque cambien la lectura. Concentración por valor acompaña a la de kilos sin reemplazarla después de ver resultados.

## Entrega y decisión

Código de extracción streaming a una hebra, fuentes por referencia, contabilidad exhaustiva, manifiestos SHA, tablas de candidatos/episodios, gráficos y verificador por implementación distinta. No se invoca revisión humana ni independiente por otro autor si no se ha realizado. Una falta de soporte lleva a resultado limitado o no identificable; no se relajan reglas para crear episodios. [Frase omitida en la versión pública: se refería a un material de presentación interno no publicado.]
