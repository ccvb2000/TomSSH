#!/bin/bash
# À lancer SUR UN MAC, dans le dossier qui contient tomssh.py
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install paramiko pyte pyserial certifi pyinstaller pillow

# icône tirée du logo intégré au script
python3 -c "import base64, tomssh as t; open('logo.png','wb').write(base64.b64decode(t.LOGO_PNG))"

pyinstaller --noconfirm --clean --windowed --name TomSSH --icon logo.png \
  --osx-bundle-identifier io.github.ccvb2000.tomssh tomssh.py

# image disque à distribuer
rm -rf dmg && mkdir dmg
cp -R dist/TomSSH.app dmg/
ln -s /Applications dmg/Applications
hdiutil create -volname TomSSH -srcfolder dmg -ov -format UDZO "TomSSH-mac-$(uname -m).dmg"
echo "Terminé."
