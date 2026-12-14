#!/bin/bash
# 用法: bash static_resource/deploy.sh [main-portal]
set -euo pipefail

cd "$(dirname "$0")"

ns=main-portal
if [[ $# -gt 1 || ${1:-$ns} != "$ns" ]]; then
    echo "用法: bash static_resource/deploy.sh [main-portal]" >&2
    exit 2
fi
export KUBECONFIG="${KUBECONFIG:-/etc/kubernetes/super-admin.conf}"

sha=b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a
font_dir="fonts/$sha"
font="$font_dir/NotoSansCJK-Regular.ttc"
files=(./*.jpg "$font" "$font_dir/LICENSE")
for file in "${files[@]}"; do
    if [[ ! -f "$file" || ! -s "$file" || -L "$file" ]]; then
        echo "静态资源缺失、为空或为符号链接: $file" >&2
        exit 1
    fi
done
printf '%s  %s\n' "$sha" "$font" | sha256sum -c -

# 在 master 源目录执行时避免自拷贝。异机仅传指定文件，保留目录结构和既有资源。
src=/root/armbianbegin/static_resource
if [[ $(hostname -s) != arm-cluster-master || $(pwd -P) != "$src" ]]; then
    rsync -ctR -- "${files[@]}" "root@arm-cluster-master:$src/"
fi

kubectl delete job init-static -n "$ns" --ignore-not-found --wait=true
kubectl apply -f k8s/static-pvc.yaml
kubectl wait --for=condition=complete job/init-static -n "$ns" --timeout=120s

echo "同步完成: https://panghuer.top/static/$font"
