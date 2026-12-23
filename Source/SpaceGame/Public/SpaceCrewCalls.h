#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// What the ship's company call out over the intercom while the captain is fighting her: what is new, what
// matters most just now, once, and in few words. Where a ship is goes by the clock, twelve dead ahead.
// Decides what is worth saying and when. The words are in SpaceCrewCallLines.h. No engine types: tested alone.
namespace SpaceCrewCalls
{
	enum class ECall : std::uint8_t { None, Contact, Contacts, OnTail, NoseOn, Dodging, Waiting, ShieldGone, ShieldBack, HullLow, HullWorse, GoodHits, Weak, Kill, LastOne, AllClear, Count };
	enum class EMove : std::uint8_t { None, Break, Barrel, SplitS, Climb, Scissors, Flip, Extend };

	struct FSight
	{
		std::uint32_t Id = 0;
		double X = 0., Y = 0., Z = 0.;  // from her, metres, her own axes: forward, right, up
		double NoseOn = 0.;             // cosine between its nose and the way to her
		double Health = 1.;             // shield and hull together, 0 to 1
		EMove Move = EMove::None;
		bool Waiting = false, Target = false;
		double Range() const { return std::sqrt(X*X+Y*Y+Z*Z); }
	};

	struct FScene
	{
		const FSight* Seen = nullptr;
		int Count = 0, Kills = 0;       // kills: hers, since the beginning
		double Shield[4] = {1., 1., 1., 1.}, Hull = 1.;  // fore, aft, port, starboard
	};

	struct FCall
	{
		ECall Kind = ECall::None;
		int Clock = 12, High = 0, Number = 0, Face = 0, Variant = 0;
		double RangeM = 0.;
		EMove Move = EMove::None;
	};

	inline int Clock(double X, double Y)
	{
		const int Hour = static_cast<int>(std::lround(std::atan2(Y, X)*6./3.14159265358979));
		return ((Hour%12)+12)%12 == 0 ? 12 : ((Hour%12)+12)%12;
	}
	inline int High(double X, double Y, double Z)
	{
		const double Angle = std::atan2(Z, std::hypot(X, Y));
		return Angle > .42 ? 1 : Angle < -.42 ? -1 : 0;
	}

