#pragma once

#include "SpaceBodyRig.h"

// Weight. A clip or a solved pose knows nothing of how the body came to be moving: here it leans into a turn, carries on over its feet
// when it stops, lets the arms swing out what is left, has forearm and hand trail a little behind what moves them, and turns the head
// first. Springs on the pose, so somebody who stands still is still. No engine types: Tools/qa/body runs it on recorded poses.
namespace SpaceBody
{
	/** Everything that hangs from a bone goes with it. */
	inline void TurnFrom(FPose& P, int Bone, const FQ& Q)
	{
		const FV O = P.B[Bone].T;
		const auto Go = [&](int From, int To) { for (int I = From; I <= To; ++I) { P.B[I] = {(Q*P.B[I].R).Unit(), O+Q.Turn(P.B[I].T-O)}; } };
		if (Bone > Head) { const int Side = (Bone-SideL)/PerSide; Go(Bone, Of(Pinky3, Side)); return; }
		Go(Bone, Head);
		if (Bone <= Spine5) { Go(Of(Collar, 0), Of(Pinky3, 0)); Go(Of(Collar, 1), Of(Pinky3, 1)); }
	}

	/** Something on a spring: Hz how stiff, Damp under 1 swings past. */
	struct FSway
	{
		FV At, Speed;
		void Go(const FV& Goal, double Hz, double Damp, double Dt)
		{
			const double W = 6.283185*Hz; const int N = std::max(1, int(std::ceil(Dt/.0175))); const double H = Dt/N;
			for (int I = 0; I < N; ++I) { Speed += ((Goal-At)*(W*W)-Speed*(2.*Damp*W))*H; At += Speed*H; }
		}
	};
	struct FTrail
	{
		FQ At; FV Speed;
		/** How far it is behind, as a turn on top of the goal. */
		FV Go(const FQ& Goal, double Hz, double Damp, double Dt)
		{
			const double W = 6.283185*Hz; const int N = std::max(1, int(std::ceil(Dt/.0175))); const double H = Dt/N;
			for (int I = 0; I < N; ++I) { const FV Off = (Goal*At.Inv()).Vec(); Speed += (Off*(W*W)-Speed*(2.*Damp*W))*H; At = (FQ::Of(Speed*H)*At).Unit(); }
			return (At*Goal.Inv()).Vec();
		}
	};

	class FWeight
	{
	public:
		bool bFresh = true;
		double Own = 0.; // -1 to 1: how loosely this person moves
		double Ahead = 0.; // rad to their right: what they are about to turn to, still ahead of the body and not yet looked at

		void Solve(FPose& P, const FInput& In)
		{
			const FQ Faces{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]};
			const FV Place{In.World[0], In.World[1], In.World[2]};
			if (bFresh || In.bDead || In.bOther || In.bAir || In.Dt <= 0.f || In.Dt > .3f) { Begin(P, In, Faces, Place); return; }
			const double Dt = In.Dt;
			// How they move over the floor: by where they went, unless the floor itself is under way (a ship).
			const FQ Round = Before.Inv()*Faces;
			const double Yaw = std::clamp(Round.Vec().Z, -.35, .35);
			FV Went = Faces.Inv().Turn(Place-Was)*(1./Dt); Went.Z = 0.;
			const double Pace = In.Speed;
			const FV Going = std::abs(Went.Size()-Pace) < 25.+.25*Pace ? Went : FV{0., Pace, 0.};
			Before = Faces; Was = Place;
			const FQ Back = FQ::Of({0., 0., -Yaw});
			Motion.At = Back.Turn(Motion.At); Motion.Speed = Back.Turn(Motion.Speed);
			Motion.Go(Going, 2.4, 1., Dt);
			const FV Pull = Motion.Speed.Capped(620.)*(1./981.); // in g, on their own directions
			Spin += (Yaw/Dt-Spin)*(1.-std::exp(-Dt*11.));

			const double Calm = Ease(std::max({double(In.Aim), .85*In.Cover, double(In.Seated), double(In.Kneel)}));
			const double Bound = std::max(In.Hold[0], In.Hold[1]);
			Free += ((1.-Calm)-Free)*(1.-std::exp(-Dt*(1.-Calm < Free ? 20. : 5.)));

