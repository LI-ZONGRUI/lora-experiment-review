#!/bin/sh
# Prepare one local evaluation. The caller owns the returned temporary directory.
set -eu

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

[ "$#" -eq 2 ] || fail '用法：sh evals/stage.sh <01–15 或 T01–T08> <on|off>'
id=$1
mode=$2
case "$mode" in
    on|off) ;;
    *) fail '第二个参数应为 on 或 off。' ;;
esac

root=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd -P)
case "$id" in
    0[1-3]) set -- "$root/examples/case-$id.md" ;;
    0[4-9]|1[0-2]) set -- "$root/evals/inputs/$id".* ;;
    1[3-5]) set -- "$root/evals/holdout/inputs/$id".* ;;
    T0[1-8]) set -- ;;
    *) fail '未知案例编号。' ;;
esac

input=
if [ "$#" -gt 0 ]; then
    [ "$#" -eq 1 ] && [ -f "$1" ] && [ ! -L "$1" ] ||
        fail "编号 $id 应有且仅有一个原始输入文件。"
    input=$1
fi

skill="$root/skills/lora-experiment-review"
if [ "$mode" = on ]; then
    [ -f "$skill/SKILL.md" ] || fail '缺少 SKILL.md。'
    links=$(find "$skill" -type l -print)
    [ -z "$links" ] || fail '技能目录中含符号链接，无法隔离复制。'
fi

stage=$(mktemp -d /tmp/lora-review.XXXXXXXX)
trap 'rm -rf "$stage"' 0
trap 'exit 1' HUP INT TERM
if [ -n "$input" ]; then
    cp "$input" "$stage/input.${input##*.}"
fi
if [ "$mode" = on ]; then
    mkdir -p "$stage/.agents/skills"
    cp -R "$skill" "$stage/.agents/skills/"
fi
printf '%s\n' "$stage"
trap - 0 HUP INT TERM