	struct FCrew
	{
		/** Each frame. What to say now, or nothing. */
		FCall Step(double Dt, const FScene& Now)
		{
			Clock_ += Dt;
			if (!Listening) { Listening = true; Kills = Now.Kills; } // (what was done before is no news)
			FCall Best;
			double Worth = 0.;
			const auto Offer = [&](ECall Kind, double Value, double Rest, const FCall& As)
			{
				const int I = static_cast<int>(Kind);
				if (Clock_-Said[I] < Rest || Value <= Worth) { return; }
				Best = As; Best.Kind = Kind; Worth = Value;
			};
			const auto Place = [](const FSight& Each)
			{
				FCall Out; Out.Clock = Clock(Each.X, Each.Y); Out.High = SpaceCrewCalls::High(Each.X, Each.Y, Each.Z); Out.RangeM = Each.Range(); Out.Move = Each.Move; Out.Number = 1;
				return Out;
			};

			// Who is new. They are counted for a moment before anybody speaks, so that four are not four calls.
			int New = 0;
			const FSight* Nearest = nullptr;
			for (int I = 0; I < Now.Count; ++I)
			{
				const FSight& Each = Now.Seen[I];
				if (Each.Range() > 12000. || Knows(Each.Id)) { continue; }
				++New;
				if (!Nearest || Each.Range() < Nearest->Range()) { Nearest = &Each; }
			}
			NewFor = New ? NewFor+Dt : 0.;
			if (New && NewFor > .7)
			{
				FCall Call = Place(*Nearest); Call.Number = New;
				Offer(New > 1 ? ECall::Contacts : ECall::Contact, 7., 0., Call);
			}

			int Waits = 0;
			for (int I = 0; I < Now.Count; ++I)
			{
				const FSight& Each = Now.Seen[I];
				const double Range = Each.Range();
				Waits += Each.Waiting;
				if (!Knows(Each.Id)) { continue; }
				const bool Behind = Each.X < -.5*Range;
				if (Behind && Each.NoseOn > .94 && Range < 1500. && !Each.Waiting) { Tail += Dt; if (Tail > .8) { Offer(ECall::OnTail, 9., 9., Place(Each)); } }
				if (Each.Target && Each.Move == EMove::Flip && Range < 1600.) { Offer(ECall::NoseOn, 9.5, 8., Place(Each)); }
				else if (Each.Target && Each.Move != EMove::None && Each.Move != TargetMove && Range < 1800.) { Offer(ECall::Dodging, 3., 7., Place(Each)); }
				if (Each.Target && Each.Health < TargetHealth-.22 && Each.Id == TargetId) { Offer(ECall::GoodHits, 3.5, 11., Place(Each)); }
				if (Each.Target && Each.Health < .25) { Offer(ECall::Weak, 4., 20., Place(Each)); }
				if (Each.Target) { if (Each.Id != TargetId || Each.Health > TargetHealth) { TargetHealth = Each.Health; TargetId = Each.Id; } if (Each.Move == EMove::None) { TargetMove = EMove::None; } }
			}
			if (!AnyBehind(Now)) { Tail = std::max(0., Tail-2.*Dt); }
			if (Waits) { WaitFor += Dt; FCall Call; Call.Number = Waits; if (WaitFor > 3.) { Offer(ECall::Waiting, 2., 45., Call); } } else { WaitFor = 0.; }

			for (int Face = 0; Face < 4; ++Face)
			{
				FCall Call; Call.Face = Face;
				if (Now.Shield[Face] < .04 && !Down[Face]) { Offer(ECall::ShieldGone, 8., 3., Call); }
				if (Now.Shield[Face] > .6 && Down[Face]) { Offer(ECall::ShieldBack, 2.5, 12., Call); }
			}
			if (Now.Hull < .55 && Told < 1) { Offer(ECall::HullLow, 8.5, 0., {}); }
			if (Now.Hull < .28 && Told < 2) { Offer(ECall::HullWorse, 10., 0., {}); }
			if (Now.Hull > .8) { Told = 0; }

			if (Now.Kills < Kills) { Kills = Now.Kills; }
			if (Now.Kills > Kills)
			{
				FCall Call; Call.Number = Now.Count;
				Offer(Now.Count == 0 ? ECall::AllClear : Now.Count == 1 ? ECall::LastOne : ECall::Kill, 8.8, 0., Call);
			}

			// One at a time, with room to breathe. Something urgent may cut a lull short, never a line.
			// The more has been said of late, the longer they leave it, unless she is being lost.
			const double Quiet = Clock_-Spoke, Weary = Worth >= 9.9 ? 1. : 1.+.35*Chatter;
			Chatter *= std::exp(-Dt/14.);
			if (Best.Kind == ECall::None || Quiet < (Worth >= 8. ? 2.3 : Worth >= 7. ? 3. : 5.)*Weary) { return {}; }
			Spoke = Said[static_cast<int>(Best.Kind)] = Clock_;
			Chatter += 1.;
			Best.Variant = Turn[static_cast<int>(Best.Kind)]++;
			switch (Best.Kind)
			{
			case ECall::Contact: case ECall::Contacts: for (int I = 0; I < Now.Count; ++I) { Learn(Now.Seen[I].Id); } break;
			case ECall::Dodging: case ECall::NoseOn: TargetMove = Best.Move; break;
			case ECall::ShieldGone: Down[Best.Face] = true; break;
			case ECall::ShieldBack: Down[Best.Face] = false; break;
			case ECall::HullLow: Told = 1; break;
			case ECall::HullWorse: Told = 2; break;
			case ECall::Kill: case ECall::LastOne: case ECall::AllClear: Kills = Now.Kills; break;
			case ECall::GoodHits: TargetHealth = -1.; TargetId = 0; break;
			default: break;
			}
			return Best;
		}

		/** Nobody has been following it for a while: they pick it up from here. */
		void Miss() { Listening = false; }

	private:
		bool Knows(std::uint32_t Id) const { return std::find(Known, Known+KnownCount, Id) != Known+KnownCount; }
		void Learn(std::uint32_t Id)
		{
			if (Knows(Id)) { return; }
			if (KnownCount == Room) { std::copy(Known+1, Known+Room, Known); --KnownCount; }
			Known[KnownCount++] = Id;
		}
		static bool AnyBehind(const FScene& Now)
		{
			for (int I = 0; I < Now.Count; ++I) { const FSight& E = Now.Seen[I]; if (E.X < -.5*E.Range() && E.NoseOn > .94 && E.Range() < 1500. && !E.Waiting) { return true; } }
			return false;
		}

		static constexpr int Room = 32, Kinds = static_cast<int>(ECall::Count);
		std::uint32_t Known[Room] = {};
		std::uint32_t TargetId = 0;
		int KnownCount = 0, Kills = 0, Told = 0, Turn[Kinds] = {};
		double Clock_ = 100., Spoke = 0., NewFor = 0., Tail = 0., WaitFor = 0., TargetHealth = 0., Chatter = 0.;
		double Said[Kinds] = {};
		EMove TargetMove = EMove::None;
		bool Down[4] = {}, Listening = false;
	};
}
