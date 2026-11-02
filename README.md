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
