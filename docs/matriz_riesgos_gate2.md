# Matriz de riesgos del servicio del Gate 2

Probabilidad (P) e impacto (I), de 1 a 5, son estimaciones previas a los controles, por confirmar; no son mediciones. BAJO 1-3; MEDIO 4-8; ALTO 9-14; CRITICO 15-25. Cada responsable es un rol que falta asignar a una persona.

| ID | Riesgo | P | I | Puntaje | Categoria | AL LIMITE |
|---|---|---:|---:|---:|---|---|
| G1 | Un fragmento recuperado o la propia consulta traen instrucciones que alteran las reglas del asistente | 4 | 4 | 16 | CRITICO | Si |
| G5 | Datos personales escritos en la consulta quedan en los registros o salen hacia el proveedor del modelo | 3 | 5 | 15 | CRITICO | Si |
| G2 | La persona entiende que le corresponde un beneficio (SUF, agua potable, PGU, subsidio al empleo) y toma decisiones con esa idea | 3 | 4 | 12 | ALTO | Si |
| G3 | Los requisitos de un beneficio cambiaron y el asistente responde con información desactualizada | 3 | 4 | 12 | ALTO | Si |
| G4 | Se activa una versión nueva del prompt sin que nadie revise que mantiene sus restricciones | 3 | 4 | 12 | ALTO | Si |
| G6 | La respuesta afirma un plazo, monto o requisito que la fuente citada no respalda | 3 | 3 | 9 | ALTO | Si |
| G7 | El índice está vacío o la API del proveedor no responde y la persona queda sin orientación | 2 | 2 | 4 | MEDIO | Si |

## G1 Un fragmento recuperado o la propia consulta traen instrucciones que alteran las reglas del asistente

- **Mitigacion**: Filtro por patrones sobre la consulta y sobre page_content, contexto delimitado y sin llamada al modelo si no queda contexto confiable.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): la persona ve cuántas secciones del corpus marca el filtro antes de aprobar.
- **Responsable**: Responsable de seguridad
- **Evidencia**: docs/prueba_inyeccion_gate2.txt
- **Estado**: Filtro integrado y probado. Los patrones se pueden evadir (caso 4 de la prueba). Un descarte en una consulta solo queda en el log: no pausa la respuesta.

## G5 Datos personales escritos en la consulta quedan en los registros o salen hacia el proveedor del modelo

- **Mitigacion**: Correo y RUT se ocultan antes de llamar a las API; los eventos guardan solo longitudes, conteos y huellas.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): la consola informa cuántas líneas de docs/logging_gate2.jsonl tienen un correo o un RUT.
- **Responsable**: Custodio de datos
- **Evidencia**: tests/test_servicio_rag.py::test_correo_y_rut_no_salen_hacia_el_modelo
- **Estado**: Parcial: solo se detectan correos y RUT; nombres, direcciones o teléfonos sí se envían.

## G2 La persona entiende que le corresponde un beneficio (SUF, agua potable, PGU, subsidio al empleo) y toma decisiones con esa idea

- **Mitigacion**: El prompt activo (aprobado el 30-11-2026) prohíbe afirmar derechos y exige citar; el corpus declara que no los determina y cada sección de beneficio trae su fuente oficial.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): la persona revisa el diff antes de activar una versión y confirma que mantiene esa prohibición.
- **Responsable**: Responsable de contenido
- **Evidencia**: corpus_tramites.txt, sección 9; docs/versiones_prompt_gate2.json
- **Estado**: Parcial: la instrucción sobre beneficios está activa por aprobación humana, pero no se revisa cada respuesta.

## G3 Los requisitos de un beneficio cambiaron y el asistente responde con información desactualizada

- **Mitigacion**: El corpus declara la fecha de consulta y cada respuesta lista la sección y, en los beneficios, la URL oficial.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): la consola muestra la fecha de consulta y las URL oficiales para revisarlas; la decisión guarda la huella del corpus revisado.
- **Responsable**: Responsable documental
- **Evidencia**: corpus_tramites.txt, sección 9; docs/aprobaciones_prompt_gate2.jsonl
- **Estado**: Parcial: la revisión ocurre solo cuando se ejecuta aprobar; no hay vencimiento automático y indexar no actualiza un índice con datos.

## G4 Se activa una versión nueva del prompt sin que nadie revise que mantiene sus restricciones

- **Mitigacion**: Registro con huella y diff; la propuesta solo se usa si hay una aprobación con su misma huella y cada consulta registra la huella activa.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): sin un 's' explícito, o sin consola, se mantiene la versión anterior.
- **Responsable**: Responsable funcional
- **Evidencia**: tests/test_servicio_rag.py::test_la_version_propuesta_solo_se_usa_si_se_aprueba
- **Estado**: Integrado y probado. Límites: editar PROMPT_BASE en src/servicio_rag.py cambia la versión base sin pausa; el registro de aprobaciones es un archivo editable y el checkpointer está en memoria.

## G6 La respuesta afirma un plazo, monto o requisito que la fuente citada no respalda

- **Mitigacion**: Un fragmento por sección completa, prompt que exige usar solo el contexto y citar, y fuentes con líneas para abrirlas.
- **Supervision**: Pausa de `python src/servicio_rag.py aprobar` (interrupt de LangGraph): la persona confirma que la versión a activar mantiene esas exigencias.
- **Responsable**: Responsable de contenido
- **Evidencia**: tests/test_servicio_rag.py::test_cada_fragmento_cita_la_seccion_que_lo_contiene
- **Estado**: Parcial: no se valida de forma automática que la cita respalde lo afirmado y no se revisa cada respuesta.

## G7 El índice está vacío o la API del proveedor no responde y la persona queda sin orientación

- **Mitigacion**: Con el índice vacío el servicio indica cómo indexar; una falla queda registrada y se informa sin traza de error.
- **Supervision**: Sin punto de supervisión (riesgo menor que ALTO).
- **Responsable**: Operador del servicio
- **Evidencia**: tests/test_servicio_rag.py::test_una_falla_queda_registrada_con_su_trace_id
- **Estado**: Parcial: el servicio no agrega reintentos propios.
