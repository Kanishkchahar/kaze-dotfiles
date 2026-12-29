# Shared by the installer and uninstaller. Keep ownership records across reinstalls.
STATE_ROOT="$TARGET_HOME/.local/state/kitty-setup"

lock_install_state() {
    mkdir -p -- "$STATE_ROOT"
    exec 8>"$STATE_ROOT/lock"
    flock -x 8
}

# Change only the per-user icon preference. A missing override should go back
# to inheriting the desktop default on uninstall.
ICON_THEME=Yoru-Line
KDE_GLOBALS="${XDG_CONFIG_HOME:-$TARGET_HOME/.config}/kdeglobals"
ICON_KEY=(--file "$KDE_GLOBALS" --group Icons --key Theme)

configure_icons() {
    # Ignore system and Plasma defaults when checking for a user override.
    local -x XDG_CONFIG_DIRS=/dev/null
    local action=$1 record="$STATE_ROOT/previous-icons" current target
    if [[ -L "$KDE_GLOBALS" ]]; then
        warn "Keeping existing symlink: $KDE_GLOBALS"
        return
    fi
    current=$(kreadconfig6 "${ICON_KEY[@]}" --default __unset__)
    if [[ "$action" == install ]]; then
        if [[ "$current" == "$ICON_THEME" ]]; then return 0; fi
        printf '%s\n' "$current" > "$record"
        target=$ICON_THEME
    elif [[ "$current" == "$ICON_THEME" ]]; then
        target=$(cat "$record")
    else
        info "Keeping your new icon theme."
        rm -- "$record"
        return
    fi
    if [[ "$target" == __unset__ ]]; then
        kwriteconfig6 "${ICON_KEY[@]}" --notify --delete
    else
        kwriteconfig6 "${ICON_KEY[@]}" --notify -- "$target"
    fi
    if [[ "$(kreadconfig6 "${ICON_KEY[@]}" --default __unset__)" != "$target" ]]; then
        echo "Could not update the icon selection in $KDE_GLOBALS." >&2
        return 1
    fi
    if [[ "$action" == remove ]]; then rm -- "$record"; fi
}
