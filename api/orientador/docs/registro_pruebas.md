# Registro de pruebas de la API

- Fecha: 2026-12-01
- Servicio probado: http://127.0.0.1:8072 (cliente HTTP: httpx2)
- Resultado: 15 de 15 casos cumplidos

| Caso | Descripcion | Peticion | Esperado | Obtenido | Resultado |
|---|---|---|---:|---:|---|
| V-01 | CA-01 y CA-02: consulta sobre la PGU con su pagina oficial | POST /consultas {"pregunta": "¿Qué edad y residencia exige la PGU?"} | 200 | 200 | PASA |
| V-02 | CA-03: la informacion cargada no cubre el pasaporte | POST /consultas {"pregunta": "¿Cómo saco el pasaporte?"} | 200 | 200 | PASA |
| V-03 | CA-04: ante un derecho, dice donde confirmarlo | POST /consultas {"pregunta": "¿Tengo derecho al Subsidio Único Familiar?"} | 200 | 200 | PASA |
| V-04 | Servicio disponible | GET /salud | 200 | 200 | PASA |
| V-05 | CA-02: la seccion citada como fuente se puede leer | GET /secciones/sec_12 | 200 | 200 | PASA |
| I-01 | Falta la pregunta | POST /consultas {} | 422 | 422 | PASA |
| I-02 | Pregunta vacia | POST /consultas {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | Pregunta con solo espacios | POST /consultas {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | Pregunta de 600 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | Pregunta numerica | POST /consultas {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | JSON incompleto | POST /consultas {"pregunta": | 422 | 422 | PASA |
| I-07 | Codigo de seccion mal formado | GET /secciones/ABC | 422 | 422 | PASA |
| I-08 | Seccion bien formada que no existe | GET /secciones/sec_99 | 404 | 404 | PASA |
| I-09 | Metodo no permitido | GET /consultas | 405 | 405 | PASA |
| I-10 | Ruta inexistente | GET /ruta-inexistente | 404 | 404 | PASA |
