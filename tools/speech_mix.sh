#!/bin/zsh
# Ήχος του λόγου. Φωνές: ElevenLabs (elevenlabs.io), Eleven v4: Antiochos ο αυτοκράτορας, Theos και Atlas οι στρατιώτες, Atlas ο αφηγητής.
# source_assets/speech/eleven/{v1,narr1,t1,t2,a1,a2}.mp3 -> web/snd/l1..l7.m4a (λόγος), n1..n9.m4a (αφήγηση), cry.m4a
F=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg; cd "$(dirname $0)/.."; I=source_assets/speech/eleven; O=web/snd; T=$(mktemp -d)
for q in v1:v narr1:n; do $F -v error -y -i $I/${q%:*}.mp3 -af "highpass=f=60,bass=g=1.5:f=140,acompressor=threshold=-20dB:ratio=2.2:attack=8:release=160,loudnorm=I=-16.5:TP=-1.8:LRA=9,aresample=44100" -ac 1 $T/${q#*:}.wav & done; wait # ένταση για όλον τον λόγο μαζί, ώστε τα χαμηλόφωνα να μείνουν χαμηλόφωνα
cut_(){ local d=$(($3-$2)); $F -v error -y -ss $2 -t $d -i $T/${1[1]/l/v}.wav -af "afade=t=in:d=0.02,afade=t=out:st=$((d-0.12)):d=0.12" -c:a aac -b:a 112k $O/$1.m4a; }
cut_ l1 0.0 4.45 & cut_ l2 5.36 11.45 & cut_ l3 12.48 16.75 & cut_ l4 17.86 26.25 & cut_ l5 27.2 33.8 & cut_ l6 34.82 38.05 & cut_ l7 39.14 43.31 & wait
cut_ n1 0.0 5.75 & cut_ n2 6.80 11.75 & cut_ n3 12.58 19.15 & cut_ n4 19.92 26.25 & cut_ n5 26.82 32.25 & cut_ n6 32.95 36.6 & cut_ n7 37.18 39.3 & cut_ n8 39.95 41.05 & cut_ n9 41.55 44.0 & wait
# κραυγή: δύο φορές, κάθε φορά δέκα φωνές με μικρές διαφορές σε ύψος, ρυθμό και απόσταση
a=(); f=""; m=""; k=0
for v in "t1 0 1.9 1 140 1.6" "a1 0 2.05 1 0 1.5" "t2 0 1.95 .95 85 1.1" "a2 0 1.9 .92 125 1.1" "t1 0 1.9 .90 165 .8" "a1 0 2.05 1.06 25 .7" "t2 0 1.95 1.05 60 .6" "a2 0 1.9 .86 150 .6" "t1 3.15 1.95 .97 120 .3" "a2 2.93 1.95 1.03 130 .3" \
 "t1 0 1.9 1 2440 1.6" "a1 0 2.05 1 2300 1.5" "t2 0 1.95 .95 2385 1.1" "a2 0 1.9 .92 2425 1.1" "t1 0 1.9 .90 2465 .8" "a1 0 2.05 1.06 2325 .7" "t2 0 1.95 1.05 2360 .6" "a2 0 1.9 .86 2450 .6" "t1 3.15 1.95 .97 2420 .3" "a2 2.93 1.95 1.03 2430 .3"; do set -- ${=v}
 a+=(-ss $2 -t $3 -i $I/$1.mp3); f+="[$k]aresample=44100,aformat=channel_layouts=mono,rubberband=pitch=${4}:tempo=$((0.99+0.007*(k%4))):formant=shifted,highpass=f=90,adelay=${5},volume=${6}[v$k];"; m+="[v$k]"; k=$((k+1)); done
$F -v error -y $a -filter_complex "$f${m}amix=inputs=$k:normalize=0,acompressor=threshold=-18dB:ratio=3.5,loudnorm=I=-15:TP=-2,aresample=44100" -ac 1 -c:a aac -b:a 128k $O/cry.m4a; rm -rf $T
