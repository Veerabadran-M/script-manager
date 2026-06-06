#!/usr/bin/env bash

set -e

INSTALL_DIR="$HOME/.local/share/script-manager"
BIN_DIR="$HOME/.local/bin"

echo "Installing Script Manager..."

mkdir -p "$INSTALL_DIR"
mkdir -p "$BIN_DIR"

cp *.py "$INSTALL_DIR"/

python3 -m pip install --user rich

cat > "$BIN_DIR/sm" <<EOF
#!/usr/bin/env bash
python3 "$INSTALL_DIR/main.py" "\$@"
EOF

chmod +x "$BIN_DIR/sm"

echo
echo "Installed successfully."
echo "Run:"
echo "  sm list"