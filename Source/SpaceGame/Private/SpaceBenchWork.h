#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iterator>

// What someone standing at a bench, a console, a kiosk or a shop counter does with themselves.
// The work is a run of beats (turn a bolt, fit a part, lean in to look, straighten up) in an
// order of their own, so two people side by side never move together and nothing loops.
// Centimetres and radians. X is the worker's right, Y points across the bench, Z is up from
// its surface; the origin is the middle of the working area. No engine types: tested on its own.
namespace SpaceBenchWork
{
	constexpr double Pi = 3.141592653589793;

	enum class EPlace : std::uint8_t { None, Bench, Console, Kiosk, Counter, Floor };
	enum class EDo : std::uint8_t { Still, Ratchet, Fit, Type, Press, Swipe, Rub };

	// The middle of the palm, how far the hand is closed, the roll that brings the thumb up
	// and the droop of the fingers. On is 0 for an arm that simply hangs.
	struct FHand { double X = 0., Y = 0., Z = 0., Close = .2, Roll = 0., Droop = .2, On = 1.; };
	// Lean is forward, Turn towards the worker's right, Side the weight on the right foot (-1..1),
	// Nod is extra bow of the head and Glance its turn to the right.
	struct FBody { double Lean = 0., Turn = 0., Side = 0., Nod = 0., Glance = 0.; };

	struct FPose
	{
		EPlace Place = EPlace::None;
		FHand Left, Right;
		FBody Body;
		bool On() const { return Place != EPlace::None; }
	};

	struct FBeat { FHand Left, Right; FBody Body; double Least, Most; EDo Do; };

	inline double Ease(double T) { T = std::clamp(T, 0., 1.); return T*T*T*(10.+T*(6.*T-15.)); }
	inline double Mix(double A, double B, double T) { return A+(B-A)*T; }
	inline FHand Mix(const FHand& A, const FHand& B, double T)
	{
		return {Mix(A.X,B.X,T), Mix(A.Y,B.Y,T), Mix(A.Z,B.Z,T), Mix(A.Close,B.Close,T), Mix(A.Roll,B.Roll,T), Mix(A.Droop,B.Droop,T), Mix(A.On,B.On,T)};
	}
	inline FBody Mix(const FBody& A, const FBody& B, double T)
	{
		return {Mix(A.Lean,B.Lean,T), Mix(A.Turn,B.Turn,T), Mix(A.Side,B.Side,T), Mix(A.Nod,B.Nod,T), Mix(A.Glance,B.Glance,T)};
	}

