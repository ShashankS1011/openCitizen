#pragma once

#include <algorithm>
#include <cmath>
#include <vector>

// Captured starts, stops and turns that move the person themselves. For as long as one plays there is one owner of where somebody is: the
// clip says where the next moment takes them, whoever moves people sweeps that against walls and others, and the route goes on from there.
// Which one, and from which moment of it, is found by where the feet are now and by what the route wants: so far straight on, so far round.
// cm, seconds, radians; in the clip's own space X is the body's left, Y ahead, and a turn to the right is positive. No engine types.
namespace SpaceBody
{
	struct FSpot { double X = 0., Y = 0., Turn = 0.; };
	inline double Round(double A) { return std::remainder(A, 6.283185307179586); }
	/** B, seen from A. */
	inline FSpot Seen(const FSpot& A, const FSpot& B)
	{
		// (Turned right by Turn, ahead is (-sin, cos): X is the left.)
		const double S = std::sin(A.Turn), C = std::cos(A.Turn), X = B.X-A.X, Y = B.Y-A.Y;
		return {X*C+Y*S, -X*S+Y*C, Round(B.Turn-A.Turn)};
	}
	/** B, given as seen from A. */
	inline FSpot Put(const FSpot& A, const FSpot& B)
	{
		const double S = std::sin(A.Turn), C = std::cos(A.Turn);
		return {A.X+B.X*C-B.Y*S, A.Y+B.X*S+B.Y*C, A.Turn+B.Turn};
	}

	/** Both ankles against the ground under the hips, and how they move there. */
	struct FStance
	{
		double Foot[2][2] = {}, Pace[2][2] = {}; // left, right; X, Y; cm, cm/s
		double Off(const FStance& B) const
		{
			double Sum = 0.;
			for (int S = 0; S < 2; ++S) { for (int I = 0; I < 2; ++I) { const double D = Foot[S][I]-B.Foot[S][I], V = .09*(Pace[S][I]-B.Pace[S][I]); Sum += D*D+V*V; } }
			return std::sqrt(.25*Sum);
		}
	};

	enum class EStride : unsigned char { None, Start, Away, Stop, Corner, Back, Turn, Step };

	/** One take, thirty times a second. */
	struct FStrideTake
	{
		EStride Kind = EStride::None;
		int Clip = -1;
		std::vector<FSpot> Root;
		std::vector<FStance> Feet;
		double Turns = 0.;              // from beginning to end
		double Begins = 0., Ends = 0.;  // the part of it that is used, s
		double Latest = 0.;             // and by when it has to have begun
		double Cruise = 0.;             // how fast they walk where they just walk, cm/s
		static constexpr double Rate = 30.;

		double Length() const { return Root.empty() ? 0. : (Root.size()-1)/Rate; }
		FSpot At(double T) const
		{
			const double F = std::clamp(T*Rate, 0., double(Root.size()-1)); const size_t I = std::min(size_t(F), Root.size()-2); const double A = F-double(I);
			const FSpot& P = Root[I]; const FSpot& Q = Root[I+1];
			return {P.X+(Q.X-P.X)*A, P.Y+(Q.Y-P.Y)*A, P.Turn+Round(Q.Turn-P.Turn)*A};
		}
		/** When it begins to brake. */
		double Slows() const { double T = .3; while (T < Length() && Speed(T) > .93*Cruise) { T += 1./Rate; } return T; }
		double Speed(double T) const { const FSpot A = At(T-.05), B = At(T+.05); return std::hypot(B.X-A.X, B.Y-A.Y)/(std::min(T+.05, Length())-std::max(T-.05, 0.)); }
		const FStance& Stance(double T) const { return Feet[size_t(std::clamp(T*Rate+.5, 0., double(Feet.size()-1)))]; }

		/** How the feet move under the body, from where they are; then what of it is used. */
		void Measure()
		{
			const size_t N = Feet.size();
			for (size_t I = 0; I < N; ++I)
			{
				const size_t A = I ? I-1 : 0, B = I+1 < N ? I+1 : N-1;
				for (int S = 0; S < 2; ++S) { for (int X = 0; X < 2; ++X) { Feet[I].Pace[S][X] = B > A ? (Feet[B].Foot[S][X]-Feet[A].Foot[S][X])*Rate/double(B-A) : 0.; } }
			}
			Finish();
		}

