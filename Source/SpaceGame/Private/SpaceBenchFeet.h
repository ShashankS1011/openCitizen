#pragma once

#include "SpaceBench.h"

// Contacts measured in the four MH_int_sit_bench takes. The actor can
// approach from a shorter distance and a different angle than the performer.
// Map each plant into the seat frame at its touchdown, then keep
// that patch of ground still while the pelvis and heel turn over the toe.
namespace SpaceBench
{
	inline FFeet Footsteps(const FState& State,const FSample& P)
	{
		if (!P.Active) { return {}; }
		const double F = State.Clock;
		const double S = State.Scale;
		constexpr double Rad = .017453292519943295;
		if (State.Swivelling())
		{
			// Four short steps round the stool, the leading boot first. Each
			// stays where it lands until the body has turned past it.
			const double From=State.Mode==FState::EMode::TurnIn ? State.Turned : 0., To=State.Turned-From, U=State.Swivel;
			const auto Boot = [&](bool Right)
			{
				const bool Leads=Right==(To>From);
				double Angle=From, Lift=0.;
				for (int I=0; I<2; ++I)
				{
					const double T=std::clamp((U-(Leads ? .02 : .25)-.47*I)/.225,0.,1.);
					Angle+=(To-From)*.5*Ease(.03,.95,T);
					Lift+=4.6*Ease(0.,.5,T)*Ease(0.,.5,1.-T);
				}
				const double Off=Angle-P.Swing, C=std::cos(Rad*Off), S1=std::sin(Rad*Off), X=53.6, Y=Right ? 16.4 : -16.4;
				return FSole{C*X-S1*Y,S1*X+C*Y,1.50+Lift,std::clamp(Off,-32.,32.)};
			};
			return {Boot(false),Boot(true),true};
		}
		const FMark Body = FState::Rotate(P.Root,-P.Swing);
		// Outside the measured approaches, preserve the recorded step
		// until both feet reach the common sitting pose. An unusual slot
		// can still use its original stand animation independently.
		if (P.Rising)
		{
			if (State.Exit.Fwd/S<58. || State.Exit.Fwd/S>109. || std::abs(State.Exit.Side/S)>5.
				|| std::abs(State.Exit.Up/S)>4.5) { return {}; }
		}
		else if (F<118.)
		{
			const double X=State.Initial.Fwd/S, Y=std::abs(State.Initial.Side)/S;
			const double ToBench=std::atan2(-State.Initial.Side,-State.Initial.Fwd)/Rad;
			if (std::abs(std::remainder(State.Initial.Yaw-ToBench,360.))>13.
				|| std::abs(State.Initial.Up/S)>4.5) { return {}; }
			if (State.Entry==EEntry::Centre)
			{
				if (X<53. || X>184. || std::abs(State.Initial.Side)>24. || std::abs(State.Initial.Yaw-180.)>26.) { return {}; }
			}
			else if (X<56. || X>107. || Y>106. || std::abs(State.Initial.Yaw)<79.) { return {}; }
		}
		const auto Turn = [](double Degrees,double X,double Y)
		{
			const double C = std::cos(Rad*Degrees), T = std::sin(Rad*Degrees);
			return FSole{C*X-T*Y,T*X+C*Y};
		};
		const auto Standing = [&](bool Right,const FMark& Root)
		{
			const auto Toe = Turn(Root.Yaw,Right ? 6. : 17.4,Right ? 19.35 : -17.5);
			return FSole{Root.Fwd/S+Toe.Fwd,Root.Side/S+Toe.Side};
		};
		const auto Fixed = [&](double Frame,double X,double Y)
		{
			const auto Root = State.Approach(Frame);
			const auto Begin = State.Approach(State.First);
			const double Align = 1.-Ease(State.First,State.Entry==EEntry::Centre ? 65. : 74.,Frame);
			const auto D = Turn((State.Initial.Yaw-Begin.Yaw)*Align,X-Root.Fwd/S,Y-Root.Side/S);
			return FSole{std::max(35.,D.Fwd+(Root.Fwd+(State.Initial.Fwd-Begin.Fwd)*Align)/S),
				D.Side+(Root.Side+(State.Initial.Side-Begin.Side)*Align)/S};
		};
		const auto Step = [&](FSole& Foot,FSole To,double A,double B)
		{
			if (F<=A || B<=A) { return; }
			if (F>=B) { Foot=To; return; }
			const double T=(F-A)/(B-A);
			const double Move=Ease(.105,.895,T);
			const double Dist=std::hypot(To.Fwd-Foot.Fwd,To.Side-Foot.Side);
			const double Lift=std::min(10.,5.4+.08*Dist)*Ease(.2,3.,Dist)*Ease(0.,.235,T)*Ease(0.,.235,1.-T);
			Foot={Foot.Fwd+(To.Fwd-Foot.Fwd)*Move,Foot.Side+(To.Side-Foot.Side)*Move,Lift};
		};
		constexpr FSole RestL{53.6,-16.4}, RestR{53.6,16.4};
		FSole L=RestL,R=RestR;
		if (P.Rising)
		{
			// Brace one boot ahead of the hips. Step through with
			// the other as soon as the weight clears the cushion.
			Step(R,{std::clamp(State.Exit.Fwd/S-18.,66.5,75.),17.4},15.,29.);
			Step(L,Standing(false,State.Exit),53.,68.);
			Step(R,Standing(true,State.Exit),68.,79.);
		}
		else if (F<118.)
		{
			const double Start=State.First;
			L=Standing(false,State.Initial);
			R=Standing(true,State.Initial);
			if (State.Entry==EEntry::Centre)
			{
				double Plant=Start;
				if (Start<12.)
				{
					Plant=std::max(Start+6.,12.);
					Step(L,Fixed(Plant,122.,9.),Start,Plant);
				}
				if (Start<25.)
				{
					const double Land=std::max(Plant+7.,28.);
					Step(R,Fixed(Land,72.,-17.),Plant,Land);
					Plant=Land;
				}
				const auto Left=Fixed(41.,64.,19.);
				Step(L,{std::clamp(Left.Fwd,63.,78.),std::clamp(Left.Side,16.,31.)},Plant,43.);
				Step(R,{34.,18.},43.,55.);
				Step(L,{46.,-17.},55.,68.);
			}
			else if (State.Entry==EEntry::Right)
			{
				double Plant=Start;
				if (Start<25.)
				{
					Plant=std::max(Start+6.,22.);
					auto Swing=Fixed(28.,58.,54.);
					Swing.Fwd=std::min(Swing.Fwd,State.Initial.Fwd/S-14.);
					Swing.Side=std::clamp(Swing.Side,48.,54.);
					Step(L,Swing,Start,Plant);
				}
				if (Start<30.)
				{
					const double Launch=Plant;
					Plant=std::max(Plant+8.,31.);
					auto Brace=Fixed(38.,82.,15.);
					Brace.Fwd=std::max(Brace.Fwd,76.);
					Brace.Side=std::clamp(Brace.Side,18.,27.);
					Step(R,Brace,Launch,Plant);
				}
				const auto Left=Fixed(47.,41.,-17.);
				Step(L,{std::clamp(Left.Fwd+7.,39.,72.),-15.},Plant,49.);
				Step(R,{45.,19.},49.,62.);
				Step(L,{41.,-16.},62.,74.);
			}
			else
			{
				double Plant=Start;
				if (Start<33.)
				{
					Plant=std::max(Start+7.,26.);
					auto Brace=Fixed(33.,47.,-41.);
					Brace.Fwd=std::max(37.,std::min(Brace.Fwd,State.Initial.Fwd/S-28.));
					Brace.Side=std::max(-62.,Brace.Side-8.*(1.-Ease(18.,25.,Start)));
					Step(R,Brace,Start,Plant);
				}
				const auto Left=Fixed(45.,71.,-5.);
				Step(L,{std::max(Left.Fwd,68.),-5.},Plant,44.);
				Step(R,{40.,17.},44.,58.);
				Step(L,{44.,-16.},58.,71.);
			}
			// Settle one foot at a time after the cushion takes the load.
			Step(L,RestL,91.,104.);
			Step(R,RestR,104.,118.);
		}
		const auto Local = [&](FSole Toe)
		{
			auto Out=Turn(-Body.Yaw,Toe.Fwd-Body.Fwd/S,Toe.Side-Body.Side/S);
			const double Ground=P.Rising ? Ease(70.,80.,F) : 1.-Ease(State.First,State.First+10.,F);
			Out.Height=1.50+.94*Ground+Toe.Height-Body.Up/S;
			return Out;
		};
		return {Local(L),Local(R),true};
	}

	// At heel-off, solve the smallest downward ankle-to-ball angle
	// that keeps the leg in reach without moving the planted forefoot.
	// Fore is the component of the ball-to-hip vector toward the heel.
	inline double Roll(double Fore,double Up,double SpanSq,double Foot,double Leg,double Original)
	{
		const double Plane=std::hypot(Fore,Up);
		const double Projection=(SpanSq+Foot*Foot-Leg*Leg)/(2.*Foot);
		const double Reach=std::atan2(Up,Fore)-std::acos(std::clamp(Projection/std::max(.01,Plane),-1.,1.));
		return std::clamp(std::max(Reach,Original),.454,1.10);
	}
}
