# Contrato editorial del MVP

## Ediciones

Una edición diaria o semanal debe incluir los siguientes metadatos:

| Campo           | Regla                                                                                |
| --------------- | ------------------------------------------------------------------------------------ |
| `title`         | Entre 8 y 140 caracteres                                                             |
| `summary`       | Entre 40 y 320 caracteres                                                            |
| `publishedAt`   | Fecha ISO 8601 con zona horaria                                                      |
| `cutoffAt`      | Cierre informativo ISO 8601 con zona horaria                                         |
| `type`          | `daily` o `weekly`                                                                   |
| `editionSlot`   | En `daily`: `morning`, `midday` o `evening`; ausencia = `morning` por compatibilidad |
| `status`        | `draft` o `published`                                                                |
| `tags`          | Al menos una etiqueta                                                                |
| `sources`       | Al menos una fuente con nombre y URL válida                                          |
| `featured`      | Indicador booleano; por defecto `false`                                              |
| `editionNumber` | Entero positivo opcional                                                             |
| `highlights`    | Entre 3 y 6 claves breves para la portada                                            |

En toda nueva edición General diaria, `highlights` debe contener **exactamente cinco** claves. Ni cuatro ni seis son válidos para una nueva General diaria. Las cinco claves deben derivar de la misma investigación internacional verificada y del mismo cuerpo editorial de la edición; esos mismos cinco elementos alimentan Portada y los consumidores sociales posteriores. Ningún proceso downstream debe inventar, completar o sustituir un highlight con contenido de otras secciones. El schema mantiene el rango histórico de 3 a 6 únicamente por compatibilidad con ediciones anteriores y otros tipos de edición; esa flexibilidad técnica no modifica el contrato funcional de nuevas General diarias.

**Fecha efectiva del contrato de cinco highlights: 2026-09-14.** Las ediciones General diarias anteriores a esa fecha quedan bajo grandfathering histórico y no deben reescribirse sólo para satisfacer el contrato actual. En particular, la edición del 2026-09-13 conserva sus cuatro highlights publicados. Los consumidores V2 actuales deben fallar cerrado si una reconstrucción histórica no cumple cinco highlights; no pueden fabricar, completar ni sustituir un quinto elemento. Cualquier reconstrucción excepcional de una edición histórica incompatible se trata como trabajo manual especial y no como ejecución del pipeline diario vigente.

### Alcance editorial de General diaria

General conserva su identidad técnica, colección, schema y estructura actuales, pero editorialmente cubre exclusivamente información internacional. Su investigación debe barrer el mundo según relevancia —incluyendo, cuando corresponda, América del Norte, América Latina fuera de Chile, Europa, Asia, Medio Oriente, África y Oceanía— y no concentrarse por rutina en Estados Unidos.

General no incorpora noticias domésticas chilenas, agenda legislativa local, decisiones o anuncios de autoridades chilenas, regulación nacional, datos macroeconómicos domésticos ni hechos empresariales exclusivamente locales. Esos hechos pertenecen a Nacional.

El encabezado técnico `## Chile` se conserva exactamente. Dentro de General, esa sección se utiliza únicamente para explicar el canal de transmisión hacia Chile de los hechos internacionales ya investigados por General. No abre una segunda investigación local ni introduce hechos domésticos nuevos para completar la sección.

Nacional es el propietario editorial exclusivo de los hechos locales de Chile. Mercados es el propietario editorial de precios, activos, flujos, posicionamiento y dinámica cross-asset. General puede mencionar reacciones de mercado cuando sean necesarias para comprender el hecho internacional y su relevancia, pero no sustituye la profundización propia de Mercados.

### Comprensibilidad de “En una mirada”

En una edición General diaria, cada `highlights[].label` funciona como un microtitular de comprensión inmediata, no como una categoría, código interno ni abreviatura de mesa. Debe expresar por sí solo qué pasó o qué implica, con lenguaje común para un lector interesado en economía pero no especialista.

Regla de aceptación: **¿un lector interesado en economía, pero no especialista, entiende la idea principal del título sin leer el texto inferior?** Si la respuesta es no, se reescribe únicamente el `label` usando la misma información ya verificada en `text` y en el cuerpo de la edición. No se abre una segunda búsqueda, no se genera una pieza nueva y no se modifican titulares de artículos ni las verticales Nacional, Mercados o Internacional.

Preferir una formulación con sujeto + hecho o consecuencia. Evitar etiquetas telegráficas o verbos técnicos sin referente claro, por ejemplo `Mercado repricia` o `Chile transmite`, cuando no explican por sí solos qué cambia. Los labels de la General pueden usar hasta 72 caracteres para privilegiar comprensión sobre brevedad artificial.

