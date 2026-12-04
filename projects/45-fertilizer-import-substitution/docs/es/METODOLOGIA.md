# Método y estimandos

Contrato inicial más ADENDA_ORIGEN.md. La unidad fuente es fila administrativa con coordenada; la unidad analítica es producto HS6, país de origen derivado y año, dentro de la población declarada. La agregación conserva recuentos de filas y no afirma que sean embarques únicos. No se agrupan distintos HS6 en una cantidad total de fertilizante.

La cuota por origen se calcula en kilos de mercancía. HHI es la suma de cuotas al cuadrado; también se calcula un HHI de valores FOB como diagnóstico. Las cuotas no prueban dependencia del consumo doméstico. País de origen se toma del campo correspondiente, mediante una correspondencia explícita que mantiene las etiquetas fuente y se contrasta con M49/ISO. No se usa país de procedencia como sustituto.

Para un producto en año t, sea q la media anual por país en t−2 y t−1 y Q su suma. Se selecciona el país con mayor q antes de mirar t. Un episodio exige q_líder/Q>=0,5 y una caída de su cantidad al menos 0,3. Todos los candidatos quedan en `candidatos.csv`, incluidos los bloqueados y los que no cumplen la regla.

Sea D=q_líder−q_líder,t>0 y G=(Q_t−q_líder,t)−(Q−q_líder). El cociente R=G/D mide sustitución contable. La variación total es (G−D)/Q. R>=1 y total no menor son equivalentes por construcción; no se reportan como dos hallazgos estadísticos independientes. R no se trunca. Un origen sin filas actuales aporta cero a la suma observada y queda señalado; no es una observación fuente de comercio real nulo.

Se conservan todos los episodios y una selección cronológica sin ventanas superpuestas dentro de producto, separada al menos tres años. No se calculan p-valores ni errores estándar: productos y años comparten condiciones globales y locales. El seguimiento t+1 mantiene líder y referencia inicial; no sustituye la referencia por t ni convierte la ausencia de seguimiento en fracaso. Las sensibilidades se publican completas con umbrales 20/40% de caída,40/60% de liderazgo, referencia de un año y población IC04+IC09.

## Valor unitario y composición

El cociente FOB USD/kg no es un precio homogéneo. La descomposición adicional por origen×posición nacional completa es una identidad, añadida después de fijar los episodios y sin cambiar su selección. Para grupos presentes en ambas ventanas, el cambio se separa simétricamente en cambio de valor unitario dentro de grupo, ponderado por la cuota media, y cambio de cuota, ponderado por el valor unitario medio. Los grupos entrantes aportan su FOB actual dividido por kilos totales actuales; los salientes restan su FOB previo dividido por kilos totales previos. No se imputa precio a grupos ausentes.

La suma de los cuatro términos reproduce el cambio agregado, con residuo numérico menor a 10⁻²⁰ en cálculo Decimal. El término «dentro de grupo» aún puede contener calidad, contratos o variación de composición no observada: no se denomina inflación pura. La composición nacional puede cambiar por nomenclatura; se conservan posiciones exactas y entradas/salidas, sin empalmes automáticos. No se convierte FOB a CIF ni se deflacta.

## Diseño retrospectivo y límites

El contrato se escribió después de inspeccionar factibilidad pero antes del primer cálculo de episodios. La gramática numérica y la identidad de países se corrigieron tras revisar resultados preliminares, dejando incidencias y versiones. Esto no es un holdout intacto ni una preregistración histórica. No se cambió el umbral para obtener una conclusión deseada. Una caída endógena de importaciones no identifica una perturbación de oferta, y recuperación de cantidades no acredita continuidad productiva, bienestar o acceso de agricultores.
