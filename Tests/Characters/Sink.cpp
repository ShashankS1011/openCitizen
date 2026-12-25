// clang++ -std=c++20 -I Source/SpaceGame/Public Tests/Characters/Sink.cpp -o /tmp/sink && /tmp/sink
#include "SpaceBodySink.h"
#include <cstdio>
#include <cstring>
using namespace SpaceBody;
static int Bad = 0;
static void Say(bool bOk, const char* What) { std::printf("%s %s\n", bOk ? "ok  " : "FAIL", What); Bad += !bOk; }

/** Somebody whose hips are so high, feet flat on the ground, the trunk so far forward. */
static FPose Stands(double Hips, double Lean = 0.)
{
	FPose P; const auto Put = [&](int I, FV At) { P.B[I] = {FQ{}, At}; };
	const FQ L = FQ::Of({-Lean, 0., 0.}); const FV H{0., 0., 88.};
	Put(Pelvis, H); for (int I = Spine1; I <= Head; ++I) { P.B[I] = {L, H+L.Turn({0., 0., 7.*(I-Spine1+1)})}; }
	for (int S = 0; S < 2; ++S)
	{
		const double X = S ? -1. : 1.; const auto On = [&](FV V) { return H+L.Turn(V-H); };
		for (int I = SideL+S*PerSide; I < SideL+(S+1)*PerSide; ++I) { P.B[I] = {L, On({X*20., 6., 71.})}; }
		P.B[Of(Collar, S)] = {L, On({X*3., 0., 133.})}; P.B[Of(Upper, S)] = {L, On({X*18., 0., 135.})}; P.B[Of(Lower, S)] = {L, On({X*20., -2., 108.})}; P.B[Of(Hand, S)] = {L, On({X*20., 4., 83.})};
		Put(Of(Thigh, S), {X*9., 0., 85.}); Put(Of(Calf, S), {X*9., 3., 46.}); Put(Of(Foot, S), {X*9., -2., 8.}); Put(Of(Ball, S), {X*9., 11., 2.});
	}
	const FX Feet[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
	for (FX& B : P.B) { B.T.Z += Hips-88.; }
	for (int S = 0; S < 2; ++S) { FFeet::LayLeg(P, S, Feet[S]); }
	return P;
}

int main()
{
	const double Dt = 1./30.; FSink::FSay In; In.Dt = Dt;
	{
		// A walk's rise and fall, and a slow way down: every bit stays.
		FSink K; bool bSame = true;
		for (int I = 0; I < 200; ++I) { FPose P = Stands(I < 100 ? 85.+2.5*std::sin(I*Dt*12.) : 85.-45.*Ease((I-100)*Dt/.75)); const FPose Own = P; K.Solve(P, In); bSame &= !std::memcmp(&P, &Own, sizeof P); }
		Say(bSame && K.Times == 0, "whoever goes no faster than people is not touched, to the bit");
	}
	struct FSeen { double Fast = 0., Raw = 0., From = -1., Till = -1., Foot = 0., Left = 0., Jerk = 0., There = 1.; };
	const auto Goes = [&](double A, double B, double Takes, const FSink::FSay& Told)
	{
		FSink K; FSeen Is; double Was = A, RawWas = A, V = 0.;
		for (int I = 0; I < 60; ++I)
		{
			const double U = Ease((I-10)*Dt/Takes), Z = Mix(A, B, U); FPose P = Stands(Z, .5*U); const FPose Own = P; K.Solve(P, Told);
			const double At = P.B[Pelvis].T.Z, Now = (At-Was)/Dt; Is.Fast = std::max(Is.Fast, std::abs(Now)); Is.Raw = std::max(Is.Raw, std::abs(Z-RawWas)/Dt); Is.Jerk = std::max(Is.Jerk, std::abs(Now-V));
			if (Is.From < 0. && std::abs(At-A) > .02*std::abs(B-A)) { Is.From = I*Dt; } if (std::abs(B-At) > .02*std::abs(B-A)) { Is.Till = (I+1)*Dt; }
			for (int S = 0; S < 2; ++S) { Is.Foot = std::max(Is.Foot, (P.B[Of(Foot, S)].T-Own.B[Of(Foot, S)].T).Size()); }
			if (I == 14) { Is.There = K.There(); }
			Was = At; RawWas = Z; V = Now; if (I == 59) { for (int J = 0; J < Count; ++J) { Is.Left = std::max(Is.Left, (P.B[J].T-Own.B[J].T).Size()); } }
		}
		return Is;
	};
	for (const bool bUp : {false, true})
	{
		const FSeen Is = Goes(bUp ? 38. : 86., bUp ? 86. : 38., .13, In); const double Took = Is.Till-Is.From;
		std::printf("     %s: %.2f s, at most %.0f cm/s (as it came: %.0f), %.0f cm/s more or less in a frame\n", bUp ? "up" : "down", Took, Is.Fast, Is.Raw, Is.Jerk);
		Say(Is.Raw > 400., "as it comes the hips fly"); Say(Is.Fast < 146., "shown, they go as fast as captured ones");
		Say(Took > .38 && Took < .6, "and take .4 to .6 s"); Say(Is.Left < .01, "and arrive to the bit"); Say(Is.Foot < .1, "on feet that stay where they are"); Say(Is.There < .6, "and it is known that they are not there yet");
	}
	{
		FSink::FSay Told = In; Told.Rush = 1.; Say(Goes(86., 38., .13, Told).Fast > 400., "a blow is as fast as it is"); Told.Rush = 0.; Told.Duck = 1.; const FSeen Is = Goes(86., 38., .13, Told); std::printf("     ducking: %.2f s\n", Is.Till-Is.From); Say(Is.Till-Is.From < .36, "and ducking takes .3 s");
	}
	{
		// Down, and up again before they are down: no jump, and they still arrive.
		FSink K; double Was = 86., Fast = 0., Left = 9.;
		for (int I = 0; I < 90; ++I) { const double Z = Mix(86., 38., Ease((I-10)*Dt/.13)-Ease((I-18)*Dt/.13)+Ease((I-30)*Dt/.13)); FPose P = Stands(Z); K.Solve(P, In); Fast = std::max(Fast, std::abs(P.B[Pelvis].T.Z-Was)/Dt); Was = P.B[Pelvis].T.Z; Left = std::abs(Was-Z); }
		Say(Fast < 181. && Left < .01, "called back on the way they turn round without a jump");
	}
	{
		// Up and off at a run, the back already turning as fast as the pose lets it: what was kept back does not come on top. And a blast on the way up: the height does not leap.
		const auto Back = [](const FPose& P) { return (P.B[Pelvis].R.Inv()*P.B[Spine5].R).Unit(); };
		double Fast = 0., Leap = 0., Left = 9.; FSink K; FPose Was = Stands(40.);
		for (int I = 0; I < 60; ++I)
		{
			FPose P = Stands(Mix(40., 86., Ease((I-5)*Dt/.13))); const double A = std::min(std::max(0, I-5)*Dt*370., 110.)/57.29578;
			for (int J = 1; J < Count; ++J) { if (J <= Head || (J-SideL)%PerSide < Thigh) { const FQ R = FQ::Of({0., 0., A*std::min(J, 5)/5.}); P.B[J].R = (R*P.B[J].R).Unit(); } }
			const FPose Own = P; FSink::FSay Told = In; Told.Speed = I*12.; K.Solve(P, Told); Fast = std::max(Fast, (Back(Was).Inv()*Back(P)).Unit().Vec().Size()*57.29578/Dt); Left = (P.B[Head].T-Own.B[Head].T).Size(); Was = P;
		}
		std::printf("     running off, the back turns at %.0f degrees a second at most\n", Fast); Say(Fast < 400. && Left < .1, "the back closes up without a jerk, and arrives");
		FSink B; double At = 40.;
		for (int I = 0; I < 30; ++I) { FPose P = Stands(Mix(40., 86., Ease((I-5)*Dt/.13))); FSink::FSay Told = In; Told.bOff = I > 8; B.Solve(P, Told); Leap = std::max(Leap, std::abs(P.B[Pelvis].T.Z-At)); At = P.B[Pelvis].T.Z; }
		std::printf("     taken over on the way: %.0f cm in one frame at most\n", Leap); Say(Leap < 22. && std::abs(At-86.) < .01, "taken over on the way up they do not leap, and arrive");
	}
	{
		// Up at the very moment they come over into the squat they are nearly down in: they go up from where they are, and do not first sink back to the way they had left. (Filmed: at 97 cm, back to 63, up to 94.)
		double Sinks = 0., Left = 9.;
		for (int Up = 14; Up < 40; ++Up) // (still on the way down at 14: they get there first)
		{
			FSink K; double Low = 999., High = 0.;
			for (int I = 0; I < 100; ++I)
			{
				const double Z = Mix(86., 38., Ease((I-3)*Dt/.13)-Ease((I-Up)*Dt/.2)); FPose P = Stands(Z); FSink::FSay Told = In; Told.Speed = I > Up ? std::min(430., (I-Up)*22.) : 0.; K.Solve(P, Told); const double At = P.B[Pelvis].T.Z;
				if (I > Up) { if (High > Low+4.) { High = std::max(High, At); Sinks = std::max(Sinks, High-At); } else if (At < Low) { Low = High = At; } else { High = std::max(High, At); } } Left = std::abs(At-Z);
			}
		}
		std::printf("     called up on the last bit of the way down, they sink back by %.1f cm at most\n", Sinks); Say(Sinks < 1.5 && Left < .01, "called up again they rise from where they are");
	}
	{
		// Up into a run whose hips are lower again by the time they get there (as recorded): they do not race over the height the pose had in between.
		const double High[] = {41., 41.6, 47.5, 60.1, 77.3, 91.8, 95.4, 99., 102.2, 103.9, 103.6, 102.8, 101.9, 100., 97.4, 95.6, 94.5, 93.3, 92., 91.1, 90.2, 90.2, 90.2, 90.2, 90.2, 90.2, 90.2, 90.2, 90.2, 90.2}; FSink K; double Most = 0., Was = 41.;
		for (int I = -10; I < 30; ++I) { const double Z = High[std::max(I, 0)]; FPose P = Stands(Z); FSink::FSay Told = In; Told.Speed = std::min(430., std::max(0, I)*20.); Told.Dive = Ease(200., 300., Told.Speed); K.Solve(P, Told); Most = std::max(Most, std::abs(P.B[Pelvis].T.Z-Was)); Was = P.B[Pelvis].T.Z; }
		std::printf("     up into a run: %.1f cm in one frame at most\n", Most); Say(Most < 6.7, "they come up into a run without a leap over it");
	}
	{
		// Their own place leaps at every edge and the hips against it: level in the world, they stay as they come. And a slope is no edge.
		FSink K; double Off = 0., Base = 0.;
		for (int I = 0; I < 120; ++I)
		{
			const double Now = (I/12)%2 ? 7. : 0., Z = 95.-Now; FPose P = Stands(Z); FSink::FSay Told = In; Told.Speed = 380.; Told.Dive = 1.; Told.Base = Now-Base; Base = Now; K.Solve(P, Told); Off = std::max(Off, std::abs(P.B[Pelvis].T.Z-Z));
		}
		std::printf("     running over edges, the hips are %.1f cm off at most\n", Off); Say(Off < .01, "running over edges they are left alone");
		FSink D; Off = 0.; for (int I = 0; I < 90; ++I) { FPose P = Stands(92.); FSink::FSay Told = In; Told.Speed = 380.; Told.Dive = 1.; Told.Base = I > 5 ? -7. : 0.; D.Solve(P, Told); Off = std::max(Off, std::abs(P.B[Pelvis].T.Z-92.)); }
		std::printf("     down a steep slope they are %.1f cm off at most\n", Off); Say(Off < 3., "and so they are down a slope");
	}
	{
		// The weapon comes down from the shoulder and swings to another aim while the hips are still on their way: it points where it should now, not where it did.
		FSink K; double Off = 0., Looks = 0., Rides = 0., Behind = 0.;
		for (int I = 0; I < 60; ++I)
		{
			const double T = Ease((I-3)*Dt/.15); FPose P = Stands(Mix(86., 40., T)); const FQ Aim = FQ::Of({0., 0., 1.*T});
			for (int S = 0; S < 2; ++S) { ReachTo(P, S, {(Aim*P.B[Of(Hand, S)].R).Unit(), P.B[Of(Upper, S)].T+FV{S ? 8. : -8., 34., Mix(4., -14., T)}}); } P.B[Head].R = (FQ::Of({0., 0., .4*T})*P.B[Head].R).Unit();
			const FPose Due = P; FSink::FSay Told = In; Told.Armed = 1.; K.Solve(P, Told); Behind = std::max(Behind, std::abs(P.B[Pelvis].T.Z-Due.B[Pelvis].T.Z));
			for (int S = 0; S < 2; ++S) { const int H = Of(Hand, S); Off = std::max(Off, (Due.B[H].R.Inv()*P.B[H].R).Unit().Vec().Size()*57.3); }
			Rides = std::max(Rides, ((P.B[Of(Hand, 1)].T-P.B[Of(Hand, 0)].T)-(Due.B[Of(Hand, 1)].T-Due.B[Of(Hand, 0)].T)).Size()); Looks = std::max(Looks, (Due.B[Head].R.Inv()*P.B[Head].R).Unit().Vec().Size()*57.3);
		}
		std::printf("     the hips up to %.0f cm behind: the weapon %.1f degrees off its aim at most, one hand against the other %.1f cm, the head %.1f degrees\n", Behind, Off, Rides, Looks);
		Say(Behind > 15. && Off < 2. && Rides < 1. && Looks < 3., "a weapon points where it is aimed all the way down");
	}
	std::printf(Bad ? "%d wrong\n" : "all right\n", Bad); return Bad != 0;
}
