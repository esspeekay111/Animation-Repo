#!/bin/sh
# Polish the narrator's own recording before timing (voice/process.py):
#   phone stereo -> mono (the stronger left mic weighted up), rumble filter, noise reduction
#   learned from the silent lead-in, gentle EQ (less boom/boxiness, a little presence),
#   de-esser, soft expander for breaths and room tone, light compression.
# usage: sh voice/clean.sh voice/raw/myvoice.m4a voice/raw/myvoice_clean.wav
FF=${FFMPEG:-/usr/local/bin/ffmpeg}
"$FF" -v error -y -i "$1" -af "\
pan=mono|c0=0.7*c0+0.3*c1,\
highpass=f=75:poles=2,highpass=f=75:poles=2,\
asendcmd=c='0.08 afftdn@dn sn start; 0.55 afftdn@dn sn stop',afftdn@dn=nr=14:nf=-50:tn=0,\
equalizer=f=120:t=q:w=1:g=-2.5,equalizer=f=300:t=q:w=1.2:g=-1.5,equalizer=f=3500:t=q:w=1:g=1.5,highshelf=f=9000:g=1,\
deesser=i=0.35:m=0.5:f=0.5:s=o,\
agate=threshold=0.012:ratio=1.8:range=0.3:attack=5:release=180,\
acompressor=threshold=0.1:ratio=2.5:attack=8:release=150:makeup=1.4,\
alimiter=limit=0.95:level=false" -ar 48000 -c:a pcm_s24le "$2"
