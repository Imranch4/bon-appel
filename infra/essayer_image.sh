#!/usr/bin/env bash
# Lance la page et le service comme chez l'hébergeur : même réseau, même part de processeur, même mémoire.
# Usage : bash infra/essayer_image.sh NOM_DE_L_IMAGE
set -euo pipefail
image="$1"
limites=(--cpus 0.25 --memory 512m --memory-swap 512m)
trap 'docker logs page; docker logs service; docker rm --force page service > /dev/null' EXIT

debut=$SECONDS
docker run --detach --name page "${limites[@]}" --publish 8501:8501 --publish 8000:8000 \
  --env ADRESSE_SERVICE=http://127.0.0.1:8000 "$image" > /dev/null
docker run --detach --name service "${limites[@]}" --network container:page "$image" \
  python -m uvicorn service:app --app-dir src --host 0.0.0.0 --port 8000 > /dev/null

attendre() { # adresse, 120 secondes au plus, comme chez l'hébergeur
  for _ in $(seq 120); do
    if curl --fail --silent --max-time 2 "$1" > /dev/null; then return; fi
    sleep 1
  done
  echo "Pas de réponse : $1"; return 1
}
attendre http://localhost:8501/_stcore/health
echo "Page prête en $((SECONDS - debut)) s"
attendre http://localhost:8000/sante
echo "Service prêt en $((SECONDS - debut)) s"

test "$(docker exec page id --user)" = 1000 || { echo "La page tourne avec trop de droits"; exit 1; }

# 200 : la liste du matin. 503 : le BOAMP est en panne, ce qui n'est pas la faute de l'image.
reponse=$(curl --silent --output liste.json --write-out "%{http_code} en %{time_total} s" --max-time 120 http://localhost:8000/annonces)
echo "Liste du matin : $reponse"
[[ "$reponse" == 200* || "$reponse" == 503* ]]

# La page entière, avec sa vraie demande au service.
docker exec --interactive page python - <<'PYTHON'
from streamlit.testing.v1 import AppTest
page = AppTest.from_file("app/page.py", default_timeout=120).run()
assert not page.exception, page.exception
print("Page :", [s.value for s in page.subheader] or [e.value for e in page.error])
PYTHON

docker stats --no-stream --format "Mémoire {{.Name}} : {{.MemUsage}}"
# La taille donnée par Docker est celle de l'image compressée, telle que l'hébergeur la télécharge.
echo "Image : $(($(docker image inspect --format '{{.Size}}' "$image") / 1000000)) Mo à télécharger, $(docker exec --user root page du -smx / 2> /dev/null | cut -f1) Mio une fois ouverte"
