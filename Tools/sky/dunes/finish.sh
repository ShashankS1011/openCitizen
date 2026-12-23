# finish.sh <name> <spread> <regimes> <travel m> <gain> <fill m> <creep> <floor> <back>: from the 8 m grid of grow.sh to 4 km at 2 m
n=$1; s=$2; r=$3; t=$4; shift 4
./blow $n.c 512 8 $t $s $r $n.g8 1 $*; ./blow $n.g8 512 8 40 $s $r $n.g4 2 $*; ./blow $n.g4 1024 4 16 $s $r ${n}G.f32 2 $*
