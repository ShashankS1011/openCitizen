#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>

// Seat-facing frame in centimetres, with the floor directly below the
// cushion as origin. The actor, skeleton and viewer use the same clock.
namespace SpaceBench
{
	enum class EEntry : unsigned char { Centre, Left, Right };

	struct FMark
	{
		double Fwd = 0., Side = 0., Up = 0., Yaw = 0.;
	};

	struct FSole
	{
		// Local to the standing rig, in cm before mesh scale.
		double Fwd = 0., Side = 0., Height = 0.;
		// Degrees the boot points away from the body, positive to the right.
		double Yaw = 0.;
	};

	struct FFeet
	{
		FSole Left, Right;
		bool Active = false;
	};

	struct FSample
	{
		FMark Root;
		FFeet Feet;
		double ClipSeconds = 0.;
		double Weight = 0.;
		double Contact = 0.;
		double FootRest = 0.;
		double Lean = 0.;
		double EyeYaw = 0.;
		double KeepPitch = 0.;
		// How far round a stool the body still is from the seat's own facing.
		double Swing = 0.;
		bool Active = false;
		bool Rising = false;
		EEntry Entry = EEntry::Centre;
	};

	inline double Ease(double A,double B,double X)
	{
		const double T = std::clamp((X-A)/(B-A),0.,1.);
		return T*T*(3.-2.*T);
	}

	// The viewer can look down at their own hands once their weight
	// is on the cushion. Give up the extra 20 degrees during the rise.
	inline double LapView(double Desired,double NormalLimit,const FSample& P)
	{
		if (!P.Active) { return NormalLimit; }
		return NormalLimit+std::clamp(Desired-NormalLimit,-.34906585*Ease(0.,1.,P.Contact),0.);
	}

	struct FState
	{
		enum class EMode : unsigned char { None, Enter, TurnIn, Sit, TurnOut, Leave, Done };
		static constexpr double LastSitFrame = 123.;
		static constexpr double RiseFirst = 15.;
		static constexpr double RiseEnd = 80.;
		static constexpr double SitRate = 42., RiseRate = 45.;
		static constexpr double RiseDuration = (RiseEnd-RiseFirst)/RiseRate;

		// Every fifth frame from the root track of MH_int_sit_bench_sit_into_fwd.
		// The actor supplies root translation and heading after extraction.
		static constexpr double In[] = {197.8,175.65,155.04,135.92,118.27,102.04,87.18,73.65,61.42,
			50.43,40.65,32.04,24.55,18.15,12.78,8.41,5.,2.51,.89,.10,0.};
		static constexpr double Turn[] = {180.,180.,180.,180.,180.,179.93,171.92,153.04,126.70,
			96.27,65.17,36.79,14.52,1.75,0.};
		// Authored side approaches have different footfalls and descent
		// timing. In actor space the animation's +X points to the left.
		static constexpr double LeftSide[] = {-167.1,-148.4,-129.8,-111.6,-94.,-77.2,-61.5,-47.1,-34.1,-22.9,-13.7,-6.7,-2.,-.1,0.};
		static constexpr double LeftForward[] = {63.,61.2,56.4,49.4,40.8,31.5,22.2,13.6,6.6,1.8,0.};
		static constexpr double LeftYaw[] = {90.,86.1,74.5,58.,39.4,21.7,7.7,.5,0.};
		static constexpr double RightSide[] = {156.9,137.7,118.7,100.1,82.2,65.3,49.7,35.7,23.6,13.7,6.3,1.6,0.};
		static constexpr double RightForward[] = {63.,61.4,57.6,52.1,45.2,37.5,29.5,21.6,14.2,7.9,3.2,.5,0.};
		static constexpr double RightYaw[] = {-90.,-85.,-68.1,-45.,-21.9,-5.,0.};
		// MH_int_sit_bench_sit_out_stand, beginning on frame 15.
		static constexpr double Out[] = {0.,0.,0.,1.34,7.2,16.33,27.21,38.34,48.35,56.97,63.77,68.23,69.84};

		template<std::size_t N>
		static double Key(const double (&Keys)[N],double Frame)
		{
			const double U = std::clamp(Frame*.2,0.,double(N-1));
			const auto I = std::min(N-2,static_cast<std::size_t>(U));
			return Keys[I]+(Keys[I+1]-Keys[I])*(U-double(I));
		}

