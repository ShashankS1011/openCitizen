// How long people smile, and at what; how their eyes rest and jump. clang++ -std=c++20 -O2 -ISource/SpaceGame/Private Tests/Characters/RestFace.cpp
#include "SpaceRestFace.h"
#include <cstdio>
using namespace SpaceRestFace;
static int Wrong = 0;
static void Check(bool bOk, const char* What, double Is) { std::printf("%s %s (%.2f)\n", bOk ? "ok  " : "BAD ", What, Is); Wrong += !bOk; }
int main()
{
	const float Dt = 1.f/30.f;
	struct FSum { double Smiled = 0., All = 0., Spell = 0., Most = 0.; int Times = 0; double Quick = 0., Same = 0.; };
	const auto Run = [&](EKind Kind, bool bTalk)
	{
		FSum R;
		for (int P = 0; P < 200; ++P)
		{
			FSmile S; S.Begin(P*977+13); float Was = 0.f; bool bOn = false;
			for (int F = 0; F < 9000; ++F)
			{
				FSees In; In.Kind = Kind; In.bCompany = bTalk && F > 300 && F < 7800; In.bSpeaks = In.bCompany && (F/130)%2; In.bMeets = !bTalk && (F/30)%47 == 0; S.Step(In, Dt);
				const float V = .68f*std::max(S.Side[0], S.Side[1]); const bool Now = V > .2f;
				R.All += Dt; R.Smiled += Now ? Dt : 0.; R.Spell = Now ? R.Spell+Dt : 0.; R.Most = std::max(R.Most, R.Spell); R.Times += Now && !bOn; bOn = Now;
				R.Quick = std::max(R.Quick, double(std::abs(V-Was)/Dt)); if (V > .3f) { R.Same = std::max(R.Same, double(std::min(S.Side[0], S.Side[1])/std::max(S.Side[0], S.Side[1]))); } Was = V;
			}
		}
		return R;
	};
	const FSum A = Run(EKind::Cheerful, false), B = Run(EKind::Cheerful, true), C = Run(EKind::Plain, true), E = Run(EKind::Plain, false), G = Run(EKind::Angry, true);
	Check(A.Smiled/A.All < .06, "the cheerful by themselves smile this share of the time", A.Smiled/A.All);
	Check(A.Most < 6., "never longer than, s", A.Most);
	Check(B.Smiled/B.All > .08 && B.Smiled/B.All < .4, "in company", B.Smiled/B.All);
	Check(B.Most < 7., "and there never longer than, s", B.Most);
	Check(C.Smiled/C.All > .02 && C.Smiled/C.All < .2, "others in company", C.Smiled/C.All);
	Check(E.Smiled/E.All < .02, "others by themselves", E.Smiled/E.All);
	Check(G.Smiled == 0., "the angry do not", G.Smiled);
	Check(B.Quick < 4., "no smile snaps on, a second", B.Quick);
	Check(B.Same < .97, "never the same on both sides", B.Same);
	double Rests = 0., Short = 9., Long = 0., Since = 0., Far = 0.; int Jumps = 0; double Lead = 0.;
	for (int P = 0; P < 100; ++P)
	{
		FGaze Z; Z.Begin(P*31+7); float Was = 0.f; Since = 0.;
		for (int F = 0; F < 3000; ++F) { Z.Step(0.f, 0.f, false, Dt); Since += Dt; Far = std::max(Far, double(std::abs(Z.Yaw))); if (std::abs(Z.Yaw-Was) > .02f && Since > .2) { ++Jumps; Rests += Since; Short = std::min(Short, Since); Long = std::max(Long, Since); Since = 0.; } Was = Z.Yaw; }
	}
	Check(Rests/Jumps > .8 && Rests/Jumps < 5., "eyes rest between jumps that can be seen, s", Rests/Jumps);
	Check(Far < .3, "and no further aside than, rad", Far);
	// A head that turns by 60 degrees in .7 s: the eyes are ahead of it all the way, and straight again after.
	{
		FGaze Z; Z.Begin(5); double Head = 0.; double At30H = 0., At30G = 0.;
		for (int F = 0; F < 60; ++F) { const float T = F*Dt; const double To = 1.047*Ease(.3f, 1.f, T); Z.Step(float((To-Head)/Dt), 0.f, false, Dt); Head = To; if (!At30H && Head > .52) { At30H = T; } if (!At30G && Head+Z.Yaw > .52) { At30G = T; } }
		Lead = At30H-At30G; Check(Lead > .06 && Lead < .25, "the eyes are there before the head by, s", Lead); Check(std::abs(Z.Yaw) < .3, "and come back", Z.Yaw);
	}
	std::printf("%d wrong\n", Wrong); return Wrong;
}
