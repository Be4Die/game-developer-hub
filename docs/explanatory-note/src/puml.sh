#!/bin/sh
# Рендер PlantUML в SVG и PNG без ограничения ширины 4096 px
exec /usr/bin/java -DPLANTUML_LIMIT_SIZE=12000 -jar /usr/share/java/plantuml/plantuml.jar "$@"
