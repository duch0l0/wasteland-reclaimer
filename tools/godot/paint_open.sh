#!/bin/bash
# Заплатка «открыто» для контейнера нарисованной сцены (сундук, шкаф, ящик с крышкой).
#   tools/godot/paint_open.sh <сцена> <id> <вырез_исходный.png> <вырез_правленый.png> <cx,cy> <x0,y0,w,h>
# вырез_исходный — кусок мастер-картины (int) с левым верхним углом cx,cy (пиксели кадра 1600×900);
# вырез_правленый — его правка нейросетью «открой …», уменьшенная до того же размера;
# x0,y0,w,h — рамка предмета в пикселях кадра (с запасом под откинутую крышку).
# Пишет godot/painted/<сцена>_open/<id>.png: RGBA, прозрачна везде, где правка не отличается от исходника.
# В <сцена>.json контейнеру: "open": "<сцена>_open/<id>.png", "patch": [x0, y0].
set -e
cd "$(dirname "$0")/../.."
N=$1; ID=$2; A=$(realpath "$3"); B=$(realpath "$4")
IFS=, read -r CX CY <<< "$5"; IFS=, read -r X0 Y0 W H <<< "$6"
OUT=godot/painted/${N}_open; mkdir -p "$OUT"
X=$((X0 - CX)); Y=$((Y0 - CY))
D=$(printf 'dilation,%.0s' $(seq 5)); E=$(printf 'erosion,%.0s' $(seq 2))
ffmpeg -loglevel error -y -i "$A" -i "$B" -filter_complex \
  "[0]format=rgb24,crop=$W:$H:$X:$Y[a];[1]format=rgb24,crop=$W:$H:$X:$Y,split[b][rgb];\
   [a][b]blend=all_mode=difference,format=gray,lut=y='if(gt(val,26),255,0)',${D}${E}\
   drawbox=x=0:y=0:w=iw:h=ih:color=black:t=3,gblur=sigma=2.5[al];[rgb][al]alphamerge" \
  "$OUT/$ID.png"
echo "$OUT/$ID.png  patch [$X0, $Y0]"
