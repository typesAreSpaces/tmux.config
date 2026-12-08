#!/bin/bash

# Pass the status client's session explicitly; a server may have several clients.
session_id="${1:-}"
[ -n "$session_id" ] || exit 0
pane_pids="$(tmux list-panes -s -t "$session_id" -F '#{pane_pid}' 2>/dev/null)" || exit 0
[ -n "$pane_pids" ] || exit 0
processes="$(ps -axo pid=,ppid=,pgid=,tpgid=,stat= 2>/dev/null)" || exit 0

printf '%s\n' "$processes" | awk -v roots="${pane_pids//$'\n'/ }" '
    BEGIN {
        n = split(roots, panes, /[[:space:]]+/)
        for (i = 1; i <= n; i++) root[panes[i]] = 1
    }
    NF == 5 {
        pid = $1
        parent[pid] = $2
        group[pid] = $3
        foreground[pid] = $4
        state[pid] = $5
        order[++size] = pid
    }
    END {
        # ps ordering varies by platform; sort numerically for stable output.
        for (i = 2; i <= size; i++) {
            pid = order[i]
            j = i - 1
            while (j > 0 && order[j] + 0 > pid + 0) {
                order[j + 1] = order[j]
                j--
            }
            order[j + 1] = pid
        }
        # Processes waiting on a foreground child (e.g. a nested shell) sit
        # outside the foreground group but are not background jobs.
        for (pid in parent) {
            if (foreground[pid] <= 0 || group[pid] != foreground[pid]) continue
            ancestor = parent[pid]
            steps = 0
            while (ancestor > 1 && !(ancestor in root) && !(ancestor in waiting) &&
                   ancestor in parent && steps++ < size) {
                waiting[ancestor] = 1
                ancestor = parent[ancestor]
            }
        }
        for (i = 1; i <= size; i++) {
            pid = order[i]
            # Ignore pane shells, foreground jobs and their waiting ancestors,
            # stopped jobs and zombies. Only the first stat character is the
            # state; later letters are flags (macOS uses X for "traced").
            if (pid in root || pid in waiting || foreground[pid] <= 0 ||
                group[pid] == foreground[pid] ||
                substr(state[pid], 1, 1) ~ /[TZtX]/)
                continue
            ancestor = parent[pid]
            steps = 0
            while (ancestor > 1 && !(ancestor in root) &&
                   ancestor in parent && steps++ < size)
                ancestor = parent[ancestor]
            if (!(ancestor in root)) continue
            count++
            if (count <= 3) pids = pids (count == 1 ? "" : ",") pid
        }
        if (count) printf "BG %s%s", pids, (count > 3 ? " +" (count - 3) : "")
    }
'
