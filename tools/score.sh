#!/bin/zsh
# Μουσική υπόκρουση: αποσπάσματα από ελεύθερα κομμάτια, κομμένα σε παύσεις, όλα στην ίδια ένταση -> web/snd/m1..m9.m4a
# absolution.mp3: Scott Buckley, «Absolution» (CC BY 4.0) · duduk.ogg: SERGO.TEL, «April, duduk improvisation» (CC BY 3.0)
# Kevin MacLeod, incompetech.com (CC BY 4.0): vigil «Night Vigil», rite «Ancient Rite», vale «Ascending the Vale», desert «Desert City», oldroad «Old Road», scarab «Curse of the Scarab»
F=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg; cd "$(dirname $0)/.."; I=source_assets/music_src; O=web/snd
cut_(){ # όνομα αρχείο από έως σβήσιμο φίλτρα
  local d=$(($4-$3)); $F -v error -y -ss $3 -t $d -i $I/$2 -vn -af "${6}acompressor=threshold=-24dB:ratio=2:attack=60:release=500,loudnorm=I=-20:TP=-3:LRA=9,aresample=44100,afade=t=in:d=1.2,afade=t=out:st=$((d-$5)):d=$5" -c:a aac -b:a 96k $O/$1.m4a; }
cut_ m1 absolution.mp3 0.0 91.5 3.0 "" &            # εισαγωγή και λόγος
cut_ m2 vigil.mp3 0.0 74.7 2.5 "" &                 # η νύχτα πριν από την έφοδο: χορωδία και φλάουτο
cut_ m3 vigil.mp3 146.2 210.0 1.5 "" &              # ενισχύσεις, νίκη: η χορωδία ανοίγει
cut_ m4 oldroad.mp3 0.0 113.0 4.0 "" &              # μονομαχία: ζουρνάς και κρουστά
cut_ m5 rite.mp3 0.0 108.0 4.0 "" &                 # σκάλες: χορωδία και κρουστά
cut_ m6 scarab.mp3 73.0 155.9 3.0 "" &              # τελευταίο κύμα: ορχήστρα
wait
cut_ m7 vale.mp3 0.0 100.9 3.0 "" &                 # βόλτα: άρπα, χορωδία, φλάουτο
cut_ m8 desert.mp3 0.0 88.0 4.0 "" &                # βόλτα: κρουστά και σαντούρι
cut_ m9 duduk.ogg 0.4 93.4 3.0 "lowpass=f=9000," & wait