		/** Trims what only waits before the first step and after the last one, once the samples are in. */
		void Finish()
		{
			if (Root.size() < 4) { Kind = EStride::None; return; }
			Turns = 0.; for (size_t I = 1; I < Root.size(); ++I) { Turns += Round(Root[I].Turn-Root[I-1].Turn); }
			// (Told by the feet: the root of a start is still while the weight already shifts.)
			const auto Stirs = [this](size_t I) { const FStance& S = Feet[I]; return std::abs(Round(Root[std::min(I+1, Root.size()-1)].Turn-Root[I].Turn))*Rate > .2 || std::max(std::hypot(S.Pace[0][0], S.Pace[0][1]), std::hypot(S.Pace[1][0], S.Pace[1][1])) > 12.; };
			size_t A = 0, B = Root.size()-1;
			while (A+2 < B && !Stirs(A)) { ++A; }
			while (B > A+2 && !Stirs(B)) { --B; }
			const bool bFromRest = Kind == EStride::Start || Kind == EStride::Away || Kind == EStride::Turn || Kind == EStride::Step, bToRest = Kind == EStride::Stop || Kind == EStride::Turn || Kind == EStride::Step;
			Begins = bFromRest ? std::max(0., double(A)/Rate-.12) : 0.;
			Ends = bToRest ? std::min(Length(), double(B)/Rate+.2) : Length();
			Cruise = Kind == EStride::Turn || Kind == EStride::Step ? 0. : Kind == EStride::Stop ? Speed(.3) : Speed(Length()-.3);
			// Where it turns and where it gets up to its pace. What only walks on before and after that is the walk's own business.
			size_t From = Root.size(), To = 0;
			for (size_t I = 0; I+1 < Root.size(); ++I) { if (std::abs(Round(Root[I+1].Turn-Root[I].Turn))*Rate > .25) { From = std::min(From, I); To = I+1; } }
			if (Kind == EStride::Corner || Kind == EStride::Back)
			{
				Latest = From < Root.size() ? double(From)/Rate : 0.;
				Begins = std::max(0., Latest-1.3);
			}
			else { Latest = Kind == EStride::Stop ? Slows() : Begins; }
			if (!bToRest)
			{
				double T = Length()-.1;
				while (T > To/Rate && Speed(T) > .955*Cruise && Speed(T) < 1.045*Cruise) { T -= 1./Rate; }
				Ends = std::min(Length(), std::max(T, To/Rate)+.45); // (and the step after that)
			}
		}
	};

	/** What the route wants of the next steps, as the person sees it. */
	struct FWanted
	{
		EStride Kind = EStride::None;
		FSpot To;             // Start and Away: only the turn; Stop and Step: the place; Corner and Back: how far to the corner (Y) and how far round (Turn)
		double Speed = 0.;    // at this pace now
		double Pace = 0.;     // and at this one when they walk
		double Straight = 0.; // free way after it, cm
		bool bSoon = false;   // right about, here: no matter how far it carries on
		bool bAside = false;  // Start and Away: only one that ends going that way, seen from where they face by then,
		double Aside = 0.;    // to the right positive. (With a weapon on somebody they set off to any side of where they face.)
		FStance Feet;
	};

	/** How far a take may be bent to fit before it shows. */
	struct FBend { static constexpr double Longer = 1.15, Shorter = .87, Round = .52, Slower = .74, Faster = 1.2, Aside = .16; };

	inline bool bWalksOut = true; // (-PriorTakeEnd)

	class FStride
	{
	public:
		const FStrideTake* Take = nullptr;
		double Time = 0.;
		double Far = 1., More = 0.;  // the way is stretched by this, and so much further round
		double Quick = 1.;           // the tempo it is played at
		double Skew = 0.;            // the way it goes is turned by this, to end on the spot
		double Own = 1.;             // and how brisk they are themselves
		double Size = 1.;            // this body against the one that was filmed
		double Cost = 0.;
		bool bAtOnce = false;        // a straight start in another direction than they face: they go that way from the first step, and come round to it over the first two
		double Slants = FBend::Aside, Stretch = FBend::Longer; // likewise for the way it goes, and for how long it is
		double Bends = FBend::Round; // how much further round, or less far, than it was filmed. (More where the feet are kept: SpaceFightFeet.h.)

		/** This one, from here, as it was filmed. */
		void Begin(const FStrideTake& T, double At) { Take = &T; Time = From = At; Far = 1.; More = Skew = Cost = 0.; Quick = Own; bDone = false; }
		bool On() const { return Take != nullptr; }
		void Drop() { Take = nullptr; }
		double Left() const { return Take ? (Take->Ends-Time)/Quick : 0.; }