		EMode Mode = EMode::None;
		EEntry Entry = EEntry::Centre;
		FMark Initial, Exit;
		double First = 0., Clock = 0.;
		double Scale = 1.;
		bool Queued = false;
		// A stool at a table is sat down on from the aisle, then turned on.
		// Everything but the turn runs in a frame rotated by this angle.
		double Turned = 0., Swivel = 0.;

		static FMark Rotate(FMark P,double Degrees)
		{
			const double C = std::cos(Degrees*.017453292519943295), T = std::sin(Degrees*.017453292519943295);
			return {C*P.Fwd-T*P.Side,T*P.Fwd+C*P.Side,P.Up,P.Yaw+Degrees};
		}
		bool Swivelling() const { return Mode==EMode::TurnIn || Mode==EMode::TurnOut; }
		double SwivelSeconds() const { return .45+1.25*std::abs(Turned)/90.; }
		double Swing() const
		{
			if (Mode==EMode::Sit) { return 0.; }
			if (Mode==EMode::TurnIn) { return Turned*(1.-Ease(.10,.93,Swivel)); }
			if (Mode==EMode::TurnOut) { return Turned*Ease(.10,.93,Swivel); }
			return Turned;
		}

		// Somebody who was sitting there already, for the way they get up.
		bool Settle(FMark Stand,double BodyScale,double Degrees)
		{
			*this = {};
			if (!(BodyScale>.78 && BodyScale<1.22 && Stand.Fwd>45. && Stand.Fwd<146. && std::abs(Stand.Side)<23. && std::abs(Stand.Up)<13.)) { return false; }
			Mode = EMode::Sit;
			Clock = LastSitFrame;
			Scale = BodyScale;
			Exit = Stand;
			Initial = {Stand.Fwd,Stand.Side,Stand.Up,180.};
			Turned = Degrees;
			return true;
		}

		bool Active() const { return Mode!=EMode::None; }
		bool Seated() const { return Mode==EMode::Sit; }
		bool Done() const { return Mode==EMode::Done; }
		FMark Approach(double F) const
		{
			if (Entry==EEntry::Left)
			{
				return {Scale*Key(LeftForward,F-40.),Scale*Key(LeftSide,F),0.,Key(LeftYaw,F-40.)};
			}
			if (Entry==EEntry::Right)
			{
				return {Scale*Key(RightForward,F-35.),Scale*Key(RightSide,F),0.,Key(RightYaw,F-45.)};
			}
			return {Scale*Key(In,F),0.,0.,Key(Turn,F)};
		}

		bool Enter(FMark Start,FMark Stand,double BodyScale = 1.,bool SideTakes = true)
		{
			*this = {};
			// Public benches have a free approach in front of the seat.
			// Deep booths and moving seats have independent exit handling.
			if (!(BodyScale>.78 && BodyScale<1.22 && Start.Fwd>38. && Start.Fwd<242.
				&& std::abs(Start.Side)<112. && std::abs(Start.Up)<21. && std::abs(Start.Yaw)>59.
				&& std::abs(Start.Yaw)<=180.01 && Stand.Fwd>45. && Stand.Fwd<146.
				&& std::abs(Stand.Side)<23. && std::abs(Stand.Up)<13.)) { return false; }
			if (SideTakes && Start.Fwd<133. && std::abs(Start.Side)>23. && Start.Side*Start.Yaw<0.
				&& std::abs(Start.Yaw)<158.)
			{
				Entry = Start.Side<0. ? EEntry::Left : EEntry::Right;
			}
			else if (Start.Yaw<93. && Start.Yaw>-151.) { return false; }
			Mode = EMode::Enter;
			Scale = BodyScale;
			Exit = Stand;
			Initial = Start;
			// Unwrap a view approaching across -180 degrees. Select the
			// portion of the take still available at the user's distance.
			if (Entry==EEntry::Centre && Initial.Yaw<0.) { Initial.Yaw+=360.; }
			const auto Distance = [&](const FMark& Point)
			{
				return Entry==EEntry::Centre ? Point.Fwd : std::abs(Point.Side);
			};
			const double Travel = Distance(Start);
			for (int I=0; I<(Entry==EEntry::Centre ? 7 : 8); ++I)
			{
				const double A = Distance(Approach(5.*I));
				const double B = Distance(Approach(5.*(I+1)));
				if (A<=Travel) { break; }
				First = 5.*(I+std::clamp((A-Travel)/(A-B),0.,1.));
			}
			Clock = First;
			return true;
		}

