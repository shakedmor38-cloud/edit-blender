cd "$(dirname "$0")"; mkdir -p seg; N=$(python3 -c "from timeline import NF;print(NF)"); K=8
for f in h v; do for k in $(seq 0 $((K-1))); do echo "$f $((N*k/K)) $((N*(k+1)/K)) seg/$f$k.mp4"; done; done | xargs -P4 -L1 sh -c 'python3 film.py $0 r $1 $2 $3 2>/dev/null'
for f in h v; do for k in $(seq 0 $((K-1))); do echo "file 'seg/$f$k.mp4'"; done > seg_$f.txt
ffmpeg -v error -y -f concat -safe 0 -i seg_$f.txt -i out.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart final_$f.mp4; done; echo RENDERED
