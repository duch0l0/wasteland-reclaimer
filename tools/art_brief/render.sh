# render.sh <docx> <outdir> : pdf -> jpg pages -> contact sheets
set -e
R=$HOME/brief_render; mkdir -p $R "$2"
libreoffice --headless --convert-to pdf "$1" --outdir $R >/dev/null 2>&1
PDF=$(ls $R/*.pdf | head -1); pdfinfo "$PDF" | grep Pages
pdftoppm -jpeg -r 60 "$PDF" "$2/pg"; rm "$PDF"; rmdir $R
cd "$2" && SDL_VIDEODRIVER=dummy /home/duch/dev/wasteland_reclaimer/game_project/.venv/bin/python -c "
import pygame,glob
fs=sorted(glob.glob('pg-*.jpg'))
for k in range(0,len(fs),14):
  im=[pygame.image.load(f) for f in fs[k:k+14]]; w,h=im[0].get_size(); w2,h2=w//2,h//2
  s=pygame.Surface((w2*7,h2*2)); s.fill((80,80,80))
  for i,m in enumerate(im): s.blit(pygame.transform.smoothscale(m,(w2,h2)),((i%7)*w2,(i//7)*h2))
  pygame.image.save(s,f'sheet{k//14}.png'); print('sheet',k//14)
" 2>/dev/null | grep sheet
