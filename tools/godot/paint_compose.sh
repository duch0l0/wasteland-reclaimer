#!/bin/bash
# Склейка слоёв нарисованной сцены — чтобы фасад, интерьер и «голый» пол совпадали везде, кроме самого дома.
#   tools/godot/paint_compose.sh <имя> <фасад_сырой.jpg|png>
# Мастер — интерьерная картина (int в godot/painted/<имя>.json): двор, тени и вещи берутся с неё.
# С сырого фасада берётся только дом (стены, крыша, навесы + 12 px вверх и вбок под нарисованные свесы),
# без вещей перед ним. Пишет <ext> и мягкую маску <mask> для игры.
# Порядок для нового дома: обстановка в prop_models.json → каркасы (shot.sh … --cutall / --bare) →
# мастер = правка каркаса int → сверка tools/godot/paint_check.py, лишнее с картины — в dress по px2map.py →
# bare = правка мастера «снять стены» → фасад = правка каркаса ext → этот скрипт.
set -e
cd "$(dirname "$0")/../.."
N=$1
RAW=$(realpath "$2")
J=godot/painted/$N.json
P=godot/painted
read -r AT ZOOM SIGN INT EXT MASK SW SH < <(python3 -c "
import json; j=json.load(open('$J', encoding='utf-8')); s=j.get('size', [1600, 900])
print(f\"{j['at'][0]},{j['at'][1]}\", j['zoom'], j['house'], j['int'], j['ext'], j['mask'], s[0], s[1])")
SZ=(--shotsize=${SW}x${SH})
T=$(mktemp -d)
tools/godot/shot.sh "$T/house.png" "$AT" "$ZOOM" --noactors --maskshot="$SIGN" --hardmask --maskhouse "${SZ[@]}"
tools/godot/shot.sh "$T/props.png" "$AT" "$ZOOM" --noactors --maskshot="$SIGN" --hardmask --maskprops "${SZ[@]}"
tools/godot/shot.sh "$T/soft.png" "$AT" "$ZOOM" --noactors --maskshot="$SIGN" "${SZ[@]}"
# белое растёт вверх и вбок, не вниз; UP=<px> — запас вверх, если в мастере дальние стены нарисованы выше каркаса
D=$(printf 'dilation=coordinates=248,%.0s' $(seq ${UP:-12})); D=${D%,}
ffmpeg -loglevel error -y -i "$T/house.png" -i "$T/props.png" -filter_complex \
  "[0]format=gray,$D[h];[1]format=gray,dilation,dilation,negate[p];[h][p]blend=all_mode=multiply,gblur=sigma=1.5[m]" \
  -map "[m]" "$T/ext_mask.png"
ffmpeg -loglevel error -y -i "$P/$INT" -i "$RAW" -i "$T/ext_mask.png" -filter_complex \
  "[0]scale=${SW}:${SH},format=rgb24[a];[1]scale=${SW}:${SH},format=rgb24[b];[2]format=gray[m];[b][m]alphamerge[o];[a][o]overlay=0:0,format=rgb24" \
  -q:v 2 "$P/$EXT"
cp "$T/soft.png" "$P/$MASK"
echo "готово: $P/$EXT, $P/$MASK (маски в $T)"
