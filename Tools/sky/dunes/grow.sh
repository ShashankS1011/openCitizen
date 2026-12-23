# grow.sh <name> <sand m> <spread> <regimes> <seed>: 4 km of dunes, from 32 m cells down to 4 m
./dunes $1.a 128 32 $2 900 $3 $4 $5; ./dunes $1.b 256 16 $2 700 $3 $4 $5 $1.a; ./dunes $1.c 512 8 $2 600 $3 $4 $5 $1.b; ./dunes $1.f32 1024 4 $2 360 $3 $4 $5 $1.c
