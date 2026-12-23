#pragma once

#include "SpaceBodyFeet.h"

/**
 * The hips go round no faster than somebody throws them. The clips for going sideways hold them a quarter turn from those for going ahead, and
 * one gave way to the other within four frames, often while the body turned as well: people whirled. Hips held back stay behind for a moment and
 * come after; the back takes up the difference, so chest, arms and weapon are where they were, and so are the feet. No engine types: see SpaceBodyRig.h.
 */
namespace SpaceBody
{
	struct FRound
	{
		static constexpr double Fastest = 480./57.29578, Far = .75;
		bool bFresh = true;
		double Off = 0.; // (how far the hips shown are round from those that come in)

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = In.Dt;
			const FV Left = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T, Front = FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}.Unit().Turn({0., 1., 0.}), Up = FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}.Unit().Turn({0., 0., 1.});
			const double Own = std::atan2(Left.Y, Left.X), Turned = std::atan2(Up.Dot(Faced.Cross(Front)), Faced.Dot(Front)), By = Wrap(Own-Was+Turned);
			const bool bStarts = bFresh || Dt <= 0. || Dt > .1 || In.bDead || In.bOther || In.bAir || In.Seated > .02f || std::abs(By) > 1.4;
			Was = Own; Faced = Front; bFresh = false;
			if (bStarts) { Off = 0.; return; }
			const double Can = Fastest*Dt, Goes = std::clamp(By-Off*(1.-std::exp(-12.*Dt)), -Can, Can);
			Off = std::clamp(Off+Goes-By, -Far, Far);
			if (std::abs(Off) < .004) { Off = 0.; return; }
			const FX Feet[2] = {P.B[Of(Foot, 0)], P.B[Of(Foot, 1)]};
			const FPose Raw = P; const auto Round = [](double A) { return FQ::Of(FV{0., 0., A}); };
			P.B[Pelvis].R = (Round(Off)*Raw.B[Pelvis].R).Unit();
			for (int I = Spine1; I <= Spine5; ++I) { P.B[I] = {(Round(Off*(5-I)/5.)*Raw.B[I].R).Unit(), P.B[I-1].At(Raw.B[I-1].Local(Raw.B[I].T))}; }
			const FV Shift = P.B[Spine5].T-Raw.B[Spine5].T;
			for (int I = Neck1; I < Count; ++I) { if (I < SideL || (I-SideL)%PerSide < Thigh) { P.B[I].T += Shift; } }
			for (int S = 0; S < 2; ++S)
			{
				for (int I = Of(Thigh, S); I <= Of(Ball, S); ++I) { P.B[I] = P.B[Pelvis]*Raw.B[Pelvis].To(Raw.B[I]); }
				FFeet::LayLeg(P, S, Feet[S]);
			}
		}

	private:
		static double Wrap(double A) { while (A > 3.14159265) { A -= 6.2831853; } while (A < -3.14159265) { A += 6.2831853; } return A; }
		double Was = 0.; FV Faced{0., 1., 0.};
	};
}