	inline const FBeat* Beats(EPlace Place, int& Count)
	{
		// The first beat of each list is the attentive one, taken up when somebody speaks to them.
		static const FBeat Bench[] = {
			{{-20.,-3.,2.2,.12,.10,.10}, {17.,-2.,5.,.95,.75,.30}, {.045,0.,-.35,-.05,0.}, 2.2,4.2, EDo::Still},
			{{-8.,5.,6.,.62,.95,.30}, {8.,6.,9.,.95,.95,.30}, {.155,.03,.25,.05,0.}, 3.6,6.4, EDo::Ratchet},
			{{-5.5,3.,10.,.66,.85,.24}, {7.5,2.,11.5,.95,.80,.30}, {.125,-.02,-.30,.07,-.03}, 3.0,5.2, EDo::Fit},
			{{-19.,3.,2.2,.10,.05,.08}, {13.,2.,8.,.95,.80,.25}, {.285,.09,-.65,.02,.08}, 2.0,3.8, EDo::Still},
			{{-13.,1.,3.,.25,.20,.16}, {31.,11.,8.,.95,.70,.30}, {.175,.20,.70,.02,.16}, .7,1.5, EDo::Fit},
			{{-30.,10.,5.,.45,.25,.20}, {12.,0.,7.,.95,.80,.30}, {.170,-.19,-.75,.02,-.16}, .7,1.4, EDo::Still},
			{{-4.,-5.,25.,.62,1.05,-.10}, {8.,-7.,20.,.95,.95,.10}, {.015,-.03,.45,-.10,-.05}, 2.4,4.2, EDo::Fit},
			{{-20.,-3.,3.,.15,.10,.12,0.}, {16.,-6.,4.,.95,.70,.30,0.}, {-.015,.10,.85,-.16,.30}, 1.8,3.6, EDo::Still},
		};
		static const FBeat Console[] = {
			{{-15.,-2.,2.4,.16,.05,.12}, {15.,-2.,2.4,.16,.05,.12}, {.045,0.,.35,-.05,0.}, 2.0,4.0, EDo::Still},
			{{-9.,5.,4.2,.30,.05,.24}, {9.,5.,4.2,.30,.05,.24}, {.085,0.,.10,.05,0.}, 2.6,6.0, EDo::Type},
			{{-15.,-1.,2.6,.16,.05,.12}, {24.,10.,8.,.36,.10,.20}, {.110,.10,.50,.02,.12}, 1.1,2.2, EDo::Press},
			{{-24.,10.,8.,.36,.10,.20}, {14.,0.,2.6,.16,.05,.12}, {.110,-.10,-.50,.02,-.12}, 1.1,2.2, EDo::Press},
			{{-21.,-3.,2.2,.10,.02,.08}, {21.,-3.,2.2,.10,.02,.08}, {.205,.02,-.25,-.10,.04}, 2.2,4.4, EDo::Still},
			{{-13.,1.,2.6,.18,.05,.12}, {11.,7.,3.4,.26,.05,.20}, {.075,.02,-.55,.05,.02}, 2.0,3.6, EDo::Swipe},
			{{-15.,-2.,2.4,.16,.05,.12}, {13.,-4.,3.,.20,.10,.14,0.}, {-.010,-.05,-.85,-.10,-.22}, 1.6,3.4, EDo::Still},
		};
		static const FBeat Kiosk[] = {
			{{-14.,-6.,2.,.20,.20,.15,0.}, {13.,-6.,2.,.20,.20,.15,0.}, {.010,0.,.60,-.04,0.}, 2.2,4.4, EDo::Still},
			{{-14.,-6.,2.,.20,.20,.15,0.}, {5.,5.,13.,.38,.15,-.12}, {.055,.03,.45,.03,0.}, 2.0,3.8, EDo::Swipe},
			{{-14.,-6.,2.,.20,.20,.15,0.}, {11.,6.,8.,.38,.15,-.02}, {.080,.05,-.40,.05,.04}, 1.0,2.0, EDo::Press},
			{{-18.,-1.,3.,.16,.05,.10}, {13.,-6.,2.,.20,.20,.15,0.}, {.165,-.04,-.70,-.04,-.05}, 2.0,4.2, EDo::Still},
			{{-14.,-6.,2.,.20,.20,.15,0.}, {13.,-6.,2.,.20,.20,.15,0.}, {-.020,.06,-.85,-.09,.26}, 1.6,3.2, EDo::Still},
		};
		static const FBeat Counter[] = {
			{{-19.,-1.,2.2,.12,.03,.09}, {19.,-1.,2.2,.12,.03,.09}, {.055,0.,.30,-.06,0.}, 2.4,4.6, EDo::Still},
			{{-27.,0.,2.2,.10,.02,.08}, {27.,0.,2.2,.10,.02,.08}, {.150,0.,-.15,-.13,.10}, 2.6,5.0, EDo::Still},
			{{-19.,-1.,2.2,.12,.03,.09}, {17.,9.,5.,.46,.55,.20}, {.110,.07,.55,.06,.08}, 1.4,2.6, EDo::Fit},
			{{-23.,8.,5.,.46,.55,.20}, {17.,0.,2.4,.14,.04,.10}, {.110,-.09,-.55,.06,-.10}, 1.4,2.6, EDo::Fit},
			{{-20.,0.,2.2,.12,.03,.09}, {9.,6.,2.4,.14,.03,.08}, {.120,.02,.35,.08,.02}, 2.6,4.4, EDo::Rub},
			{{-15.,-6.,2.,.20,.20,.15,0.}, {15.,-6.,2.,.20,.20,.15,0.}, {-.015,-.06,-.85,-.10,-.28}, 1.8,3.8, EDo::Still},
		};
		// Down on the right knee, over something low. The left forearm rests on the other knee when it is not needed.
		static const FBeat Floor[] = {
			{{-23.,-6.,25.,.25,.25,.30}, {9.,-5.,9.,.95,.70,.30}, {-.30,0.,0.,-.20,0.}, 1.8,3.6, EDo::Still},
			{{-7.,4.,3.5,.62,.90,.35}, {8.,5.,7.,.95,.95,.35}, {.02,.02,0.,.06,0.}, 3.6,6.6, EDo::Ratchet},
			{{-6.,2.,6.,.66,.85,.30}, {7.,2.,8.,.95,.80,.35}, {-.02,-.02,0.,.08,-.03}, 3.0,5.4, EDo::Fit},
			{{-23.,-6.,25.,.25,.25,.30}, {4.,7.,5.,.95,.85,.35}, {.04,-.06,0.,.06,-.04}, 2.6,4.8, EDo::Ratchet},
			{{-10.,1.,2.5,.30,.40,.35}, {14.,8.,4.,.95,.70,.40}, {.07,.10,0.,-.02,.12}, 1.4,2.8, EDo::Fit},
			{{-23.,-6.,25.,.25,.25,.30}, {10.,-7.,10.,.95,.75,.30}, {-.20,.05,0.,.10,.16}, 1.8,3.4, EDo::Still},
		};
		switch (Place)
		{
		case EPlace::Floor: Count = int(std::size(Floor)); return Floor;
		case EPlace::Bench: Count = int(std::size(Bench)); return Bench;
		case EPlace::Console: Count = int(std::size(Console)); return Console;
		case EPlace::Kiosk: Count = int(std::size(Kiosk)); return Kiosk;
		case EPlace::Counter: Count = int(std::size(Counter)); return Counter;
		default: Count = 0; return nullptr;
		}
	}

