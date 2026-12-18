#pragma once

// A round is chosen on the game thread. Animation receives a value copy
// of the throw and the same phase on both characters, even on slow frames.
namespace SpaceHandGame
{
	enum class EPhase : unsigned char { Off, Choose, Count, Ask, Answer, Finished };
	enum class ESign : unsigned char { Rock, Paper, Scissors };
	enum class EResult : signed char { Visitor = -1, Even, Pilot };

	constexpr EResult Compare(ESign Pilot, ESign Resident)
	{
		const int Difference=(int(Pilot)-int(Resident)+3)%3;
		return !Difference ? EResult::Even : Difference==1 ? EResult::Pilot : EResult::Visitor;
	}

	constexpr double Ease(double T, double Low, double High)
	{
		const double U=(T-Low)/(High-Low);
		return U<=0. ? 0. : U>=1. ? 1. : U*U*(3.-2.*U);
	}

	// Settle on one and two, then hold the open hand through the reply.
	inline constexpr double ShowAt = 1.56;
	inline constexpr double SettleAt = 1.89;
	inline constexpr double EndAt = 3.06;

	struct FThrow
	{
		ESign Sign=ESign::Rock;
		bool Pilot=false;
		double Seconds=0.;
		bool Active=false;
		bool Left=false;
		bool LowGlove=false;

		// The pilot's forearm is close to the eye. Raise the reveal to
		// shoulder level and keep it on the outside of the other sign,
		// including when looking down at someone kneeling on the floor.
		double Inset() const { return Pilot ? (LowGlove ? .156 : -.038+.038*Height()) : .068; }
		double WristLevel() const
		{
			if (!Pilot) { return -.29+.263*Height()+.087*Reveal(); }
			const double Level=LowGlove ? -.119 : .036;
			return Level+(LowGlove ? .215 : .147)*Height()+.041*Reveal();
		}

		double Weight() const
		{
			return Active ? Ease(Seconds,.01,.39)*(1.-Ease(Seconds,2.51,EndAt)) : 0.;
		}
		double Height() const
		{
			// The wrist leads the second lift, and the fingers open on
			// the final downbeat. A little overshoot keeps the wrist soft.
			const double T=Seconds-(Pilot ? .018 : 0.);
			return Ease(T,.075,.349)-Ease(T,.349,.584)
				+.84*(Ease(T,.584,.827)-Ease(T,.827,1.083))
				+1.06*(Ease(T,1.083,1.33)-Ease(T,1.33,1.609))
				+.22*Ease(T,1.609,1.787)-.052*Ease(T,1.787,2.12);
		}
		double Reveal() const { return Ease(Seconds-(Pilot ? .018 : 0.),1.374,ShowAt+.078); }
		double Frame() const { return Active ? Ease(Seconds,0.,.41)*(1.-Ease(Seconds,2.39,EndAt)) : 0.; }
	};

	struct FMatch
	{
		static constexpr int RoundLimit=6;
		EPhase Phase=EPhase::Off;
		unsigned int State=0;
		int Rounds=0, Pilot=0, Resident=0;
		double Elapsed=0.;
		ESign Mine=ESign::Rock, Theirs=ESign::Rock;
		bool Scored=false;
		bool Left=false;
		bool Active() const { return Phase!=EPhase::Off; }
		EResult Lead() const { return Pilot==Resident ? EResult::Even :
			Pilot>Resident ? EResult::Pilot : EResult::Visitor; }
		bool Decided() const { return Pilot>=2 || Resident>=2 || Rounds>=RoundLimit; }

		// Commit before the choices appear. Some neighbours imitate the
		// last winning sign. Others try to beat your last throw. None can
		// see what the player is about to choose.
		void Prepare()
		{
			State=State*1664525u+1013904223u;
			const int Strategy=int((State>>23)%7);
			if (Rounds && Strategy==0) { Theirs=ESign((int(Mine)+1)%3); }
			else if (Rounds && Strategy==1 && Compare(Mine,Theirs)==EResult::Pilot) { Theirs=Mine; }
			else { Theirs=ESign((State>>9)%3); }
			Phase=EPhase::Choose;
			Scored=false;
			Elapsed=0.;
		}
		void Begin(unsigned int Seed, bool OtherSide=false)
		{
			*this=FMatch{};
			// Agree on a side before showing the choice. Both players sign
			// with the same hand so their fingertips do not meet.
			Left=OtherSide;
			State=Seed;
			Prepare();
		}
		bool Choose(int Which)
		{
			if (Phase!=EPhase::Choose || Which<0 || Which>=3) { return false; }
			Mine=ESign(Which);
			Phase=EPhase::Count;
			return true;
		}
		FThrow Action(bool IsPilot) const
		{
			if (Phase!=EPhase::Count) { return {}; }
			return {IsPilot ? Mine : Theirs,IsPilot,Elapsed,true,Left};
		}
		enum class EEvent : unsigned char { None, Result, Ready };
		EEvent Advance(double Dt)
		{
			if (Phase!=EPhase::Count || !(Dt>0.)) { return EEvent::None; }
			// One hitch cannot skip the reveal or score a sign twice.
			Elapsed+=Dt>.12 ? .12 : Dt;
			if (!Scored && Elapsed>=SettleAt)
			{
				Scored=true;
				++Rounds;
				const auto Result=Compare(Mine,Theirs);
				Pilot+=Result==EResult::Pilot;
				Resident+=Result==EResult::Visitor;
				return EEvent::Result;
			}
			if (Elapsed>=EndAt)
			{
				if (!Decided()) { Prepare(); }
				else { Phase=Lead()==EResult::Visitor ? EPhase::Answer : EPhase::Ask; }
				return EEvent::Ready;
			}
			return EEvent::None;
		}
	};

	// Store the substance of a completed exchange rather than transient
	// tosses. Only the first conversation of a day grants personal regard.
	enum class ETopic : unsigned char { FirstRun, Regret, Home, Crew, Unknown, Count };
	struct FMemory
	{
		int Day=-1;
		int Topic=-1;
		int Played=0;
		int Wins=0;
		bool Told=false;
		bool Valid() const
		{
			return Day>=0 && Day<=10000000 && Played>0 && Played<=1000000
				&& Wins>=0 && Wins<=Played && Topic>=0 && Topic<int(ETopic::Count);
		}
		bool Remember(const FMatch& Match,int Choice,int Today)
		{
			const bool WonQuestion=Match.Phase==EPhase::Ask;
			if ((!WonQuestion && Match.Phase!=EPhase::Answer) || !Match.Decided()
				|| Choice<0 || Choice>=(WonQuestion ? 2 : 3) || Today<0 || Today>10000000 || Today<Day || Played>=1000000)
			{
				return false;
			}
			Day=Today;
			Topic=Choice+(WonQuestion ? 0 : 2);
			++Played;
			Wins+=Match.Lead()==EResult::Pilot;
			Told=false;
			return true;
		}
	};
}