		/** The best of these, or nothing where none would look right. */
		bool Choose(const std::vector<FStrideTake>& Takes, const FWanted& Want, double Most = 11.)
		{
			Take = nullptr; Cost = Most;
			for (const FStrideTake& T : Takes)
			{
				if (T.Kind != Want.Kind && !(Want.Kind <= EStride::Away && T.Kind <= EStride::Away)) { continue; }
				const bool bRest = T.Kind == EStride::Start || T.Kind == EStride::Away || T.Kind == EStride::Turn || T.Kind == EStride::Step;
				const double Last = T.Latest;
				for (double At = T.Begins; At <= Last+1.e-6; At += 1./FStrideTake::Rate) { Weigh(T, At, Want, bRest); }
			}
			if (Take && (Take->Kind == EStride::Stop || Take->Kind == EStride::Step))
			{
				// Turning on the way carries them off to one side: played through once or twice to end on the very spot.
				for (int Try = 0; Try < 3; ++Try)
				{
					FStride Trial = *this; FSpot Is;
					while (!Trial.Done()) { Is = Put(Is, Trial.Step(1./FStrideTake::Rate)); }
					Skew += Round(std::atan2(-Want.To.X, Want.To.Y)-std::atan2(-Is.X, Is.Y));
					Far *= std::clamp(std::hypot(Want.To.X, Want.To.Y)/std::max(1., std::hypot(Is.X, Is.Y)), .9, 1.1);
				}
			}
			return Take != nullptr;
		}

		/** What it may cost: with way enough left, something better may yet come. */
		static double Patience(const FWanted& Want, double Left)
		{
			return Want.Kind == EStride::Stop ? 4.5+7.*std::clamp((235.-Left)/75., 0., 1.) : (Want.Kind == EStride::Corner || Want.Kind == EStride::Back) && !Want.bSoon ? 4.5+7.*std::clamp((190.-Left)/80., 0., 1.) : 11.;
		}

		/** The next moment, seen from where they are. */
		FSpot Step(double Dt)
		{
			const double Then = std::min(Take->Ends, Time+Dt*Quick);
			FSpot D = Seen(Take->At(Time), Take->At(Then));
			// The turn that is missing is spread over the turn there is, and where there is none over the way.
			const double All = Whole(*Take, From), Part = All > 1.e-6 ? Whole(*Take, Time, Then)/All : 0.;
			const bool bSoon = bAtOnce && Take->Kind == EStride::Start && std::abs(Take->Turns) < .2;
			const auto Come = [this](double T) { const double U = std::clamp((T-From-.1)/.5, 0., 1.); return U*U*(3.-2.*U); };
			const double By = bSoon ? Come(Then)-Come(Time) : Part, Yet = Skew+(bSoon ? More*(1.-Come(Time)) : 0.);
			const double S = std::sin(Yet), C = std::cos(Yet);
			// (It hardly ever ends just as a frame does. What is left of that frame is walked too: a part of a step passed for how fast they were, and they stumbled
			// down to half their pace and had to get going again.)
			if (const double Rest = Time+Dt*Quick-Take->Ends; bWalksOut && Rest > 1.e-9 && !bDone && (Take->Kind <= EStride::Away || Take->Kind == EStride::Corner || Take->Kind == EStride::Back))
			{
				const FSpot V = Seen(Take->At(Take->Ends-.1), Take->At(Take->Ends));
				D.X += V.X*Rest*10.; D.Y += V.Y*Rest*10.;
			}
			D = {(D.X*C-D.Y*S)*Far*Size, (D.X*S+D.Y*C)*Far*Size, D.Turn+More*By};
			Time = Then;
			if (Time >= Take->Ends-1.e-6) { bDone = true; }
			return D;
		}
		bool Done() const { return bDone; }
		/** The gait where it leaves off, in strides from the left foot's furthest lead. */
		double Phase() const
		{
			const FStance& S = Take->Stance(Time);
			return std::atan2(-(S.Pace[0][1]-S.Pace[1][1])/6.6, S.Foot[0][1]-S.Foot[1][1])/6.283185307179586;
		}

	private:
		double From = 0.;
		bool bDone = false;

		/** How much there is to spread a turn over between two moments: turning counts, and so does going. */
		static double Whole(const FStrideTake& T, double A, double B = -1.)
		{
			if (B < 0.) { B = T.Ends; }
			double Sum = 0.; FSpot Was = T.At(A);
			for (double At = A; At < B-1.e-9;) { At = std::min(B, At+1./FStrideTake::Rate); const FSpot Is = T.At(At); Sum += std::abs(Round(Is.Turn-Was.Turn))+.0015*std::hypot(Is.X-Was.X, Is.Y-Was.Y); Was = Is; }
			return Sum;
		}

