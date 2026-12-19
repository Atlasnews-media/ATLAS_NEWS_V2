---
title: "Eliseum comprueba la entrega de archivos a ATLAS NEWS"
summary: "Documento de prueba para verificar la escritura de Eliseum en una rama de laboratorio, sin publicar una edición."
publishedAt: "2026-12-18T22:40:00-03:00"
cutoffAt: "2026-12-18T22:37:00-03:00"
type: "daily"
editionSlot: "morning"
status: "draft"
tags:
  - prueba-de-integracion
sources:
  - name: "Contrato editorial de ATLAS NEWS"
    url: "https://github.com/Atlasnews-media/ATLAS_NEWS_V2/blob/main/docs/CONTRATO_EDITORIAL.md"
featured: false
demo: true
highlights:
  - label: "La prueba se limita a una rama de laboratorio"
    text: "Eliseum escribe un solo archivo sin modificar la rama principal del repositorio."
  - label: "El archivo usa la estructura editorial de ATLAS NEWS"
    text: "El documento conserva campos de control y secciones del formato de edición."
  - label: "El resultado se comprueba en el commit"
    text: "La prueba vuelve a leer los bytes del archivo en el SHA devuelto por GitHub."
  - label: "El borrador no inicia la cadena de publicación"
    text: "No se abre un pull request ni se ejecuta la promoción."
  - label: "La prueba no informa noticias ni precios de mercado"
    text: "Solo acredita el transporte del documento y no sustituye una edición."
---

## Hecho central

Prueba de escritura de un borrador en el laboratorio de ATLAS NEWS.

## En una mirada

Se comprueban el destino, la integridad del texto y el commit. No es una edición para lectores.

## Por qué importa

Un documento que solo existe en la conversación no demuestra escritura en GitHub. La lectura posterior desde el commit confirma qué llegó. La separación del laboratorio protege la edición pública.

## Mercados globales

No aplica: este documento no contiene cifras de mercado.

## Chile

No aplica: la prueba no evalúa efectos para Chile.

## Tasas, monedas y commodities

No se incluyen valores de prueba ni cotizaciones ficticias.

## Qué observar

Confirmar el SHA, verificar el texto y mantener intacta la rama principal.
