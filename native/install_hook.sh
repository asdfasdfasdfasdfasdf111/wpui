#!/bin/sh
# 把 check_evidence.py 装成 wpui 仓库的 pre-commit hook（忘了规则也提交不上去）
cd "$(dirname "$0")/.." || exit 1
hook=.git/hooks/pre-commit
cat > "$hook" <<'HOOK'
#!/bin/sh
python3 native/check_evidence.py || {
  echo "pre-commit 拒绝：WPUI 铁律自检没过（先补证据账 native/EVIDENCE.json）"
  exit 1
}
HOOK
chmod +x "$hook"
echo "installed $hook"
