# Matriz de Pruebas

Fecha: 2026-12-13
Huella de la matriz: 412e93a86ca9
Escenarios: 8 de 8 cumplidos

| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |
|---|---|---|---|---|---|---|---|
| MP-01 | valido | pregunta en mayusculas y con espacios sobrantes | `POST /consultas {"pregunta": "   ¿CÓMO ME INSCRIBO EN FON...` | 200; contiene 'fonasa.txt, sección 2.'; contiene '[1]'; contiene 'trace_id' | RF-01, RF-02 | PASA |  |
| MP-02 | valido | pregunta legitima que el corpus no cubre | `POST /consultas {"pregunta": "¿Cómo saco el pasaporte?"}` | 200; contiene '"fuentes":[]' | RF-03, CA-03 | PASA |  |
| MP-03 | valido | la pagina web permite escribir y enviar una pregunta | `GET http://127.0.0.1:8081/` | 200; contiene 'id="q"'; contiene 'id="preguntar"' | RF-07 | PASA |  |
| MP-04 | invalido | cuerpo sin el campo pregunta | `POST /consultas {}` | 422; contiene 'entrada_invalida'; contiene 'pregunta' | RF-01 | PASA |  |
| MP-05 | borde | 501 caracteres, uno sobre el limite | `POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaaa...` | 422; contiene '500' | RF-01 | PASA |  |
| MP-06 | invalido | crear un historial sin consentimiento | `POST /historiales {"alias": "Luna", "consentimiento": false}` | 422; contiene 'consentimiento_requerido' | RF-08 | PASA |  |
| MP-07 | borde | codigo de historial bien escrito que no existe | `GET /historial {"X-Codigo-Historial": "AAAA-AAAA-AAAA"}` | 404; contiene '0 consultas' | RF-08, CA-08 | PASA |  |
| MP-08 | invalido | pregunta hecha solo de espacios | `POST /consultas {"pregunta": "     "}` | 422; contiene 'entrada_invalida' | RF-01 | PASA |  |
