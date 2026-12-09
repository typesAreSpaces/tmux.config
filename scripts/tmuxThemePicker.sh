#!/bin/bash

set -euo pipefail

# Theme colors are read indirectly via ${!name} in render_colors().
# shellcheck disable=SC2034
gruvboxTheme(){
  BG1="colour237"
  FG1="colour223"
  FG_LEFT="colour7"
  BG_LEFT="colour241"
  ALERT="colour45"
  FG_RIGHT1="colour246"
  FG_RIGHT2="colour109"
  FG_RIGHT3="colour248"
  BG_LINE="colour239"
  FG_CURRENT="colour214"
  FG_ACTIVITY="colour167"
  FG_BELL="colour235"
}

# shellcheck disable=SC2034
nordTheme(){
  BG1="brightblack"
  FG1="black"
  FG_LEFT="brightcyan"
  BG_LEFT="blue"
  ALERT="colour45"
  FG_RIGHT1="brightwhite"
  FG_RIGHT2="brightwhite"
  FG_RIGHT3="brightwhite"
  BG_LINE="blue"
  FG_CURRENT="cyan"
  FG_ACTIVITY="colour167"
  FG_BELL="colour235"
}

# shellcheck disable=SC2034
tokyoTheme(){
  BG1="#1F2335"
  FG1="brightwhite"
  FG_LEFT="black"
  BG_LEFT="green"
  ALERT="blue"
  FG_RIGHT1="brightwhite"
  FG_RIGHT2="brightblue"
  FG_RIGHT3="brightwhite"
  BG_LINE="#1F2335"
  FG_CURRENT="brightwhite"
  FG_ACTIVITY="colour167"
  FG_BELL="colour235"
}

# shellcheck disable=SC2034
doomOneTheme(){
  BG1="#282c34"
  FG1="white"
  FG_LEFT="#1b2229"
  BG_LEFT="#bbc2cf"
  ALERT="#ff6c6b"
  FG_RIGHT1="#bbc2cf"
  FG_RIGHT2="#51afef"
  FG_RIGHT3="#bbc2cf"
  BG_LINE="#424858"
  FG_CURRENT="#51afef"
  FG_ACTIVITY="#9f97dd"
  FG_BELL="white"
}

render_colors() {
  local template="$1" output="$2" name
  local -a substitutions=()
  for name in BG1 FG1 FG_LEFT BG_LEFT ALERT FG_RIGHT1 FG_RIGHT2 FG_RIGHT3 BG_LINE FG_CURRENT FG_ACTIVITY FG_BELL; do
    substitutions+=( -e "s/$name/${!name}/g" )
  done
  sed "${substitutions[@]}" "$template" > "$output"
}

setTheme() {
  local tmux_path
  config_tmp=""
  status_tmp=""
  tmux_path="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
  command -v sed >/dev/null || { echo "sed is required" >&2; return 1; }
  command -v tmux >/dev/null || { echo "tmux is required" >&2; return 1; }

  config_tmp="$(mktemp "$tmux_path/.tmux.conf.XXXXXX")"
  trap 'rm -f -- "$config_tmp" "${status_tmp:-}"' EXIT
  status_tmp="$(mktemp "$tmux_path/scripts/.right_status.sh.XXXXXX")"
  # Preserve template permissions while rendering both files before installation.
  cp -p -- "$tmux_path/tmux.meta.conf" "$config_tmp"
  cp -p -- "$tmux_path/scripts/right_status_meta.sh" "$status_tmp"
  render_colors "$tmux_path/tmux.meta.conf" "$config_tmp"
  render_colors "$tmux_path/scripts/right_status_meta.sh" "$status_tmp"
  bash -n "$status_tmp"
  mv -f -- "$config_tmp" "$tmux_path/tmux.conf"
  mv -f -- "$status_tmp" "$tmux_path/scripts/right_status.sh"
  trap - EXIT
  tmux source-file "$tmux_path/tmux.conf"
}

case "${1:-}" in
  "gruvbox")
    gruvboxTheme
    ;;
  "nord")
    nordTheme
    ;;
  "tokyo")
    tokyoTheme
    ;;
  "doomone")
    doomOneTheme
    ;;
  *)
    echo "Usage: ${0##*/} {gruvbox|nord|tokyo|doomone}" >&2
    exit 2
    ;;
esac

setTheme
