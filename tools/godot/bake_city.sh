#!/bin/bash
# Запечь всех двуногих города для Godot: tools/godot/bake_city.sh fifteen [параллельно=3]
city=$1; par=${2:-3}
cd "$(dirname "$0")/../.."
python3 - "$city" <<'P' | xargs -P "$par" -L 1 bash -c 'id=$0; st=$1; out=godot/actors/'"$city"'/$id.glb; [ -s "$out" ] && exit 0; ~/opt/blender-5.3.0-linux-x64/blender -b --factory-startup -P tools/godot/bake_actor.py -- --model art_source/3d/'"$city"'/$id/rig.glb --out "$out" $st > godot/actors/'"$city"'/$id.log 2>&1; echo "$id $(tail -c 300 godot/actors/'"$city"'/$id.log | grep -c ^OK)"'
import json, os, sys
city = sys.argv[1]
cast = json.load(open(f"data/city_art/{city}.json"))["cast"]
for k, v in cast.items():
    if v.get("rig") == "biped" and os.path.exists(f"art_source/3d/{city}/{k}/rig.glb"):
        b = v.get("body")
        print(k, f"--style={b}" if b in ("old", "woman", "child", "man") else "--style=man")
P
