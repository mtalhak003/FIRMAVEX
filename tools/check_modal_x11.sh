#!/usr/bin/env bash
# Exercise window-manager input only inside a fresh, authenticated Xvfb.
set -euo pipefail
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS SESSION_MANAGER
unset XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME
export QT_QPA_PLATFORM=xcb PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_BACKENDS=1
export QT_SCALE_FACTOR=1 GDK_BACKEND=x11
exec xvfb-run -a -s '-screen 0 1600x1100x24' dbus-run-session -- bash -euo pipefail <<'SESSION'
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
export FIRMAVEX_TEST_XVFB_DISPLAY="$DISPLAY"
python -B tools/product_ci_tests.py -q -s -p no:cacheprovider --tb=short \
    tests/desktop/test_modal_icarus.py \
    tests/desktop/test_window.py::test_reopen_minimized_setup_restores_same_wizard
SESSION
