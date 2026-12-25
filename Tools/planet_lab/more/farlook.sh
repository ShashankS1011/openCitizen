# farlook.sh <name> <lat> <lon> <heading> <eye m> <pitch>: the same view with the wood as painted before, as painted now and with the trees really
# planted. Saved/farlook/<name>_{1,2,3}.jpg
mkdir -p Saved/farlook
for w in 1 2 3; do LAB_WOOD=$w bash Tools/planet_lab/lab.sh arden view Saved/farlook/$1_$w.jpg 1280 $2 $3 $4 $5 $6 56 78 70; done
