#!/bin/zsh
# Re-run both pilots end to end: match → live floor prices → live furniture (price, removed, page sizes) → pages.
set -e
cd "${0:A:h}/djuro-room-graph" && python3 match.py > match.log && python3 live_finish_prices.py && python3 ../live_pieces.py matches.json && python3 build_page.py && python3 build_client.py
cd ../galaren-graph && python3 match_house.py > house.log && python3 live_floor_prices.py && python3 ../live_pieces.py house-matches.json && python3 build_house_page.py
echo ALL-DONE
