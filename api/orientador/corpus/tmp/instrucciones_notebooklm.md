# Cómo generar los `.txt` del corpus con NotebookLM

1. Crea **un cuaderno por tema** y agrega como fuentes las URLs de ese tema en [fuentes.md](fuentes.md). Los PDF se suben como archivo.
2. Si NotebookLM no logra leer una URL, abre la página, guárdala como PDF (`Archivo → Imprimir → Guardar como PDF`) y súbela. Revisa que quede la fecha de actualización.
3. Pega el **texto de instrucciones** de abajo, cambiando `<TEMA>` y `<FECHA DE HOY>`. Si la respuesta se corta, pide: "Continúa desde la sección N".
4. Guarda el resultado como `<archivo>.txt` en esta carpeta, en UTF-8 y **sin** formato de documento (texto plano).
5. Revisa el archivo con la lista de control antes de cargarlo.

## Texto de instrucciones (copiar y pegar)

```
Genera un documento en texto plano sobre el tema "<TEMA>" usando EXCLUSIVAMENTE las fuentes de este cuaderno.

Reglas obligatorias:
1. No agregues datos que no estén en las fuentes. Si un campo no aparece, escribe exactamente: No indicado en la fuente.
2. No deduzcas ni completes requisitos, montos, plazos ni fechas.
3. Una sección "## N. Nombre" por cada beneficio o trámite, numeradas desde 1. Si hay más de 15, entrega las primeras 15 y espera a que te pida continuar.
4. Cada sección debe entenderse sola: repite el nombre del beneficio y no uses frases como "lo anterior" o "igual que el punto anterior".
5. Toda cifra lleva su unidad y, si la fuente la trae, su fecha o año.
6. En FUENTE escribe la URL exacta de la fuente usada. Si la fuente es un PDF subido, escribe su nombre y la URL oficial si aparece.
7. Si dos fuentes se contradicen, incluye ambas versiones y di en NOTA DE REVISIÓN cuáles son.
8. No uses tablas, negritas, viñetas anidadas ni emojis. No agregues introducción, resumen ni conclusión.

Formato exacto:

# TEMA: <TEMA>
# ACTUALIZADO: <FECHA DE HOY>

## 1. Nombre del beneficio o trámite
FUENTE: https://...
ORGANISMO: institución responsable
VIGENCIA: fecha de actualización o de vigencia que diga la fuente
ESTADO: Vigente, o Postulación cerrada (con la fecha), o Reemplazado por (nombre); si la fuente no lo dice, No indicado en la fuente
QUÉ ES: dos o tres líneas
A QUIÉN LE CORRESPONDE:
- Edad: ...
- Tramo del Registro Social de Hogares: ...
- Previsión de salud o de pensiones: ...
- Otros requisitos: ...
MONTO: ...
PLAZOS: ...
CÓMO SE ACCEDE:
1. ...
2. ...
DOCUMENTOS: ...
CANAL: en línea, presencial o automático, con la dirección si la fuente la trae
EXCLUSIONES: ...
NOTA DE REVISIÓN: contradicciones o datos dudosos; si no hay, escribe Ninguna.
```

## Lista de control antes de cargar un `.txt`

- Abre al menos 3 secciones al azar y compara montos, plazos, edad y tramo con la página de la `FUENTE`.
- Todas las secciones tienen `FUENTE:` con una URL de `chileatiende.gob.cl`, `ventanillaunicasocial.gob.cl`, `fonasa.gob.cl` o `registrosocial.gob.cl`.
- No quedó ningún RUT, correo, teléfono personal ni nombre de una persona.
- Las fechas de `VIGENCIA` no están vencidas.
- Toda sección con una convocatoria cerrada o un beneficio reemplazado lo dice en `ESTADO:`. La aplicación no debe presentarlo como disponible.
- Los campos que faltan dicen "No indicado en la fuente" y no tienen texto inventado.

## Por qué este formato

Cada `##` es una unidad completa: la aplicación la guardará como un fragmento, así un requisito no queda separado del nombre de su beneficio. `FUENTE:` es lo que se cita en las respuestas, y `A QUIÉN LE CORRESPONDE` es lo que permitirá comparar con el perfil de la persona.