El cuerpo debe respetar este orden editorial:

1. Hecho central.
2. En una mirada.
3. Por qué importa.
4. Mercados globales.
5. Chile.
6. Tasas, monedas y commodities.
7. Qué observar.

Una sección puede indicar explícitamente que no hubo cambios materiales. No debe inventarse contenido para completar una sección. En General, `## Chile` debe limitarse al canal de transmisión de la evidencia internacional ya investigada; si no existe una transmisión material, puede declararlo brevemente sin incorporar noticias locales.

El archivo Markdown es la publicación definitiva. El cuerpo se renderiza en el sitio en el mismo orden y con el mismo texto recibido: no existe una etapa posterior de resumen, reescritura o adaptación. Los metadatos solo controlan portada, archivo, fechas, etiquetas y fuentes.

Las fuentes se declaran una sola vez en `sources` y el sitio las presenta al final de la edición. No debe repetirse una sección de metodología ni incluirse dentro del cuerpo el aviso general de inversión que ya aparece en el pie del sitio.

Cada fuente debe tener una URL pública y verificable. Los marcadores internos de ChatGPT, por ejemplo `cite...`, no son referencias válidas y bloquean la publicación.

La publicación debe escribirse para el lector. No debe mencionar el documento de preparación, el proceso interno ni expresiones como “briefing” o “brifing”.

## Nacional y Mercados

Las piezas de Nacional y Mercados comparten la colección `briefings` y deben incluir:

| Campo         | Regla                                                         |
| ------------- | ------------------------------------------------------------- |
| `title`       | Entre 8 y 160 caracteres                                      |
| `summary`     | Entre 40 y 320 caracteres                                     |
| `publishedAt` | Fecha ISO 8601 con zona horaria                               |
| `cutoffAt`    | Cierre informativo ISO 8601 con zona horaria                  |
| `section`     | `national` o `markets`                                        |
| `editionSlot` | `morning` o `midday`; ausencia = `morning` por compatibilidad |
| `status`      | `draft` o `published`                                         |
| `tags`        | Al menos una etiqueta                                         |
| `sources`     | Al menos una fuente con nombre y URL válida                   |
| `highlights`  | Opcional; si existe, exactamente tres claves                  |
| `demo`        | Debe ser `false`                                              |

El cuerpo debe desarrollar análisis propio de la vertical. Los hechos y fuentes pueden coincidir con la edición General cuando exista una conexión internacional pertinente, pero el texto no debe duplicar sus párrafos. Nacional es el propietario exclusivo de hechos domésticos chilenos y profundiza contexto, transmisión y consecuencias locales. Mercados es el propietario de precios, activos, flujos, posicionamiento y dinámica cross-asset. General conserva la señal internacional y no absorbe el desarrollo propio de estas verticales.

Los nombres deben respetar la sección declarada:

```text
AAAA-MM-DD-national-titulo-breve.md
AAAA-MM-DD-markets-titulo-breve.md
```

Un archivo Nacional no puede declarar `section: markets`, ni viceversa.

## Paquete editorial matutino

El paquete matutino diario utiliza una sola rama y un solo Pull Request:

```text
Rama: editorial/AAAA-MM-DD-morning
PR: Paquete editorial matutino — AAAA-MM-DD
```

Debe contener exactamente una edición General diaria para esa fecha. Puede contener además una pieza Nacional y una pieza Mercados. Nacional y Mercados son opcionales en la composición técnica del paquete y nunca crean un segundo paquete, merge o despliegue.

Los tres archivos comienzan como `draft`. La promoción a `published`, cuando corresponda, se realiza en la misma rama y sin reescribir el cuerpo.

### Contrato de promoción del Morning Package

La promoción es una transición mecánica, no una nueva etapa editorial. Para cada pieza válida que pase de `draft` a `published`:

- sólo pueden cambiar `status: draft → published` y `publishedAt`;
- `publishedAt` provisional debe reemplazarse por la hora efectiva real de promoción en formato ISO 8601 con zona horaria;
- `cutoffAt` permanece exactamente intacto y debe cumplir `cutoffAt <= publishedAt`;
- título, summary, tags, sources, highlights y cuerpo permanecen idénticos;
- una pieza que ya estaba `published` conserva su `publishedAt` durante una recuperación parcial;
- General es obligatoria; Nacional y Mercados continúan siendo soft-required y una vertical no promocionable no debe bloquear una General válida.

