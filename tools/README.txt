Regenerate the SVGs after editing text/colours in build_assets.py:

  pip install fonttools
  # put these four OFL fonts (github.com/google/fonts) in ./fonts :
  #   BebasNeue-Regular.ttf CourierPrime-Regular.ttf CourierPrime-Bold.ttf CormorantGaramond-Italic[wght].ttf
  FONT_DIR=./fonts python3 tools/build_assets.py
