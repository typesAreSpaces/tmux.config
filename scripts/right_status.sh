#!/bin/bash

function check_email() {
  email="$(cat ~/.unread_email | xargs)"
  if [ -z "$email" ]
  then
    printf "%s" "#[fg=colour109]  X"
  else
    printf "%s" "#[fg=colour109] ${email}"
  fi
}

function _date() {
  printf "%s" "#[fg=colour246, bg=colour237]  $(date +'%b %d %y')"
}

function _time() {
  printf "%s" "#[fg=colour109]  $(date +'%H:%M:%S %Z') #[fg=colour248, bg=colour239]"
}

function main() {
  #check_email
  local script_dir background
  script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  background="$("$script_dir/background_pids.sh" "${1:-}")"
  if [ -n "$background" ]; then
    printf '%s' "#[fg=colour109, bg=colour237] $background  "
  fi
  "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/tmux-power/scripts/display_power.sh"
  _date
  _time
}

main "$@"
