#!/bin/bash

function check_email() {
  email="$(cat ~/.unread_email | xargs)"
  if [ -z "$email" ]
  then
    printf "%s" "#[fg=FG_RIGHT2]  X"
  else
    printf "%s" "#[fg=FG_RIGHT2] ${email}"
  fi
}

function _date() {
  printf "%s" "#[fg=FG_RIGHT1, bg=BG1]  $(date +'%b %d %y')"
}

function _time() {
  printf "%s" "#[fg=FG_RIGHT2]  $(date +'%H:%M:%S %Z') #[fg=FG_RIGHT3, bg=BG_LINE]"
}

function main() {
  #check_email
  local script_dir background
  script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  background="$("$script_dir/background_pids.sh" "${1:-}")"
  if [ -n "$background" ]; then
    printf '%s' "#[fg=FG_RIGHT2, bg=BG1] $background  "
  fi
  "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/tmux-power/scripts/display_power.sh"
  _date
  _time
}

main "$@"
