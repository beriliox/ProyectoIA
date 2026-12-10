# Fuentes del corpus para NotebookLM

Lista de lo que se pasa a NotebookLM (**un cuaderno por tema**) para generar los `.txt` de esta carpeta. Las instrucciones para generarlos están en [instrucciones_notebooklm.md](instrucciones_notebooklm.md).

Las URLs salen de los listados oficiales de chileatiende.gob.cl, ventanillaunicasocial.gob.cl, fonasa.gob.cl y registrosocial.gob.cl, revisados el 2026-12-09. No se usó `fonasa.gob.cl/documentos`: solo trae cuentas públicas de 2011 a 2025, que no orientan a una persona.

**Revisión de vigencia (2026-12-09):** se quitaron el Aporte Previsional Solidario de Vejez y la Pensión Básica Solidaria de Vejez, reemplazados por la PGU, y el Cupón de Gas Licuado, ya terminado. ⚠️ marca las convocatorias cerradas: sirven por sus requisitos, pero el `.txt` debe decir que están cerradas. La revisión buscó avisos de término en las fichas de ChileAtiende; confirma la vigencia al generar cada archivo.

Estado de cada tema: ⬜ por generar · 🟨 generado, por revisar · ✅ cargado en el índice.

| Prioridad | Archivo | Tema | Fuentes | Estado |
|---|---|---|---|---|
| 1 | `rsh.txt` | Registro Social de Hogares | 8 | ⬜ |
| 1 | `fonasa.txt` | Fonasa | 25 | ⬜ |
| 1 | `bonos_familia_infancia.txt` | Bonos para familias e infancia | 13 | ⬜ |
| 1 | `pensiones_adulto_mayor.txt` | Pensiones y personas mayores | 10 | ⬜ |
| 1 | `subsidios_servicios_basicos.txt` | Servicios básicos y hogar | 4 | ⬜ |
| 1 | `vivienda.txt` | Vivienda y subsidios habitacionales | 15 | ⬜ |
| 2 | `empleo_emprendimiento.txt` | Empleo y emprendimiento | 5 | ⬜ |
| 2 | `educacion_becas.txt` | Educación y becas | 6 | ⬜ |
| 2 | `procedimientos_generales.txt` | Devoluciones, cobros y reclamos | 4 | ⬜ |

## `rsh.txt`: Registro Social de Hogares (prioridad 1)

