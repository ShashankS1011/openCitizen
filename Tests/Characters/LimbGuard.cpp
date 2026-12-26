// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/LimbGuard.cpp -o /tmp/limbguard && /tmp/limbguard
#include "SpaceBodyGuard.h"
#include <cstdio>
#include <cstring>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }

/** Somebody standing, arms hanging: every bone below the one above it. */
static FPose Stands()
{
	FPose P; const auto Put = [&](int I, FV At) { P.B[I] = {FQ{}, At}; };
	Put(Pelvis, {0., 0., 95.}); for (int I = Spine1; I <= Head; ++I) { Put(I, {0., 0., 95.+7.*(I-Spine1+1)}); }
	for (int S = 0; S < 2; ++S)
	{
		const double X = S ? -1. : 1.;
		for (int I = SideL+S*PerSide; I < SideL+(S+1)*PerSide; ++I) { Put(I, {X*20., 6., 78.}); }
		Put(Of(Collar, S), {X*3., 0., 140.}); Put(Of(Upper, S), {X*18., 0., 142.}); Put(Of(Lower, S), {X*20., -2., 115.}); Put(Of(Hand, S), {X*20., 4., 90.});
		Put(Of(Thigh, S), {X*9., 0., 92.}); Put(Of(Calf, S), {X*9., 3., 50.}); Put(Of(Foot, S), {X*9., -2., 9.}); Put(Of(Ball, S), {X*9., 11., 2.});
	}
	return P;
}
/** One bone, and all that hangs from it, turned where it is. */
static void Turn(FPose& P, int B, const FQ& R)
{
	const FPose Was = P; bool Goes[Count] = {};
	for (int I = 0; I < Count; ++I) { Goes[I] = I == B || (I > 0 && Goes[Above(I)]); if (Goes[I]) { const FX Own = Was.B[B].To(Was.B[I]); P.B[I] = FX{(R*Was.B[B].R).Unit(), Was.B[B].T}*Own; } }
}
static double Rate(const FPose& A, const FPose& B, int J, int S, double Dt) { return (JointTurn(A, J, S).Inv()*JointTurn(B, J, S)).Unit().Vec().Size()*57.29578/Dt; }

