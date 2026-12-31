#!/usr/bin/env bash
# Highlight the window that holds tmux's marked pane: heavy pane borders and a
# "MARKED" label on top of the marked pane, so the mark is visible even in a
# single-pane window. Called from status-left every status-interval (tmux has
# no hook for marking a pane); prints nothing.

set -u

tmux_cmd="${TMUX_BIN:-tmux}"

# One call: the marked pane's window (if any) and the window highlighted last
state=$("$tmux_cmd" list-panes -a \
  -F '#{?pane_marked,#{window_id},-} #{?@mark_border_window,#{@mark_border_window},-}' \
  2>/dev/null) || exit 0
marked_window=$(printf '%s\n' "$state" | awk '$1 != "-" { print $1; exit }')
previous=$(printf '%s\n' "$state" | awk '$2 != "-" { print $2; exit }')

[ "$marked_window" = "$previous" ] && exit 0

# Undo the highlight on windows that no longer hold the mark
"$tmux_cmd" list-windows -a -F '#{window_id} #{@mark_border}' 2>/dev/null |
  awk '$2 == 1 { print $1 }' | sort -u |
  while read -r window; do
    [ "$window" = "$marked_window" ] && continue
    "$tmux_cmd" set-option -wu -t "$window" pane-border-lines \; \
      set-option -wu -t "$window" pane-border-status \; \
      set-option -wu -t "$window" pane-border-format \; \
      set-option -wu -t "$window" @mark_border
  done

if [ -z "$marked_window" ]; then
  "$tmux_cmd" set-option -gu @mark_border_window
  exit 0
fi

"$tmux_cmd" set-option -w -t "$marked_window" pane-border-lines heavy \; \
  set-option -w -t "$marked_window" pane-border-status top \; \
  set-option -w -t "$marked_window" pane-border-format \
    '#{?pane_marked,#[reverse#,bold] MARKED #[default],}' \; \
  set-option -w -t "$marked_window" @mark_border 1 \; \
  set-option -g @mark_border_window "$marked_window"
