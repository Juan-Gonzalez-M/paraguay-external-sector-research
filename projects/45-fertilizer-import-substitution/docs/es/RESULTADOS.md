# Resultados vigentes — análisis v3

> Nota de la versión pública: las rutas de este documento (`codigo/`, `datos/`, `resultados/...`) son las del entorno original. En este repositorio: `src/`, `data/`, `results/` (tablas agregadas) y `results/_runs/<corrida>/` (corridas nuevas). Véase `README.md` de esta carpeta.

**La parte de la pérdida de volumen del líder previo que compensan otros orígenes varía entre los seis episodios seleccionados** [redacción revisada en la versión pública; el original decía que la sustitución «es heterogénea»]. Dos de seis episodios muestran compensación completa de la caída del líder. En 2022 los tres productos muestran compensación parcial y cantidades totales inferiores a la media 2020–2021. Esto no identifica un efecto causal de guerra, sanciones o logística.

Se procesaron 13.360.960 registros de 120 archivos; 10.309 pertenecen a las tres subpartidas. La población primaria es IC04. Son admisibles 28 de 30 producto-años y 20 de 24 candidatos con referencia de dos años. Urea 2019 queda fuera por una fila con cantidad cero; cloruro de potasio 2024 por dos claves despacho/ítem repetidas, cuatro filas. Esas filas se conservan y los años afectados no se reparan silenciosamente.

## Episodios completos

R es el aumento registrado desde otros países dividido por la caída del líder; cambio total es frente a la misma referencia de dos años. RU=Rusia, US=Estados Unidos. Los importes porcentuales están redondeados; las tablas conservan más precisión.

| Producto | Año | Líder previo | Cuota previa (%) | Caída líder (%) | R | Cambio total (%) |
|---|---:|---|---:|---:|---:|---:|
| Urea |2022|RU|53,98|66,13|0,478|−18,64|
| Cloruro de potasio |2022|RU|59,09|59,43|0,115|−31,07|
| Fosfato diamónico |2018|RU|60,64|64,28|0,095|−35,27|
| Fosfato diamónico |2021|RU|90,89|31,96|2,201|+34,89|
| Fosfato diamónico |2022|RU|60,41|80,75|0,244|−36,89|
| Fosfato diamónico |2024|US|55,93|45,51|3,774|+70,59|

La selección sin ventanas superpuestas conserva cinco episodios: excluye DAP2022 tras DAP2021. En ella también hay dos compensaciones completas. No son cinco perturbaciones independientes; no se convierte esa fracción en probabilidad de resiliencia del país.

En el seguimiento 2023 de los episodios 2022, cantidades totales frente a la referencia 2020–2021: urea+5,46%, cloruro de potasio+8,12% y DAP−16,73%. No son tasas interanuales ni evidencia sobre la recuperación del mismo inventario o uso agrícola. DAP2024 no tiene seguimiento completo dentro del alcance: queda censurado.

## Concentración y valores unitarios

La concentración puede reaparecer en otro origen. En urea, el HHI queda entre 0,39 y 0,40 en 2021, entre 0,25 y 0,26 en 2022 y entre 0,73 y 0,74 en 2024 (cotas calculadas solo con las celdas publicadas; el índice se retiene donde hay orígenes agrupados; redacción revisada en la versión pública); en 2024 Bolivia concentra 84,47% de los kilos IC04 observados. En DAP, China concentra 77,66% en 2024, HHI entre 0,63 y 0,64. Estas cifras describen la composición del régimen; no dependencia sobre producción/consumo domésticos ni causalidad entre concentración y caídas.

Los valores unitarios FOB/kg en 2022 aumentan frente a 2020–2021: urea 93,57%, cloruro de potasio 180,02% y DAP83,27%. No se denominan aumentos de precio homogéneo. La descomposición por origen×posición nacional se calcula, pero sus cuatro términos se retienen en la tabla publicada (n.p., control de divulgación): en todos los episodios hay grupos agrupados y los términos de entrada y salida, con las celdas publicadas, devolvían celdas de una sola fila de declaración. La descomposición completa de los seis episodios está en `resultados/descomposicion_v1/` del registro original (no distribuida).

## Sensibilidades

| Variante | Candidatos admisibles | Episodios | Compensación completa |
|---|---:|---:|---:|
| Principal: líder 50%, caída 30%, media 2 años |20|6|2|
| Caída 20% |20|6|2|
| Caída 40% |20|5|1|
| Líder 40% |20|8|4|
| Líder 60% |20|3|1|
| Referencia sólo año previo |21|6|2|
| IC04+IC09, separada |20|6|2|

La mediana de R varía de 0,244 a 0,986 entre las variantes de umbral; con referencia de un año es 0,482; con IC04+IC09 se retiene por el control de divulgación de las tablas publicadas [redacción revisada en la versión pública: el original daba la cifra, que permitía recuperar una fila IC09 por diferencia]. La mediana de la razón contable varía entre las reglas probadas, que pueden seleccionar conjuntos distintos de episodios [redacción revisada en la versión pública; el original decía que no hay una tasa universal de sustitución]. Los conjuntos de episodios cambian y se publican en `candidatos_sensibilidades.csv`; no se escoge la variante más favorable.

## Lectura y frontera

El piloto aporta un panel trazable por producto/origen y una forma reproducible de distinguir compensación parcial, completa y reconcentración. No mide abastecimiento efectivo, adopción de fertilizantes, inventarios, elasticidades tecnológicas ni bienestar. No demuestra que diversificar hubiera evitado una pérdida y no permite recomendar un país proveedor. [Frase omitida en la versión pública: se refería a un anexo de presentación interno no publicado.] La validación técnica pertenece al mismo autor; la revisión cruzada y humana no se afirman realizadas.
