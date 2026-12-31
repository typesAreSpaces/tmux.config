# tmux.config

Personal tmux configuration and status scripts for macOS.

## Setup

Clone into `~/.config/tmux` and initialize the bundled plugins:

```sh
git submodule update --init --recursive
```

The submodule remotes use SSH, so cloning them requires GitHub SSH access.
The configuration expects tmux, `/bin/zsh`, `pbcopy`, and
`reattach-to-user-namespace`. Install a Nerd Font for the status icons and
ensure the `tmux-256color` terminfo entry is available. The battery indicator
uses macOS `pmset` and displays nothing on other operating systems or machines
without an internal battery.

## Themes

With tmux running, choose a theme:

```sh
~/.config/tmux/scripts/tmuxThemePicker.sh gruvbox
```

Available themes: `gruvbox`, `nord`, `tokyo`, and `doomone`.
The picker uses Bash and standard `sed`; GNU `gsed` is not required. It resolves
the repository relative to its own location and supports paths with spaces.

Edit `tmux.meta.conf` and `scripts/right_status_meta.sh` for persistent settings.
The picker renders these templates into `tmux.conf` and `scripts/right_status.sh`,
then reloads tmux. Changes made only to generated files are replaced on the next
theme selection. Invalid theme names and rendering failures leave active files
unchanged. A reload failure returns a nonzero status; the generated files remain
available for inspection.

## Background processes

The right status line shows background process IDs from all panes in the current
tmux session, for example `BG 1234,5678`. It refreshes every second and disappears
when no background processes remain. Up to three PIDs are shown, followed by
`+N` for additional processes. The status area allows up to 90 characters.

Detection uses process ancestry and terminal foreground process groups; it
excludes pane shells, foreground processes, stopped jobs, and zombies. This
includes sleeping background jobs such as `sleep 60 &` and background child
processes. Fully detached or reparented daemons cannot be reliably attributed
to their original pane and are omitted. Reload with prefix + `R` after changes.

## Marked pane

When a pane is marked (prefix + `m`, or "Mark" in the right-click menus), its
window shows a bookmark icon in the status bar, and the window switches to heavy
pane borders with a `MARKED` label above the marked pane. The label also
appears in single-pane windows. `scripts/mark_border.sh` applies this from the
status line, because tmux has no hook for marking a pane, so the borders
update within a second. Marking matters because commands such as
`swap-window`, `swap-pane` and `join-pane` act on the marked pane when no
source is given.

## Checks

```sh
python3 -m unittest discover -s tests -v
shellcheck --severity=warning scripts/*.sh
```

Tests require Python 3 and Bash. They use temporary directories and a stub tmux
command, so they do not connect to your running tmux server. Coverage includes
theme rendering, failure handling, exact process/pane matching, backup retention,
and paths containing spaces. CI also runs ShellCheck on the top-level scripts.

The `tmux-power` and `tmux-resurrect` directories are Git submodules. Changes
inside them need their own commits before the parent repository can record
updated submodule revisions.
