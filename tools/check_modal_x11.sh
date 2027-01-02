#!/usr/bin/env bash
# Exercise window-manager input only inside a fresh, authenticated Xvfb.
set -euo pipefail
if (( $# )); then
    if [[ $# != 2 || $1 != --installed || $2 != /*/venv/bin/firmavex-desktop ]]; then
        echo 'Expected no arguments or --installed /absolute/path/venv/bin/firmavex-desktop' >&2
        exit 2
    fi
    unset PYTHONHOME PYTHONPATH FIRMAVEX_QT_DIAGNOSTICS_FILE
fi
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS SESSION_MANAGER
unset XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME
export QT_QPA_PLATFORM=xcb PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_BACKENDS=1
export QT_SCALE_FACTOR=1 GDK_BACKEND=x11
exec xvfb-run -a -s '-noreset -screen 0 1600x1100x24' dbus-run-session -- bash -euo pipefail -s -- "$@" <<'SESSION'
# Use only the temporary directory made by xvfb-run for this display.
[[ "$DISPLAY" =~ ^:[0-9]+$ && "$XAUTHORITY" == */xvfb-run.*/Xauthority ]]
export HOME="${XAUTHORITY%/*}/home"
export XDG_RUNTIME_DIR="$HOME/runtime"
mkdir -m 700 "$HOME" "$XDG_RUNTIME_DIR"
xfwm4 --compositor=off --sm-client-disable &
wm=$!
trap 'kill "$wm" 2>/dev/null || :' EXIT
for attempt in {1..100}; do
    kill -0 "$wm"
    if xprop -root _NET_SUPPORTING_WM_CHECK | grep -q 'window id # 0x'; then
        break
    fi
    sleep 0.1
done
xprop -root _NET_SUPPORTING_WM_CHECK | grep -q 'window id # 0x'
if (( $# )); then
    # Test the installed launcher in a new HOME, outside the checkout.
    # Only the verified trial app receives input on this private X server.
    "$2" &
    app=$!
    require_window() {
        local attempt title
        for attempt in {1..75}; do
            kill -0 "$app"
            title=$(xdotool getactivewindow getwindowname 2>/dev/null || :)
            if [[ "$title" == *"$1"* ]] && [[ "$(xdotool getactivewindow getwindowpid)" == "$app" ]]; then
                return 0
            fi
            sleep 0.1
        done
        echo "Expected active application window containing $1" >&2
        return 1
    }
    require_window 'first-launch setup'
    xdotool key Escape
    require_window 'FIRMAVEX Desktop'
    owner=$(xdotool getactivewindow)
    for cycle in {1..10}; do
        xdotool key alt+b
        sleep 0.2
        xdotool key Return
        require_window 'processor and HDL backends'
        if (( cycle == 1 )); then
            child=$(xdotool getactivewindow)
            [[ "$child" != "$owner" ]]
            xdotool windowminimize "$owner"
            # Unmap and the window manager's ICCCM state update are asynchronous.
            for attempt in {1..50}; do
                if xprop -id "$owner" WM_STATE | grep -q 'Iconic'; then break; fi
                sleep 0.1
            done
            xprop -id "$owner" WM_STATE | grep -q 'Iconic'
            require_window 'processor and HDL backends'
            [[ "$(xdotool getactivewindow)" == "$child" ]]
            echo 'Owner minimized while workspace stayed active'
        fi
        xdotool key ctrl+w
        require_window 'FIRMAVEX Desktop'
        [[ "$(xdotool getactivewindow)" == "$owner" ]]
        echo "Cycle $cycle returned focus to the installed desktop"
    done
    xdotool key ctrl+q
    wait "$app"
    echo 'Installed desktop exited cleanly'
    exit 0
fi
export FIRMAVEX_TEST_XVFB_DISPLAY="$DISPLAY"
python -B tools/product_ci_tests.py -q -s -p no:cacheprovider --tb=short \
    tests/desktop/test_modal_icarus.py \
    tests/desktop/test_window.py::test_reopen_minimized_setup_restores_same_wizard
SESSION
