# ArgosRastreador

Argos Rastreador es una herramienta de análisis de eventos basada en expresiones regulares (RegEx) con una interfaz de terminal (TUI).

Permite explorar, filtrar y enriquecer registros de logs de manera interactiva, incluyendo geolocalización de IPs y sistema de notas.

---

## Base de datos GeoIP

ArgosRastreador utiliza la base de datos GeoLite2 de MaxMind.

Puedes descargarla desde:
https://www.maxmind.com

## Uso básico

Para ejecutar `argosr`, necesitas especificar el archivo de logs y la base de datos de geolocalización IP:

```bash
argosr ~/apache_log_example ~/.argos/GeoLite2-City.mmdb
```

---

## Uso con notas

Puedes cargar notas asociadas a un análisis en curso:

```bash
argosr ~/apache_log_example ~/.argos/GeoLite2-City.mmdb --note ~/.argos/rastreador/DDMMYYYY.md
```

Las notas se guardan en:

```
~/.argos/rastreador/
```

en formato Markdown.

---

## Características

- Filtrado dinámico de eventos
- Filtrado basado en expresiones regulares (RegEx)
- Geolocalización de IPs usando GeoLite2 (Opcional)
- Sistema de notas integrado por sesión
- Exportación de notas en formato Markdown
- Interfaz TUI moderna

---

## Acerca del proyecto

ArgosRastreador es una subrama del conjunto de herramientas del proyecto Argos.

El objetivo del proyecto es desarrollar herramientas de código libre enfocadas en ciberseguridad, con un enfoque moderno, ligero y adaptable.

Estas herramientas están diseñadas para ayudar a profesionales de seguridad informática en tareas de análisis de logs y monitoreo de eventos.

La intención es contribuir con herramientas útiles para entornos de defensa en red, donde la rapidez y flexibilidad son críticas debido al crecimiento constante de amenazas.

---