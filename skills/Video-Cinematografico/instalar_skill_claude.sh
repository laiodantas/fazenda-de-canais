#!/usr/bin/env bash
# Registra a skill no Claude Code do seu usuário (para usar de qualquer pasta).
KIT="$(pwd)"
DEST="$HOME/.claude/skills/video-cinematografico"
mkdir -p "$DEST"
cp .claude/skills/video-cinematografico/SKILL.md "$DEST/"
echo "$KIT" > "$DEST/kit_path.txt"
echo "Skill instalada em $DEST (aponta para o kit em $KIT). Reabra o Claude Code."