			// The trunk: over into a turn, forward to set off and, carried on by its own weight, forward again to stop.
			const FV Over{.42*Pull.X, .20*std::abs(Pull.Y), 0.};
			Trunk.Go(Over.Capped(.10), 1.35, .52, Dt);
			const FV Lean = Trunk.At.Capped(.12)*(Free*(1.-Bound));
			const FV Bend{-Lean.Y, Lean.X, 0.};
			if (Bend.Size() > .0006)
			{
				static const double Share[4] = {.30, .28, .24, .18};
				for (int I = 0; I < 4; ++I) { TurnFrom(P, Spine1+I, FQ::Of(Bend*Share[I])); }
				TurnFrom(P, Neck1, FQ::Of(Bend*-.40)); TurnFrom(P, Head, FQ::Of(Bend*-.32));
			}
			// The head goes into a turn before the shoulders do.
			// (At rest the eyes go to what they turn to and stay on it, while the body comes round underneath; on the way somewhere, into the bend.)
			const double Rest = 1.-Ease(15., 70., Pace);
			Look.At.Z -= Yaw*Rest;
			Look.Go({0., 0., Mix(std::clamp(Spin*.17, -.36, .36), std::clamp(Ahead, -.75, .75), Rest)}, 2.2, 1., Dt);
			Look.At.Z = std::clamp(Look.At.Z, -.8, .8);
			const double Aside = Look.At.Z*Free*(In.bOwnEyes ? 0. : 1.);
			if (std::abs(Aside) > .001)
			{
				// (And the shoulders a little before the hips.)
				TurnFrom(P, Spine3, FQ::Of({0., 0., .14*Aside*(1.-Bound)})); TurnFrom(P, Neck1, FQ::Of({0., 0., .28*Aside})); TurnFrom(P, Neck2, FQ::Of({0., 0., .26*Aside})); TurnFrom(P, Head, FQ::Of({0., 0., .32*Aside}));
			}

			for (int Side = 0; Side < 2; ++Side)
			{
				FArm& A = Arm[Side];
				const double Loose = Free*std::clamp(1.-std::max({double(In.Hold[Side]), double(In.Link), double(In.OnBody[Side]), .75*In.Armed}), 0., 1.);
				A.Loose += (Loose-A.Loose)*(1.-std::exp(-Dt*7.));
				// (What is held stays exactly where it is held, however late this comes to know of it.)
				const double Now = A.Loose*std::clamp(1.-std::max(double(In.Hold[Side]), std::min(1., 2.5*In.Link)), 0., 1.);
				// What hangs from the shoulder swings on when the shoulder stops. (Both arms at once but never quite together.)
				const FV Off = Pull*-.42;
				A.Swing.Go(FV{Off.X*.6, Off.Y, 0.}.Capped(.22), 1.12*(1.+.10*Own+(Side ? .05 : -.05)), .40, Dt);
				const FV S = A.Swing.At.Capped(.24)*Now;
				if (S.Size() > .0006)
				{
					const FV R{S.Y, -S.X*(S.X*(Side ? -1. : 1.) > 0. ? 1. : .25), 0.}; // (away from the ribs freely, against them hardly)
					TurnFrom(P, Of(Upper, Side), FQ::Of(R)); TurnFrom(P, Of(Lower, Side), FQ::Of(R*.35));
				}
				// Forearm and hand trail what moves them, and settle after it.
				const double Light = In.Item[Side] ? .35 : 1.;
				const FV Fore = A.Fore.Go(P.B[Of(Lower, Side)].R, 4.6, .62, Dt).Capped(.16);
				const FV Palm = A.Palm.Go(P.B[Of(Hand, Side)].R, 3.5+.4*Own, .52, Dt).Capped(.42);
				const double Give = Now*(1.-.5*In.bWalking);
				if (Give > .01)
				{
					TurnFrom(P, Of(Lower, Side), FQ::Of(Fore*(.55*Give)));
					TurnFrom(P, Of(Hand, Side), FQ::Of((Palm-Fore*.55)*(.62*Give*Light)));
				}
			}
		}

	private:
		struct FArm { FSway Swing; FTrail Fore, Palm; double Loose = 0.; };
		FSway Motion, Trunk, Look;
		FArm Arm[2];
		FQ Before; FV Was;
		double Spin = 0., Free = 0.;

		void Begin(const FPose& P, const FInput& In, const FQ& Faces, const FV& Place)
		{
			bFresh = false; Before = Faces; Was = Place; Spin = 0.;
			Motion = {{0., double(In.Speed), 0.}, {}}; Trunk = {}; Look = {};
			for (int S = 0; S < 2; ++S) { Arm[S] = {}; Arm[S].Fore.At = P.B[Of(Lower, S)].R; Arm[S].Palm.At = P.B[Of(Hand, S)].R; }
		}
	};
}