	class FRoutine
	{
	public:
		const FPose& Now() const { return Shown; }

		// Attending: somebody has their attention, so they stop, hands at rest, and stand easy.
		void Advance(double Dt, EPlace Place, std::uint32_t Seed, bool Attending)
		{
			int Count = 0;
			const FBeat* List = Beats(Place, Count);
			if (!List) { *this = {}; return; }
			Dt = std::clamp(Dt, 0., .1);
			if (Shown.Place != Place)
			{
				*this = {};
				Shown.Place = Place;
				Dice = Seed*2654435761u+0x9e3779b9u;
				Beat = 1+int(Roll()*(Count-1.001));
				Base.Left = List[Beat].Left; Base.Right = List[Beat].Right; Base.Body = List[Beat].Body;
				From = Base; Aim = Base;
				Travel = .01;
				Stay = Mix(List[Beat].Least, List[Beat].Most, Roll());
				Into = Roll()*Stay*.6;
				Drift = Roll()*200.;
			}
			Into += Dt;
			Drift += Dt;
			const bool Leaving = Into >= Travel+Stay;
			if ((Attending && Beat != 0 && !Halt) || Leaving)
			{
				// Someone interrupted finishes the movement first: the busy part dies away, then they turn.
				if (!Leaving) { Halt = true; Stay = std::min(Stay, Into > Travel ? Into-Travel+.32 : .02); }
				else { Next(List, Count, Attending); }
			}
			const double T = Into/Travel;
			// The eyes go first, then the leading hand, then the other; the trunk swings through under them.
			Base.Right = Reach(From.Right, Aim.Right, T*1.12);
			Base.Left = Reach(From.Left, Aim.Left, T*1.12-.12);
			const FBody Swing = Mix(From.Body, Aim.Body, Ease(T));
			const double Eyes = Ease(T*1.45);
			Base.Body = Swing;
			Base.Body.Nod = Mix(From.Body.Nod, Aim.Body.Nod, Eyes);
			Base.Body.Glance = Mix(From.Body.Glance, Aim.Body.Glance, Eyes);

			const double Held = Into-Travel;
			Busy = Ease(Held/.35)*Ease((Stay-Held)/.32);
			Shown.Left = Base.Left; Shown.Right = Base.Right; Shown.Body = Base.Body;
			Act(List[Beat].Do, std::max(Held, 0.), Busy);
			// Nobody is ever quite still.
			Shown.Body.Side += .10*std::sin(Drift*.71)+.06*std::sin(Drift*1.37+1.1);
			Shown.Body.Lean += .008*std::sin(Drift*.53+.4);
			Shown.Body.Turn += .010*std::sin(Drift*.39+2.);
		}

	private:
		static FHand Reach(const FHand& A, const FHand& B, double T)
		{
			const double S = Ease(T);
			FHand Out = Mix(A, B, S);
			// Lift off the surface between two places rather than dragging across it.
			const double Far = std::hypot(B.X-A.X, B.Y-A.Y);
			Out.Z += std::min(Far*.20, 5.5)*16.*S*S*(1.-S)*(1.-S);
			return Out;
		}

