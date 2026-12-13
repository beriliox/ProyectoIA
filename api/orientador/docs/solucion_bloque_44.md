# Bloque 44: README técnico

## En simple

Un README que otra persona pueda seguir sin pedir ayuda, comprobado de dos formas: un verificador (que no mienta) y una prueba en una copia limpia (que funcione).

## Archivos

| Archivo | Qué hace |
|---|---|
| `README.md` | Reescrito en orden de uso: qué es, instalar, configurar, arrancar, comprobar, probar, decisiones, limitaciones, estructura y problemas |
| `docs/guia_tecnica.md` | El detalle que antes estaba en el README |
| `docs/diario_de_friccion.md` | Dónde hubo que detenerse o adivinar |
| `contar_friccion.py` | Cuenta las fricciones y comprueba que el README cubra cada sección |
| `verificar_readme.py` | README-1 a README-8 |
| `probar_en_frio.py` | Clona, instala, prueba y arranca siguiendo el README |
| `tests/test_readme.py` | Pruebas del verificador |

## Cómo ejecutarlo

Desde `api/orientador/`, con todo guardado en git (la prueba en frío solo ve lo confirmado):

```bash
python verificar_readme.py
python contar_friccion.py --readme README.md
python probar_en_frio.py
```

La prueba en frío necesita el puerto 8000 libre, internet y cerca de 1 GB libre en disco.

## Adaptaciones respecto de la guía

- El proyecto está en `api/orientador/`, usa `compose.yml` y los puertos 8001, 8081 y 5433.
- La consulta de la prueba en frío es `GET /secciones/sec_12`, que no necesita clave ni índice.
- El diario recoge fricciones de este proyecto, no de un proyecto ajeno de ejemplo.

## Lo que no comprueba

No ejecuta Docker ni llama al modelo, y no sabe si el texto se entiende. Eso lo prueba otra persona (Bloque 45).

## Entrega

La ruta del repositorio y la salida de los tres comandos.
