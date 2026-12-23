// People whose legs do not go with where they go, on tapes: gliding (moving, the feet still under them), hanging (standing, a foot in the
// air), and how far a loaded foot slides.   gait_check <before|after> <tape...>
#include <algorithm>
#include <cmath>
#include <map>
#include "tape.h"
using namespace SpaceBody;
struct FWho { FV Foot[2], World[2]; std::uint32_t Frame = 0; double Glide = 0., Hang = 0., Slip[2] = {}, Slid = 0., Walked = 0., Seen = 0.; float First = 0.f; std::uint32_t At = 0; double Run = 0., Longest = 0.; std::string Label, Garment; };
int main(int N, char** A)
{
	const bool bAfter = N > 1 && std::string(A[1]) == "after"; double Glide = 0., Hang = 0., Slid = 0., Walked = 0., Seen = 0.;
	for (int F = 2; F < N; ++F)
	{
		FTape T; if (!T.Read(A[F])) { continue; } std::map<std::uint32_t, FWho> All;
		for (const FFrame& R : T.Frames)
		{
			FWho& W = All[R.Who]; const FPose& P = bAfter ? R.After : R.Before; const double Dt = R.In.Dt;
			const FX B{FQ{R.In.WorldTurn[0], R.In.WorldTurn[1], R.In.WorldTurn[2], R.In.WorldTurn[3]}, {R.In.World[0], R.In.World[1], R.In.World[2]}};
			const bool bOn = R.Frame == W.Frame+1 && Dt > 0. && Dt < .1 && !R.In.bOther && !R.In.bDead && !R.In.bAir && R.In.Seated < .02f && R.In.Kneel < .02f;
			W.Frame = R.Frame; W.Garment = T.Words[R.Garment]; bool bGlide = false;
			FV Foot[2], World[2]; double Sole[2];
			for (int S = 0; S < 2; ++S) { Foot[S] = P.B[Of(SpaceBody::Foot, S)].T; World[S] = B.At(Foot[S]); Sole[S] = std::min(Foot[S].Z-7.9, P.B[Of(Ball, S)].T.Z-2.4); }
			if (bOn)
			{
				Seen += Dt; W.Seen += Dt;
				const double Still = std::max((Foot[0]-W.Foot[0]).Size(), (Foot[1]-W.Foot[1]).Size())/Dt;
				bGlide = R.In.Speed > 45.f && Still < .30*R.In.Speed;
				if (bGlide) { W.Glide += Dt; W.Run += Dt; if (W.Run > W.Longest) { W.Longest = W.Run; W.At = R.Frame; W.Label = T.Words[R.Label]; } }
				if (R.In.Speed < 8.f && std::max(Sole[0], Sole[1]) > 6. && Still < 12.) { W.Hang += Dt; if (W.Label.empty()) { W.At = R.Frame; W.Label = T.Words[R.Label]; } }
				// The lower foot carries them: what it moves over the floor is sliding.
				const int L = Sole[0] < Sole[1] ? 0 : 1; const double M = (World[L]-W.World[L]).Size();
				if (R.In.Speed > 45.f && M < 60.) { W.Slid += M; W.Walked += R.In.Speed*Dt; }
			}
			if (!bGlide) { W.Run = 0.; }
			for (int S = 0; S < 2; ++S) { W.Foot[S] = Foot[S]; W.World[S] = World[S]; }
		}
		for (auto& [Who, W] : All)
		{
			Glide += W.Glide; Hang += W.Hang; Slid += W.Slid; Walked += W.Walked;
			if (W.Glide > .3 || W.Hang > .5 || W.Slid > .3*W.Walked+30.) { std::printf("%d %u %-26s seen %5.1f s glides %.1f s (longest %.2f) hangs %.1f s slides %.0f of %.0f cm  frame %u %s\n", T.Stage, Who, W.Garment.c_str()+12, W.Seen, W.Glide, W.Longest, W.Hang, W.Slid, W.Walked, W.At, W.Label.c_str()); }
		}
	}
	std::printf("all: %.0f s of people; gliding %.1f s, a foot hanging %.1f s, the loaded foot slides %.0f%% of the way\n", Seen, Glide, Hang, 100.*Slid/std::max(Walked, 1.));
	return 0;
}