En una recuperación diferida de Matutina, el nombre del archivo conserva la fecha editorial original y `cutoffAt` conserva su valor. Se admite que `publishedAt` corresponda a una fecha posterior en America/Santiago sólo para piezas `published` de General diaria, Nacional y Mercados del tramo matutino cuyo corte corresponda a la fecha del nombre. Se mantienen los controles de orden temporal, identidad, completitud y duplicados; no se cambia la fecha editorial para simular una publicación del día.

La memoria editorial `data/editorial_state.json` puede ser leída por las tres piezas, pero dentro del paquete matutino solo la edición General puede modificarla. General solo evalúa y actualiza hilos efectivamente investigados dentro de su alcance internacional en esa ejecución; los demás hilos permanecen intactos. Nacional y Mercados no escriben memoria editorial de forma independiente.

## Paquete editorial mediodía

La edición de mediodía utiliza la misma colección, schemas, rutas públicas y publicador que la edición matutina. Su identidad se expresa mediante `editionSlot: "midday"`; la ausencia de `editionSlot` conserva semántica matutina para no exigir una reescritura de T1 → T4 ni del histórico.

```text
Rama: editorial/AAAA-MM-DD-midday
PR: Paquete editorial mediodía — AAAA-MM-DD
```

El paquete puede contener exactamente una General `daily` de la fecha objetivo y, como máximo, una pieza Nacional y una pieza Mercados con el mismo `editionSlot: "midday"`. Una publicación Matutina y una Mediodía de la misma fecha son válidas porque tienen identidades distintas; dos publicaciones del mismo tipo, fecha y `editionSlot` continúan siendo inválidas.

La promoción de Mediodía usa el mismo contrato mecánico de producción: sólo cambia `status: draft → published` y `publishedAt`; `cutoffAt`, contenido, fuentes, highlights y demás metadatos editoriales permanecen intactos. La publicación de Mediodía no elimina ni reescribe Matutina.

El número diario corresponde a la fecha editorial, no al número de archivos `daily`: Matutina y Mediodía de una misma fecha comparten el mismo N.º. La edición vigente de Portada es la publicación `daily` con `publishedAt` más reciente; su `editionSlot` determina si la navegación muestra `EDICIÓN MATUTINA` o `EDICIÓN MEDIODÍA`.

## Paquete editorial vespertino

Vespertina agrega un tercer `editionSlot: "evening"` en las colecciones General, Nacional y Mercados, sin modificar ni retirar Matutina o Mediodía. La rama canónica es `editorial/AAAA-MM-DD-evening`, con PR `Paquete editorial vespertino — AAAA-MM-DD`.

El productor exige exactamente una General `daily`, una Nacional y una Mercados del mismo día y slot. Las tres piezas empiezan en `draft` y sólo se promueven mediante `status: draft → published` y `publishedAt` efectivo, sin reescribir cuerpo, fuentes ni `cutoffAt`. Los gates fail-closed, manifiesto, auditor y publicador del sitio son compartidos; el HEAD validado debe ser el fusionado. Una Matutina productiva y verificable del mismo día es prerrequisito editorial.

Vespertina comparte el N.º diario con Matutina. Al quedar publicada con `publishedAt` posterior, se convierte en la edición vigente de Portada, que debe mostrar exactamente `EDICIÓN VESPERTINA`. `status.json` conserva los paquetes históricos y agrega `eveningPackage`; `/vespertino/` y las tres rutas de sección deben ser accesibles. No se activa TARDE. Reel es downstream sólo después de la verificación web; Vespertina no genera Carrusel ni Audio por sí sola.

## Lecturas seleccionadas

Cada lectura debe tener título, resumen, fecha, estado, etiquetas y una fuente principal. El autor es opcional.

## Convención de archivos

```text
AAAA-MM-DD-daily-titulo-breve.md
AAAA-MM-DD-weekly-titulo-breve.md
AAAA-MM-DD-national-titulo-breve.md
AAAA-MM-DD-markets-titulo-breve.md
AAAA-MM-DD-reading-titulo-breve.md
```

Los nombres usan minúsculas, caracteres ASCII y guiones. No se reemplaza un archivo existente salvo que se esté corrigiendo expresamente esa misma publicación. En una misma fecha pueden coexistir dos archivos `daily` únicamente si sus identidades productivas difieren por `editionSlot`; sus IDs y rutas siguen siendo los nombres completos de archivo.

## Estados

- `draft`: se conserva y valida, pero no debe aparecer públicamente.
- `published`: puede aparecer en portada, índices, archivo, RSS y sitemap.

La automatización comenzará siempre en modo `draft` durante el periodo de calibración.