		void Next(const FBeat* List, int Count, bool Attending)
		{
			int Pick = 0;
			if (!Attending)
			{
				do { Pick = int(Roll()*(Count-.001)); } while (Pick == Beat || Pick == Before);
			}
			Before = Beat; Beat = Pick; Halt = false;
			From = Base;
			Aim.Left = List[Beat].Left; Aim.Right = List[Beat].Right; Aim.Body = List[Beat].Body;
			// The same job is never at quite the same spot twice.
			const auto Vary = [this](FHand& Hand) { Hand.X += 3.*(Roll()-.5); Hand.Y += 2.4*(Roll()-.5); Hand.Roll += .14*(Roll()-.5); };
			Vary(Aim.Left); Vary(Aim.Right);
			Aim.Body.Lean += .03*(Roll()-.5); Aim.Body.Turn += .04*(Roll()-.5); Aim.Body.Glance += .10*(Roll()-.5);
			const auto Way = [](const FHand& A, const FHand& B) { return std::sqrt((A.X-B.X)*(A.X-B.X)+(A.Y-B.Y)*(A.Y-B.Y)+(A.Z-B.Z)*(A.Z-B.Z)); };
			const double Far = std::max({Way(From.Left, Aim.Left), Way(From.Right, Aim.Right), 90.*std::abs(From.Body.Lean-Aim.Body.Lean),
				14.*std::abs(From.Body.Side-Aim.Body.Side), 28.*std::abs(From.Left.On-Aim.Left.On), 28.*std::abs(From.Right.On-Aim.Right.On)});
			Travel = (.46+.021*Far)*Mix(.92, 1.18, Roll());
			Stay = Mix(List[Beat].Least, List[Beat].Most, Roll());
			Into = 0.;
		}

		void Act(EDo Do, double T, double Much)
		{
			FHand& L = Shown.Left; FHand& R = Shown.Right;
			switch (Do)
			{
			case EDo::Ratchet:
			{
				// A slow pull and a quick return, four or so to the bolt, then a pause to feel it.
				const double Stroke = 1.02, Phase = std::fmod(T, Stroke)/Stroke;
				const double Pull = Phase < .62 ? Ease(Phase/.62) : 1.-Ease((Phase-.62)/.38);
				const double Turn = std::fmod(T, 5.1), Rest = 1.-.8*Ease((Turn-4.08)/.26)*Ease((5.1-Turn)/.26);
				const double A = Much*Rest*(Pull-.35);
				R.X += 6.2*A; R.Y -= 7.5*A; R.Z -= 1.6*A; R.Roll += .30*A;
				L.X -= .5*A; L.Y += .5*A;
				Shown.Body.Turn += .035*A; Shown.Body.Lean += .012*A;
				break;
			}
			case EDo::Fit:
			{
				const double A = Much*std::sin(T*3.3)*(.55+.45*std::sin(T*.83+.6)), B = Much*std::sin(T*2.3+.9)-Much*std::sin(.9);
				R.Roll += .30*A; R.Y += .9*A; R.Z += .7*B;
				L.Roll -= .16*A; L.Z += .5*B; L.X += .5*A;
				break;
			}
			case EDo::Type:
				for (int Hand = 0; Hand < 2; ++Hand)
				{
					FHand& H = Hand ? R : L;
					const double Rate = Hand ? 3.1 : 2.6, At = T*Rate+Hand*.47;
					const double Beatwise = At-std::floor(At);
					const double Skip = std::sin(std::floor(At)*12.9898+Hand*4.1)*.5+.5; // some beats are missed
					const double Dip = Skip > .30 ? std::sin(Pi*std::clamp(Beatwise/.62, 0., 1.)) : 0.;
					H.Z -= Much*1.5*Dip*Dip;
					H.X += Much*1.5*std::sin(T*.9+Hand*2.); H.Y += Much*.9*std::sin(T*1.31+Hand);
				}
				break;
			case EDo::Press:
			{
				FHand& H = R.Y > L.Y ? R : L;
				const double Dip = std::exp(-std::pow((T-.52)/.13, 2.))+std::exp(-std::pow((T-1.18)/.13, 2.));
				H.Z -= Much*2.2*Dip; H.Y += Much*1.2*Dip;
				break;
			}
			case EDo::Swipe:
			{
				const double Phase = std::fmod(T, 1.45)/1.45;
				const double Along = Phase < .42 ? Ease(Phase/.42) : 1.-Ease((Phase-.42)/.58);
				R.X -= Much*7.*(Along-.2); R.Z += Much*1.5*(Phase > .42 ? std::sin(Pi*(Phase-.42)/.58) : 0.);
				break;
			}
			case EDo::Rub:
				R.X += Much*7.2*std::sin(T*4.1); R.Y += Much*3.4*(1.-std::cos(T*4.1));
				Shown.Body.Turn += Much*.022*std::sin(T*4.1);
				break;
			default: break;
			}
		}

		double Roll()
		{
			Dice ^= Dice << 13; Dice ^= Dice >> 17; Dice ^= Dice << 5;
			return (Dice&0xffffffu)/double(0x1000000);
		}

		struct FStill { FHand Left, Right; FBody Body; };
		FPose Shown;
		FStill Base, From, Aim;
		int Beat = 0, Before = -1;
		bool Halt = false;
		double Into = 0., Travel = .01, Stay = 0., Busy = 0., Drift = 0.;
		std::uint32_t Dice = 1;
	};
}
