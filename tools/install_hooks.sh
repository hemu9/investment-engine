#!/bin/sh
# Install this repository's pre-commit hook, which runs tools/privacy_guard.py --staged.
#
#     sh tools/install_hooks.sh
#
# The hook goes into the clone's shared hooks folder, so every worktree of the clone uses it. Running this again is
# safe. It never overwrites a different pre-commit hook; it prints the line to add to that hook instead. Never bypass
# the hook with --no-verify.
set -eu

if [ -n "$(git config --get core.hooksPath || true)" ]; then
    echo "core.hooksPath is set, so git does not use .git/hooks here. Add this to your pre-commit hook instead:" >&2
    echo '    python3 -I -B "$(git rev-parse --show-toplevel)/tools/privacy_guard.py" --staged || exit 1' >&2
    exit 1
fi

common_dir=$(cd "$(git rev-parse --git-common-dir)" && pwd)
hooks_dir="$common_dir/hooks"
hook="$hooks_dir/pre-commit"
mkdir -p "$hooks_dir"
tmp=$(mktemp "$hooks_dir/.pre-commit.XXXXXX")
cat > "$tmp" <<'HOOK'
#!/bin/sh
# Installed by tools/install_hooks.sh. Blocks commits that would publish private holdings, account data or a machine
# host name as the author e-mail. Never bypass it with --no-verify.
exec python3 -I -B "$(git rev-parse --show-toplevel)/tools/privacy_guard.py" --staged
HOOK
chmod 755 "$tmp"

if [ -e "$hook" ]; then
    if cmp -s "$tmp" "$hook"; then
        rm -f "$tmp"
        echo "pre-commit hook already installed: $hook"
        exit 0
    fi
    if grep -q 'tools/privacy_guard.py" --staged' "$hook"; then
        mv "$tmp" "$hook"
        echo "pre-commit hook updated: $hook"
        exit 0
    fi
    rm -f "$tmp"
    echo "A different pre-commit hook already exists at $hook; it was not changed. Add this line to it:" >&2
    echo '    python3 -I -B "$(git rev-parse --show-toplevel)/tools/privacy_guard.py" --staged || exit 1' >&2
    exit 1
fi
mv "$tmp" "$hook"
echo "pre-commit hook installed: $hook"