		FSample Sample() const
		{
			FSample P;
			if (!Active()) { return P; }
			P.Active = true;
			P.Entry = Entry;
			P.Rising = Mode==EMode::Leave || Done();
			const double F = Clock;
			P.ClipSeconds = F/30.;
			if (P.Rising)
			{
				const double Match = Ease(30.,75.,F);
				P.Root.Fwd = Scale*Key(Out,F-RiseFirst)+(Exit.Fwd-Scale*Out[12])*Match;
				P.Root.Side = Match*Exit.Side;
				P.Root.Up = Match*Exit.Up;
				P.Weight = Ease(15.,24.,F)*(1.-Ease(67.,80.,F));
				P.Contact = 1.-Ease(29.,49.,F);
				P.FootRest = 1.-Ease(18.,36.,F);
				P.Lean = Ease(16.,34.,F)*(1.-Ease(35.,58.,F));
			}
			else
			{
				const bool Side = Entry!=EEntry::Centre;
				const double Align = 1.-Ease(First,Side ? 74. : 65.,F);
				const FMark Begin = Approach(First);
				P.Root = Approach(F);
				P.Root.Fwd += (Initial.Fwd-Begin.Fwd)*Align;
				P.Root.Side += (Initial.Side-Begin.Side)*Align;
				P.Root.Up = Initial.Up*Align;
				P.Root.Yaw += (Initial.Yaw-Begin.Yaw)*Align;
				P.Weight = Ease(First,First+9.,F)*(1.-Ease(100.,LastSitFrame,F));
				P.Contact = Side ? Ease(71.,89.,F) : Ease(76.,94.,F);
				P.FootRest = Ease(Side ? 81. : 88.,117.,F);
				P.Lean = Ease(45.,79.,F)*(1.-Ease(84.,106.,F))*(Entry==EEntry::Right ? .62 : Side ? .85 : 1.);
				const double Viewer = Initial.Yaw*(1.-Ease(First,83.,F));
				P.EyeYaw = std::clamp(Viewer-P.Root.Yaw,-78.,78.);
				P.KeepPitch = 1.-Ease(First,79.,F);
			}
			if (Turned!=0.)
			{
				P.Swing = Swing();
				P.Root = Rotate(P.Root,P.Swing);
			}
			return P;
		}

		void Tick(double Dt,bool Stand)
		{
			if (!Active() || Done() || !(Dt>0.)) { return; }
			// Never jump the support exchange after a load stall. Stand
			// requests made during the turn are honoured at the seated seam.
			const double Step = std::min(Dt,.066);
			Queued |= Stand;
			if (Mode==EMode::Enter)
			{
				// A short walk-up still has to turn through the full angle.
				// Limit the viewer's peak speed to about 165 degrees/sec.
				const double Limit = 110.*(83.-First)/std::abs(Initial.Yaw);
				const double Rate = std::min(SitRate,Limit);
				Clock = std::min(LastSitFrame,Clock+Step*(Rate+(SitRate-Rate)*Ease(73.,88.,Clock)));
				if (Clock>=LastSitFrame) { Mode=Turned!=0. ? EMode::TurnIn : EMode::Sit; Swivel=0.; }
			}
			else if (Swivelling())
			{
				Swivel=std::min(1.,Swivel+Step/SwivelSeconds());
				if (Swivel>=1.)
				{
					const bool Inward = Mode==EMode::TurnIn;
					Mode=Inward ? EMode::Sit : EMode::Leave;
					Clock=Inward ? LastSitFrame : RiseFirst;
				}
			}
			if (Seated() && Queued)
			{
				Mode=Turned!=0. ? EMode::TurnOut : EMode::Leave;
				Swivel=0.;
				Clock=Turned!=0. ? LastSitFrame : RiseFirst;
			}
			else if (Mode==EMode::Leave)
			{
				Clock=std::min(RiseEnd,Clock+Step*RiseRate);
				if (Clock>=RiseEnd) { Mode=EMode::Done; }
			}
		}
	};
}