		void Weigh(const FStrideTake& T, double At, const FWanted& Want, bool bRest)
		{
			double Off = bRest ? 0. : T.Stance(At).Off(Want.Feet), Scale = 1., Extra = 0., Bent = 0.;
			// (All that comes after only adds to it: most are out by their feet or by how far they go, and the way round is summed for the rest alone. It was
			// summed for every beginning of every take, a quarter of a millisecond for eight of them.)
			if (Off >= Cost) { return; }
			const FSpot All = Seen(T.At(At), T.At(T.Ends));
			const double Way = std::hypot(All.X, All.Y)*Size;
			if (T.Kind == EStride::Stop || T.Kind == EStride::Step)
			{
				if (Way < 4.) { return; }
				if (const double Of = std::hypot(Want.To.X, Want.To.Y)/Way; Of > Stretch || Of < std::min(FBend::Shorter, 1./Stretch)) { return; }
			}
			const double Turned = [&] { double Sum = 0.; for (double S = At; S < T.Ends-1.e-9; S += 1./FStrideTake::Rate) { Sum += Round(T.At(std::min(T.Ends, S+1./FStrideTake::Rate)).Turn-T.At(S).Turn); } return Sum; }();
			if (T.Kind == EStride::Stop || T.Kind == EStride::Step)
			{
				const double Goal = std::hypot(Want.To.X, Want.To.Y);
				Scale = Goal/Way;
				Extra = Want.To.Turn-Turned;
				Bent = Round(std::atan2(-Want.To.X, Want.To.Y)-std::atan2(-All.X, All.Y));
				if (std::abs(Bent) > Slants) { return; }
				// (With a weapon on somebody, carried along to whichever side: the way it goes counts, and how fast they are.)
				if (Want.bAside) { Off += 6.*std::abs(Bent)+.045*std::abs(T.Speed(At)*Size*Own-Want.Speed); }
				if (T.Kind == EStride::Step) { Off += 6.*std::abs(Bent); }
			}
			else { Extra = Round(Want.To.Turn-Turned); }
			if (Want.bAside && T.Kind <= EStride::Away)
			{
				const FSpot V = Seen(T.At(T.Ends-.15), T.At(T.Ends));
				Bent = Round(Want.Aside-std::atan2(-V.X, V.Y));
				if (std::abs(Bent) > .8) { return; }
				Off += 6.*std::abs(Bent);
			}
			if ((T.Kind == EStride::Corner || T.Kind == EStride::Back) && !Want.bSoon)
			{
				// Where the way in and the way out cross, or how far a turn right about carries on before it comes back: a little longer or shorter steps make it fit.
				const double Lead = LeadOf(T, At, All)*Size;
				if (Lead < 20.) { return; }
				Scale = std::clamp(Want.To.Y/Lead, FBend::Shorter, FBend::Longer);
				if (std::abs(Lead*Scale-Want.To.Y) > 8.) { return; }
				Off += .35*std::abs(Lead*Scale-Want.To.Y);
			}
			if (Scale > Stretch || Scale < std::min(FBend::Shorter, 1./Stretch) || std::abs(Extra) > Bends) { return; }
			double Tempo = Own;
			if (T.Cruise > 1.)
			{
				Tempo *= Want.Pace/(T.Cruise*Size*Scale);
				if (Tempo < FBend::Slower || Tempo > FBend::Faster) { return; }
				Off += 9.*std::abs(Tempo-1.);
			}
			if ((T.Kind == EStride::Start || T.Kind == EStride::Away || T.Kind == EStride::Corner || T.Kind == EStride::Back) && Way > Want.Straight+Want.To.Y) { return; }
			Off += 14.*std::abs(Scale-1.)+7.*std::abs(Extra)+20.*std::max(0., std::abs(Turned+Extra)-3.1416); // (the short way round)
			// (Of a left and a right foot first that fit equally well, now the one and now the other.)
			if (bRest) { Off += 1.5*std::abs(std::sin(7.*Taste+2.4*T.Clip)); }
			if (Off < Cost) { Cost = Off; Take = &T; Time = From = At; Far = Scale; More = Extra; Skew = Bent; Quick = Tempo; bDone = false; }
		}

	public:
		double Taste = 0.;

		static double LeadOf(const FStrideTake& T, double At, const FSpot& All)
		{
			if (T.Kind == EStride::Back)
			{
				double Most = 0.; const FSpot A = T.At(At);
				for (double S = At; S <= T.Ends; S += 1./FStrideTake::Rate) { Most = std::max(Most, Seen(A, T.At(S)).Y); }
				return Most;
			}
			// (Out along (-sin, cos) of its last heading: back along that to where X is nothing.)
			const double S = std::sin(All.Turn), C = std::cos(All.Turn);
			return std::abs(S) > .3 ? All.Y+All.X*C/S : All.Y;
		}
	};
}