1. [Trámites en línea](https://www.registrosocial.gob.cl/tramites-en-linea)
2. [Cómo realizar tus trámites en línea, paso a paso](https://www.registrosocial.gob.cl/como-realizar-tramites)
3. [Preguntas frecuentes del RSH](https://www.registrosocial.gob.cl/preguntas-frecuentes-web)
4. [Solicitudes de actualización, complemento y rectificación](https://www.registrosocial.gob.cl/tramites-actualizacion-complemento-rectificacion)
5. [PDF · Orientaciones para el cálculo de la Calificación Socioeconómica (25 págs)](https://www.registrosocial.gob.cl/docs/Orientaciones_para_el_calculo_de_la_Calificacion_Socieconomica.pdf)
6. [PDF · Protocolo de ingreso y actualización, Rex 04-2026 (113 págs)](https://www.registrosocial.gob.cl/docs/Rex-04-2026-Aprueba-Protocolo-de-Ingreso-y-Actualizacion-RSH.pdf)
7. [PDF · Orientaciones de actualización, rectificación y complemento 2024 (54 págs)](https://www.registrosocial.gob.cl/docs/Orientaciones_Actualizacion-Rectificacion-Complemento_2024.pdf)
8. [PDF · Documentos válidos para extranjeros con cédula vencida](https://www.registrosocial.gob.cl/docs/Documentos_validos_extranjeros_cedula_vencida.pdf)

## `fonasa.txt`: Fonasa (prioridad 1)

fonasa.gob.cl rechaza a los lectores automáticos (error 403) aunque las páginas abren en el navegador. Si NotebookLM no logra leer una, guárdala como PDF desde el navegador y súbela.

1. [Tramos de Fonasa](https://www.fonasa.gob.cl/tramos/)
2. [Afíliate a Fonasa](https://www.fonasa.gob.cl/afiliacion/)
3. [Todos los trámites](https://www.fonasa.gob.cl/tramites/)
4. [Derechos y protección financiera](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/)
5. [Copago Cero](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/copago-cero)
6. [Ley de Urgencia](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/ley-de-urgencia)
7. [AUGE-GES](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/ges/)
8. [Ley Ricarte Soto](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/ley-ricarte-soto)
9. [Licencias médicas](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/licencias-medicas-y-subsidio-de-incapacidad-laboral-sil/)
10. [Préstamos médicos](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/prestamos-medicos)
11. [Condonación de deudas](https://www.fonasa.gob.cl/derechos-y-proteccion-financiera/condonacion/)
12. [Modalidades de atención](https://www.fonasa.gob.cl/modalidades-de-atencion/)
13. [Bonos PAD](https://www.fonasa.gob.cl/bonos-pad/)
14. [Valor de tu bono en la Modalidad Libre Elección](https://www.fonasa.gob.cl/cotiza-tu-bono/)
15. [Reembolsos de prótesis y órtesis](https://www.fonasa.gob.cl/reembolsos-de-protesis-y-ortesis/)
16. [ChileAtiende · Afiliación a Fonasa](https://www.chileatiende.gob.cl/fichas/9715-afiliacion-a-fonasa)
17. [ChileAtiende · Copago Cero](https://www.chileatiende.gob.cl/fichas/9793-copago-cero-de-fonasa)
18. [ChileAtiende · Plan AUGE-GES](https://www.chileatiende.gob.cl/fichas/2464-plan-auge-ges)
19. [ChileAtiende · Ley de Urgencia](https://www.chileatiende.gob.cl/fichas/2470-atencion-medica-en-unidades-de-urgencia-ley-de-urgencia)
20. [ChileAtiende · Licencia médica](https://www.chileatiende.gob.cl/fichas/53052-licencia-medica-afiliados-a-fonasa)
21. [ChileAtiende · Pago Asociado a un Diagnóstico (PAD)](https://www.chileatiende.gob.cl/fichas/38457-pago-asociado-a-un-diagnostico-pad-de-fonasa)
22. [ChileAtiende · Préstamo de salud](https://www.chileatiende.gob.cl/fichas/4930-prestamo-de-salud-de-fonasa)
23. [ChileAtiende · Condonación de deudas de salud](https://www.chileatiende.gob.cl/fichas/7762-condonaciones-de-deuda-de-atencion-de-salud-y-auge-ges-de-fonasa)
24. [ChileAtiende · Reembolso de prótesis y órtesis](https://www.chileatiende.gob.cl/fichas/85589-solicitar-reembolso-de-protesis-y-ortesis-a-fonasa)
25. [ChileAtiende · Bono de Fonasa](https://www.chileatiende.gob.cl/fichas/119860-bono-de-fonasa)

## `bonos_familia_infancia.txt`: Bonos para familias e infancia (prioridad 1)

1. [Bono $30 mil por hijo](https://www.chileatiende.gob.cl/fichas/144481-bono-30-mil-por-hijo)
2. [Aporte Familiar Permanente (ex Bono Marzo)](https://www.chileatiende.gob.cl/fichas/38913-aporte-familiar-permanente-ex-bono-marzo)
3. [Asignación Familiar](https://www.chileatiende.gob.cl/fichas/25878-asignacion-familiar)
4. [Bono por Hijo](https://www.chileatiende.gob.cl/fichas/5194-bono-por-hijo)
5. [Bono Logro Escolar](https://www.chileatiende.gob.cl/fichas/20063-bono-logro-escolar)
6. [Bono por Control de Niño Sano](https://www.chileatiende.gob.cl/fichas/20073-bono-por-control-nino-sano)
7. [Bono por Deber de Asistencia Escolar](https://www.chileatiende.gob.cl/fichas/32613-bono-por-deber-asistencia-escolar)
8. [Entrega de ajuar para recién nacidos](https://www.chileatiende.gob.cl/fichas/39862-entrega-de-ajuar-para-recien-nacidos)
9. [Programa Crece](https://www.chileatiende.gob.cl/fichas/45260-programa-crece)
10. [Bono de Protección](https://www.chileatiende.gob.cl/fichas/66829-bono-de-proteccion)
11. [Subsidio de Discapacidad para menores de 18 años](https://www.chileatiende.gob.cl/fichas/43187-subsidio-de-discapacidad-para-menores-de-18-anos)
12. [Ventanilla Única · Subsidio Familiar (SUF)](https://www.ventanillaunicasocial.gob.cl/ficha/97/subsidio-familiar)
13. [Ventanilla Única · Subsidio Maternal](https://www.ventanillaunicasocial.gob.cl/ficha/509/subsidio-maternal)

## `pensiones_adulto_mayor.txt`: Pensiones y personas mayores (prioridad 1)

1. [Pensión Garantizada Universal (PGU)](https://www.chileatiende.gob.cl/fichas/102077-pension-garantizada-universal-pgu)
2. [Aumento de la PGU](https://www.chileatiende.gob.cl/fichas/130457-aumento-de-la-pension-garantizada-universal-pgu)
3. [Beneficio por Años Cotizados (BAC)](https://www.chileatiende.gob.cl/fichas/130450-beneficio-por-anos-cotizados-bac)
4. [Compensación por diferencias de expectativa de vida (mujeres)](https://www.chileatiende.gob.cl/fichas/130452-compensacion-por-diferencias-de-expectativa-de-vida-cve-para-las-mujeres)
5. [Bono de Invierno](https://www.chileatiende.gob.cl/fichas/39484-bono-de-invierno)
6. [Bono Bodas de Oro](https://www.chileatiende.gob.cl/fichas/5369-bono-bodas-de-oro)
7. [Aguinaldo de Fiestas Patrias (pensionados IPS)](https://www.chileatiende.gob.cl/fichas/26553-aguinaldo-de-fiestas-patrias-para-personas-pensionadas-del-ips)
8. [Aguinaldo de Navidad (pensionados IPS)](https://www.chileatiende.gob.cl/fichas/30171-aguinaldo-de-navidad-para-personas-pensionadas-del-ips)
9. [Cuota Mortuoria para beneficiarios de PGU](https://www.chileatiende.gob.cl/fichas/103654-cuota-mortuoria-para-personas-beneficiarias-de-pgu)
10. [Rebaja de contribuciones para personas mayores](https://www.chileatiende.gob.cl/fichas/138168-rebaja-del-pago-de-contribuciones-para-personas-mayores)

## `subsidios_servicios_basicos.txt`: Servicios básicos y hogar (prioridad 1)

1. [Subsidio Eléctrico](https://www.chileatiende.gob.cl/fichas/124375-subsidio-electrico)
2. [Subsidio de agua potable y alcantarillado](https://www.chileatiende.gob.cl/fichas/51314-subsidio-al-pago-del-consumo-de-agua-potable-y-servicio-de-alcantarillado)
3. [Bolsillo Familiar Electrónico](https://www.chileatiende.gob.cl/fichas/115303-bolsillo-familiar-electronico)
4. [Bolsillo Electrónico de Emergencia](https://www.chileatiende.gob.cl/fichas/119165-bolsillo-electronico-de-emergencia)

## `vivienda.txt`: Vivienda y subsidios habitacionales (prioridad 1)

1. [DS1 tramo 1: comprar vivienda de hasta 1.100 UF](https://www.chileatiende.gob.cl/fichas/19094-ds-1-tramo-1-subsidio-habitacional-para-comprar-una-vivienda-de-hasta-1-100-uf) ⚠️ postulación cerrada el 27-11-2026
2. [DS1 tramo 2: comprar vivienda de hasta 1.600 UF](https://www.chileatiende.gob.cl/fichas/5172-ds-1-tramo-2-subsidio-habitacional-para-comprar-una-vivienda-de-hasta-1-600-uf) ⚠️ postulación cerrada el 27-11-2026
3. [DS1 tramo 3: comprar vivienda de hasta 2.200 UF](https://www.chileatiende.gob.cl/fichas/5436-ds-1-tramo-3-subsidio-habitacional-para-comprar-una-vivienda-de-hasta-2-200-uf) ⚠️ postulación cerrada el 27-11-2026
4. [DS1: nuevo tramo 4.000](https://www.chileatiende.gob.cl/fichas/147994-ds-1-nuevo-tramo-4-000) ⚠️ postulación cerrada el 27-11-2026
5. [DS49: comprar vivienda de hasta 950 UF](https://www.chileatiende.gob.cl/fichas/37960-subsidio-para-comprar-una-vivienda-de-hasta-950-uf-llamado-individual-ds-n-49)
6. [DS49: construir una vivienda](https://www.chileatiende.gob.cl/fichas/82745-subsidio-para-construir-una-vivienda-llamado-individual-ds-n-49)
7. [Subsidio de Arriendo](https://www.chileatiende.gob.cl/fichas/29888-subsidio-de-arriendo-de-vivienda) ⚠️ postulación cerrada el 07-08-2026
8. [Subsidio de Arriendo para personas mayores o con discapacidad](https://www.chileatiende.gob.cl/fichas/53223-subsidio-de-arriendo-de-vivienda-llamado-especial-para-personas-mayores-o-con-discapacidad) ⚠️ postulación cerrada el 08-10-2026
9. [Subsidio de Leasing Habitacional](https://www.chileatiende.gob.cl/fichas/5176-subsidio-de-leasing-habitacional)
10. [Mejoramiento de vivienda: mejoramiento y ampliación](https://www.chileatiende.gob.cl/fichas/5180-programa-de-mejoramiento-de-viviendas-y-varrios-proyectos-para-la-vivienda-mejoramiento-y-ampliacion)
11. [Mejoramiento de barrios: equipamiento comunitario](https://www.chileatiende.gob.cl/fichas/5183-programa-de-mejoramiento-de-viviendas-y-barrios-proyectos-para-equipamiento-comunitario)
12. [Mejoramiento: eficiencia energética e hídrica](https://www.chileatiende.gob.cl/fichas/98312-programa-de-mejoramiento-de-viviendas-y-barrios-proyectos-eficiencia-energetica-e-hidrica-para-la-vivienda)
13. [Tarjeta Banco de Materiales](https://www.chileatiende.gob.cl/fichas/146973-tarjeta-banco-de-materiales-para-casas-y-departamentos)
14. [Protección al pago del dividendo](https://www.chileatiende.gob.cl/fichas/40406-proteccion-al-pago-del-dividendo)
15. [Vivienda Primero](https://www.chileatiende.gob.cl/fichas/101656-vivienda-primero)

## `empleo_emprendimiento.txt`: Empleo y emprendimiento (prioridad 2)

1. [Subsidio al Empleo Joven (SEJ)](https://www.chileatiende.gob.cl/fichas/5100-pago-anual-subsidio-al-empleo-joven-sej)
2. [Bono al Trabajo de la Mujer (BTM)](https://www.chileatiende.gob.cl/fichas/12725-pago-anual-bono-al-trabajo-de-la-mujer-btm)
3. [Bono por Formalización del Trabajo](https://www.chileatiende.gob.cl/fichas/43868-bono-por-formalizacion-del-trabajo)
4. [Capital Semilla Emprende](https://www.chileatiende.gob.cl/fichas/20608-capital-semilla-emprende) ⚠️ última postulación cerrada el 26-04-2023
5. [Ventanilla Única · Subsidio Unificado al Empleo (SUE)](https://www.ventanillaunicasocial.gob.cl/ficha/640/subsidio-unificado-al-empleo-sue)

## `educacion_becas.txt`: Educación y becas (prioridad 2)

1. [Hogares Junaeb](https://www.chileatiende.gob.cl/fichas/4604-hogares-junaeb-hj)
2. [Ventanilla Única · Beca Nuevo Milenio](https://www.ventanillaunicasocial.gob.cl/ficha/257/beca-nuevo-milenio)
3. [Ventanilla Única · Beca de Mantención para la Educación Superior](https://www.ventanillaunicasocial.gob.cl/ficha/111/beca-mantencion-educacion-superior)
4. [Ventanilla Única · Beca de Alimentación para la Educación Superior](https://www.ventanillaunicasocial.gob.cl/ficha/108/beca-alimentacion-educacion-superior)
5. [Ventanilla Única · Beca Presidente de la República](https://www.ventanillaunicasocial.gob.cl/ficha/118/beca-presidente-republica)
6. [Ventanilla Única · Bono de Graduación de Cuarto Medio](https://www.ventanillaunicasocial.gob.cl/ficha/322/bono-graduacion-cuarto-medio)

## `procedimientos_generales.txt`: Devoluciones, cobros y reclamos (prioridad 2)

1. [Devolución de bonos y beneficios del Estado](https://www.chileatiende.gob.cl/fichas/83678-devolucion-de-bonos-y-beneficios-del-estado)
2. [Pagos por cobrar del IPS](https://www.chileatiende.gob.cl/fichas/114831-pagos-por-cobrar-del-instituto-de-prevision-social-ips)
3. [Reclamo contra Fonasa o Isapres](https://www.chileatiende.gob.cl/fichas/11535-reclamo-contra-fonasa-o-isapres)
4. [Salud Responde](https://www.chileatiende.gob.cl/fichas/2467-salud-responde)
