#!/bin/zsh
# Μουσική υπόκρουση: ήρεμα αποσπάσματα από τρία ελεύθερα κομμάτια, κομμένα σε παύσεις -> web/snd/m1..m6.m4a
# duduk.ogg: SERGO.TEL, «April, duduk improvisation» (CC BY 3.0) · farewell.ogg: Tobias Hume, «Love's Farewell», Phillip W. Serna (CC BY-SA 3.0) · absolution.mp3: Scott Buckley, «Absolution» (CC BY 4.0)
F=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg; cd "$(dirname $0)/.."; I=source_assets/music_src; O=web/snd
cut_(){ # όνομα αρχείο από έως σβήσιμο φίλτρα
  local d=$(($4-$3)); $F -v error -y -ss $3 -t $d -i $I/$2 -af "${6}acompressor=threshold=-24dB:ratio=2:attack=60:release=500,loudnorm=I=-20:TP=-3:LRA=9,aresample=44100,afade=t=in:d=1.2,afade=t=out:st=$((d-$5)):d=$5" -c:a aac -b:a 96k $O/$1.m4a; }
cut_ m1 absolution.mp3 0 91.5 3 "" & cut_ m2 duduk.ogg 0.4 93.4 3 "lowpass=f=9000," & cut_ m3 farewell.ogg 0.2 70.4 2 "lowpass=f=8000,aecho=.9:.5:60|110:.18|.12," &
cut_ m4 duduk.ogg 93.3 176.9 2 "lowpass=f=9000," & cut_ m5 farewell.ogg 70.4 137.6 2 "lowpass=f=8000,aecho=.9:.5:60|110:.18|.12," & cut_ m6 absolution.mp3 176.8 240.5 5 "" & wait
