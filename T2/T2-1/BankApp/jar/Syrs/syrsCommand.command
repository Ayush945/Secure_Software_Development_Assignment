#!/bin/bash
#!/bin/bash

DIR="/test/BankApp/jar/Syrs"

SYRS="/opt/symmaries/syrs"

heapDomain="dumbalias"

OCAMLRUNPARAM="h=3G" "$SYRS" -ll w -tf -exceptions,-taints,levels=all,heapdom="$heapDomain" "$DIR/types.classes" -o "$DIR/types.classes_bin" -o "$DIR/types.class_stats" || exit 1

OCAMLRUNPARAM="h=3G" "$SYRS" -ll w -tf -exceptions,-taints,levels=all,heapdom="$heapDomain" "$DIR/types.classes_bin" "$DIR/Meth/all.secstubs" "$DIR/Meth/all.meth_files" -of secsum -rf -dr -rf cuddmem=4GiB -pf timeout=5m --methskip-cond 300 --safe-walk -o "$DIR/results${variant}.secsums" -o "$DIR/results${variant}.meth_stats"