int main()
{
	const double Dt = 1./30.; const FX Here{FQ{}, {}}; FGuard::FSay In; In.Dt = Dt;
	{
		// Quick, but no quicker than people: every bit stays.
		FGuard G; bool bSame = true;
		for (int I = 0; I < 200; ++I) { FPose P = Stands(); Turn(P, Of(Upper, 0), FQ::Of({.9*std::sin(I*Dt*14.), 0., 0.})); Turn(P, Of(Calf, 1), FQ::Of({-.7-.7*std::sin(I*Dt*9.), 0., 0.})); const FPose Own = P; G.Solve(P, Here, In); bSame &= !std::memcmp(&P, &Own, sizeof(P)); }
		Say(bSame && G.Times == 0, "whoever moves as people do is not touched, to the bit");
	}
	const auto Leap = [&](const FGuard::FSay& Told, double& Most, double& Raw, double& Left, double& Dip, double& Held, const bool bBack)
	{
		FGuard G; FPose Last, RawLast; Most = Raw = Dip = 0.; int Late = 0;
		for (int I = 0; I < 60; ++I)
		{
			FPose P = Stands(); FGuard::FSay Say1 = Told;
			if (bBack && I < 20) { Turn(P, Pelvis, FQ::Of({-1.2, 0., 0.})); } // (lying, and up)
			if (I >= 20) { Turn(P, Of(Upper, 0), FQ::Of({1.7, .3, 0.})); Turn(P, Of(Lower, 0), FQ::Of({1.2, 0., 0.})); Turn(P, Of(Thigh, 0), FQ::Of({1.1, 0., 0.})); Turn(P, Of(Calf, 0), FQ::Of({-1.5, 0., 0.})); }
			const FPose Own = P; Late += G.Solve(P, Here, Say1);
			if (I) { for (int J = 0; J < Joints; ++J) { const double M = FGuard::Most(J, Told); Most = std::max(Most, Rate(Last, P, J, 0, Dt)/M); Raw = std::max(Raw, Rate(RawLast, Own, J, 0, Dt)/M); } }
			for (int S = 0; S < 2; ++S) { Dip = std::max(Dip, std::min(9., Own.B[Of(Foot, S)].T.Z)-P.B[Of(Foot, S)].T.Z); }
			Last = P; RawLast = Own; if (I == 59) { Left = 0.; for (int B = 0; B < Count; ++B) { Left = std::max(Left, (P.B[B].T-Own.B[B].T).Size()); } }
		}
		Held = Late*Dt;
	};
	double Most, Raw, Left, Dip, Held;
	Leap(In, Most, Raw, Left, Dip, Held, false);
	Say(Raw > 2., "without it both limbs leap"); Say(Most <= 1.01, "with it no joint is faster than a joint gets"); Say(Left < .1, "and all of them arrive"); Say(Held > .1 && Held < .45, "in less than half a second"); Say(Dip < 1.6, "no boot through the ground");
	Leap(In, Most, Raw, Left, Dip, Held, true);
	Say(Most <= 1.01 && Left < .1, "up from the ground as well");
	{
		FGuard::FSay Hit = In; Hit.Rush = 1.; double Quick; Leap(Hit, Most, Raw, Left, Dip, Quick, false); double Calm; Leap(In, Most, Raw, Left, Dip, Calm, false);
		Say(FGuard::Most(JNeck, Hit) > 1000. && FGuard::Most(JShoulder, Hit) > 1300. && Quick <= Calm, "what is fast on purpose may be faster");
	}
	{
		// Their weight has them: only looked at, whatever they do.
		FGuard G; FGuard::FSay Loose = In; Loose.bLoose = true; bool bSame = true;
		for (int I = 0; I < 30; ++I) { FPose P = Stands(); Turn(P, Of(Upper, 1), FQ::Of({I%2 ? 1.5 : 0., 0., 0.})); const FPose Own = P; G.Solve(P, Here, Loose); bSame &= !std::memcmp(&P, &Own, sizeof(P)); }
		Say(bSame, "falling by weight stays as it is");
	}
	{
		// A source that leaps to and fro in every frame: nobody follows it, and once it stops the limb is there at once.
		FGuard G; double Off = 0.;
		for (int I = 0; I < 90; ++I) { FPose P = Stands(); if (I < 60 && I%2) { Turn(P, Of(Upper, 0), FQ::Of({1.5, 0., 0.})); } const FPose Own = P; G.Solve(P, Here, In); if (I > 75) { Off = std::max(Off, (P.B[Of(Hand, 0)].T-Own.B[Of(Hand, 0)].T).Size()); } }
		Say(Off < .1 && !G.Busy(), "it lets go once the source is at peace");
	}
	{
		// The right hand held back takes the left one on the weapon with it.
		FGuard G; FGuard::FSay Both = In; Both.Link = 1.; double Off = 0., Never = 0.;
		for (int I = 0; I < 60; ++I)
		{
			FPose P = Stands(); const double A = I < 20 ? .5 : 1.35; for (int S = 0; S < 2; ++S) { Turn(P, Of(Upper, S), FQ::Of({A, 0., 0.})); Turn(P, Of(Lower, S), FQ::Of({.8, 0., 0.})); }
			const FPose Own = P; const bool bHeld = G.Solve(P, Here, Both); Never += bHeld;
			Off = std::max(Off, (P.B[Of(Hand, 1)].To(P.B[Of(Hand, 0)]).T-Own.B[Of(Hand, 1)].To(Own.B[Of(Hand, 0)]).T).Size());
		}
		std::printf("     the grip %.1f cm open at most, held in %.0f frames\n", Off, Never); Say(Off < 8. && Never > 0., "the left hand stays by the weapon");
	}
	{
		// Another body in place of the first goes on from how that stood.
		FGuard G; FPose Old = Stands(); Turn(Old, Of(Upper, 0), FQ::Of({1.6, 0., 0.})); G.From(Old, Here); FPose P = Stands(); G.Solve(P, Here, In);
		Say(Rate(Old, P, JShoulder, 0, Dt) <= FGuard::Most(JShoulder, In)*1.01, "a new body goes on from the old one");
	}
	{
		// Whoever is played: the arms go with the mouse, however fast; a leg that leaps is still caught.
		FGuard G; FGuard::FSay Played = In; Played.bLegsOnly = true; bool bArms = true; int Legs = 0;
		for (int I = 0; I < 40; ++I)
		{
			FPose P = Stands(); Turn(P, Of(Upper, 1), FQ::Of({I%2 ? 1.2 : 0., 0., 0.})); Turn(P, Of(Upper, 0), FQ::Of({I%3 ? 1. : 0., 0., 0.})); if (I >= 20) { Turn(P, Of(Thigh, 0), FQ::Of({1.2, 0., 0.})); }
			const FPose Own = P; G.Solve(P, Here, Played); Legs += std::memcmp(&P.B[Of(Thigh, 0)], &Own.B[Of(Thigh, 0)], sizeof(P.B[0])) != 0;
			for (const int S : {0, 1}) { for (const int B : {Collar, Upper, Lower, Hand}) { bArms &= (P.B[Of(B, S)].T-Own.B[Of(B, S)].T).Size() < 1.e-6 && (P.B[Of(B, S)].R.Inv()*Own.B[Of(B, S)].R).Unit().Vec().Size() < 1.e-6; } }
		}
		Say(bArms && Legs > 2 && Legs < 12, "the player's arms are where they were put, and a leg is still caught");
	}
	std::printf("%s\n", Bad ? "FAILED" : "all right"); return Bad;
}
