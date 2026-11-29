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
    08)
        bundle="$root/evals/inputs/08"
        [ -d "$bundle" ] && [ ! -L "$bundle" ] || fail '缺少 08 的材料目录，或目录为符号链接。'
        set -- "$bundle/input.md" "$bundle/config-A.json" "$bundle/config-B.json" \
            "$bundle/trainer_state-A.json" "$bundle/trainer_state-B.json" \
            "$bundle/events.jsonl" "$bundle/eval.csv"
        ;;
    0[4-9]|1[0-2]) set -- "$root/evals/inputs/$id".* ;;
    1[3-5]) set -- "$root/evals/holdout/inputs/$id".* ;;
    T0[1-8]) set -- ;;
    *) fail '未知案例编号。' ;;
esac

if [ "$id" != 08 ] && [ "$#" -gt 1 ]; then
    fail "编号 $id 匹配到多个原始输入文件。"
fi
for input do
    [ -f "$input" ] && [ ! -L "$input" ] || fail "输入缺失或不是普通文件：$input"
done

skill="$root/skills/lora-experiment-review"
if [ "$mode" = on ]; then
    [ -f "$skill/SKILL.md" ] || fail '缺少 SKILL.md。'
    links=$(find "$skill" -type l -print)
    [ -z "$links" ] || fail '技能目录中含符号链接，无法隔离复制。'
fi

stage=$(mktemp -d /tmp/lora-review.XXXXXXXX)
trap 'rm -rf "$stage"' 0
trap 'exit 1' HUP INT TERM
for input do
    case "$id" in
        08) cp "$input" "$stage/" ;;
        *) cp "$input" "$stage/input.${input##*.}" ;;
    esac
done
if [ "$mode" = on ]; then
    mkdir -p "$stage/.agents/skills"
    cp -R "$skill" "$stage/.agents/skills/"
fi
printf '%s\n' "$stage"
trap - 0 HUP INT TERM
