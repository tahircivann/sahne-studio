#!/bin/sh
cd "$(dirname "$0")" || exit 1
python3 -X utf8 Seslendir.py
result=$?
printf '\nKapatmak için Enter tuşuna bas.\n'
read -r answer
exit "$result"
