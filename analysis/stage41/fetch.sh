#!/bin/bash
set -u
get_source() {
 if ! test -s "source/$1"; then
   curl -fsSL --connect-timeout 12 --max-time 40 --max-filesize 12000000 "$2" -o "source/$1" && wc -c "source/$1"
 fi
}
get_source LSI.txt 'https://www.voynich.nu/data/beta/LSI_ivtff_0d.txt' &
get_source index.html 'https://ic.unicamp.br/~stolfi/voynich/98-12-28-interln16e6/' &
get_source f72r3.html 'https://ic.unicamp.br/~stolfi/voynich/Notes/040/html/f72r3.htm' &
wait
