#!/bin/zsh
# τελικός ήχος του λόγου: βαθύτερη φωνή, ίδια ένταση παντού, και η απάντηση πολλών αντρών
F=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg; cd "$(dirname $0)/.."; I=source_assets/speech; O=web/snd; mkdir -p $O
for n in 1 2 3 4 5 6 7; do $F -v error -y -i $I/l$n-raw.wav -af "rubberband=pitch=${P:-0.92}:tempo=0.95:formant=shifted,highpass=f=70,bass=g=3:f=130,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-17:TP=-2:LRA=7,aresample=44100,afade=t=in:d=0.01" -ac 1 -c:a aac -b:a 112k $O/l$n.m4a; done
a=(); f=""; m=""; k=0
for v in "2 .92 0 1.6" "2 .86 12 1" "3 .90 25 .8" "3 .82 38 .8" "2 .98 30 .7" "2 .80 48 .7" "3 .97 55 .5" "2 1.03 62 .4"; do set -- ${=v}; a+=(-i $I/c$1-raw.wav); f+="[$k]rubberband=pitch=${2}:tempo=$((0.94+0.006*(k%3))):formant=shifted,highpass=f=90,adelay=${3},volume=${4}[v$k];"; m+="[v$k]"; k=$((k+1)); done
$F -v error -y $a -filter_complex "$f${m}amix=inputs=$k:normalize=0,acompressor=threshold=-18dB:ratio=4,loudnorm=I=-15:TP=-2,aresample=44100" -ac 1 -c:a aac -b:a 128k $O/cry.m4a
