#!/usr/bin/env bash
# Deja la rama «datos» en la carpeta datos/. Solo la crea si de verdad no existe:
# si GitHub no responde, se para, para no publicar una web vacía.
set -euo pipefail
codigo=0
git ls-remote --exit-code --heads origin datos >/dev/null || codigo=$?
case $codigo in
  0) git fetch --depth 1 origin datos && git worktree add -B datos datos FETCH_HEAD ;;
  2) git worktree add --orphan -b datos datos ;;
  *) echo "No se puede leer la rama de datos (código $codigo)"; exit 1 ;;
esac
