#pragma once

#include <algorithm>
#include <cmath>

// The capsule remains in charge of travel. These curves select poses in the
// existing retargeted takes. All distances are in cm in the support frame.
namespace SpacePlayerStride
{
	bool Enabled();

	enum class ETake : unsigned char
	{
		None, WalkStartL, WalkStartR, RunStartL, RunStartR, SprintStartL, SprintStartR,
		WalkStopL, WalkStopR, RunStopL, RunStopR, SprintStopL, SprintStopR, TurnL, TurnR, Count
	};

	inline double Ease(double Start, double End, double Value)
	{
		const double T = std::clamp((Value - Start) / (End - Start), 0., 1.);
		return T*T*(3.-2.*T);
	}

	struct FFrame
	{
		double Dt = 0.;
		double Travel = 0.;
		double Yaw = 0.;
		double Speed = 0.;
		double Desired = 0.;
		double Forward = 1.; // cosine between facing and local tangent velocity
		bool Pushing = false;
		double ToGo = -1.;   // cm until they stand, where a sprint runs out; below 0: it does not
		bool FeetStay = false;  // so small a turn that the hips take it (SpaceBodyLittle.h)
		double StopHolds = .22; // seconds of a stop before a turn may begin
	};

	struct FSample
	{
		ETake Take = ETake::None;
		double Time = 0.;
		double Weight = 0.;
		double Crossfade = 0.;
		double Elapsed = 0.;
		bool RunsOut = false; // the take and the ground go by together: the feet need no holding
		double Steps = 1.;    // how long their steps are against the take's, so that a foot on the ground stays there
		bool Starts() const { return Take >= ETake::WalkStartL && Take <= ETake::SprintStartR; }
		bool Stops() const { return Take >= ETake::WalkStopL && Take <= ETake::SprintStopR; }
		bool Turns() const { return Take == ETake::TurnL || Take == ETake::TurnR; }
	};

	// The relaxed downhill take extends the middle and end joints
	// backwards, particularly on the index fingers. Couple them to
	// the movement of the filmed knuckle. Preserve stronger curls.
	struct FFreeFinger
	{
		double Middle = 0., Tip = 0.;

		static FFreeFinger Correction(int Digit,double Knuckle,double MiddleDeg,double TipDeg)
		{
			if (Digit<0 || Digit>3 || std::abs(Knuckle)>100. || std::abs(MiddleDeg)>115.
				|| std::abs(TipDeg)>95. || !std::isfinite(Knuckle+MiddleDeg+TipDeg)) { return {}; }
			constexpr double Rest[] = {12.,16.,19.,22.};
			const double Target = Rest[Digit]+std::clamp(.18*(Knuckle-24.),-3.,3.);
			return {std::clamp(.78*(Target-MiddleDeg),0.,23.),std::clamp(.74*(.62*Target-TipDeg),0.,14.)};
		}
	};

	// During the crossfade into a catch pose, the lowest boot bears the
	// weight until its partner has landed. The trailing ankle then releases
	// with a separate arc. Pressure is allowed to overlap, swing is not.
	struct FFootfall
	{
		double Hold = 0.;
		double Arc = 0.;
		double Pressure = 0.;
		static constexpr double Duration = .53;

		static FFootfall Brake(double Age, bool FirstPlant, double ReleaseTravel = 25.)
		{
			const double Land = FirstPlant ? 0. : Ease(0.,.176,Age);
			const double T = FirstPlant ? Ease(.185,.35,Age) : Ease(.354,Duration,Age);
			const double Weight = FirstPlant ? Ease(.016,.08,Age)*(1.-Ease(.18,.21,Age))
				: Ease(.135,.176,Age)*(1.-Ease(.35,.39,Age));
			const double ReleaseArc = 9.*4.*T*(1.-T)*Ease(3.,17.,ReleaseTravel);
			return {1.-T, ReleaseArc + 12.*4.*Land*(1.-Land), Weight};
		}

		// A fast stop often leaves the second boot well ahead of the
		// standing pose. Return directly to the measured resting stance.
		// Lift before translating and touch down after reaching the mark.
		static FFootfall Recover(double Age, bool FirstPlant, double Travel)
		{
			if (Age<.176) { return Brake(Age,FirstPlant,Travel); }
			const double Start = FirstPlant ? .176 : .370;
			const double Length = FirstPlant ? .183 : .192+std::min(.16,.0026*Travel);
			const double Move = Ease(Start+.016,Start+Length-.016,Age);
			const double Lift = Ease(Start,Start+Length,Age);
			const double Height = std::min(11.,3.15+.174*Travel)*Ease(1.4,9.4,Travel);
			return {1.-Move,4.*Lift*(1.-Lift)*Height,1.};
		}

		static double Settle(double Age, double Travel)
		{
			// Flex as the rear foot passes beneath the hips to avoid
			// overextending the leg that caught the forward momentum.
			return 3.*Ease(7.,22.,Travel)*Ease(.14,.274,Age)*(1.-Ease(.36,.458,Age));
		}

		double Place(double SoleGap, double Clearance) const
		{
			// The blend between a folded swing knee and a deep catch can
			// briefly extend the ankle below both source poses.
			const double Height = std::max(Arc, std::max(Clearance,SoleGap)*(1.-Pressure));
			return std::clamp(Height-SoleGap,-15.,32.);
		}
	};

	struct FLaunch
	{
		// Relaxed_*_Start_F_{L,R}foot. Absolute root travel at 10 Hz from
		// takeoff, paired with the closest matching loop phase at release.
		double Travel[10];
		double EnterLoop;
		double ExitTake;
		double LeftPhase;
		double RightPhase;

		double Match(double Cm) const
		{
			int I = 1;
			while (I < 9 && Cm > Travel[I]) { ++I; }
			return .1 * (I-1 + std::clamp((Cm-Travel[I-1])/(Travel[I]-Travel[I-1]), 0., 1.));
		}
	};

	inline constexpr FLaunch Walk = {{0.,1.,4.,12.,24.,39.,54.,70.,86.,102.}, 34., 86., .796, 3.216};
	inline constexpr FLaunch Run = {{0.,1.,5.,17.,36.,62.,95.,130.,166.,202.}, 91., 175., .708, .22};
	inline constexpr FLaunch Sprint = {{0.,1.,5.,17.,36.,63.,97.,138.,184.,233.}, 131., 233., 1.904, 3.08};

	/** The end of a sprint. Told to stand, the capsule was at rest within a hand's breadth or two, and the catch of the take, hips at the height of a knee,
	 * was held on one spot. The performer needs two steps for it: the take is entered where it fits the stride, and goes by the way still to go. */
	struct FRunOut
	{
		static constexpr double From = .4, Every = 1./15.;
		// Relaxed_Sprint_Stop_F_{L,R}foot, cm still to go from .4 s on, read off the foot on the ground.
		static double ToGo(bool Left, double Time, bool bJog = false)
		{
			if (bJog)
			{
				// Relaxed_Run_Stop_F_{L,R}foot, from .6 s on, read the same way. From the catch on it is 52 and 64 cm: as far as ours may go.
				constexpr double Short[2][12] = {{160.,136.,112.,88.,64.,43.,30.,20.,9.,4.,1.,0.}, {148.,124.,100.,76.,52.,33.,24.,17.,10.,4.,1.,0.}};
				const double Late = std::clamp((Time-.6)/Every, 0., 10.999); const int J = static_cast<int>(Late);
				return Short[Left][J]+(Short[Left][J+1]-Short[Left][J])*(Late-J);
			}
			constexpr double Way[2][15] = {{348.,310.,272.,236.,197.,160.,124.,92.,64.,43.,27.,14.,4.,0.,0.}, {346.,307.,268.,229.,191.,152.,114.,84.,57.,35.,17.,4.,0.,0.,0.}};
			const double At = std::clamp((Time-From)/Every, 0., 13.999);
			const int I = static_cast<int>(At);
			return Way[Left][I]+(Way[Left][I+1]-Way[Left][I])*(At-I);
		}
		static double TimeAt(bool Left, double Cm, bool bJog = false)
		{
			double Low = bJog ? .6 : From, High = bJog ? .6+11.*Every : From+13.*Every;
			for (int I = 0; I < 24; ++I) { const double Middle = .5*(Low+High); (ToGo(Left, Middle, bJog) > Cm ? Low : High) = Middle; }
			return High;
		}
		/** How the end goes: which take, from where, over how much ground, and how much longer the performer's steps were than these have to be. */
		struct FPlan { bool Left = true; double Enter = From, Way = 0., Stretch = 1., Cost = 1.e9; };
		/** By the stride: 0 is the left foot furthest ahead. Each take fits it within a hand's breadth at every joint, once each two steps. Whoever plays
		 * wants to stand: no more than .45 s, the two frames until it takes hold among them, so 126 cm, whatever the take needed for it. Way: it is settled already. */
		static FPlan Plan(double Phase, double Speed, double Way = -1.)
		{
			FPlan Best;
			for (int Side = 0; Side < 2; ++Side)
			{
				const bool ByLeft = !Side;
				for (int Round = -1; Round < 3; ++Round)
				{
					FPlan Is; Is.Left = ByLeft;
					Is.Enter = .53+(ByLeft ? (Phase-.12+Round)*.78 : (Phase-.57+Round)*.72);
					if (Is.Enter < From || Is.Enter > 1.12) { continue; }
					const double Goes = ToGo(ByLeft, Is.Enter), Natural = std::max(60., (Goes-ToGo(ByLeft, Is.Enter+.05))/.05);
					Is.Way = Way > 0. ? Way : std::clamp(Goes, 100., 126.)*std::min(1., Speed*Speed/(650.*650.));
					Is.Stretch = Goes/Is.Way;
					// (Neither legs that whirl nor steps longer than a leg.)
					Is.Cost = std::abs(std::log(Speed*Is.Stretch/Natural))+.9*std::abs(std::log(Is.Stretch))+2.4*std::max(0., -std::log(Is.Stretch)-.45);
					if (Is.Cost < Best.Cost) { Best = Is; }
				}
			}
			return Best;
		}
		/** Out of a jog: over the one step in which they catch themselves, 40 cm at most (60 took .37 s: whoever lets go wants to stand). */
		static FPlan PlanJog(double Phase, double Speed, double Way = -1.)
		{
			FPlan Best;
			for (int Side = 0; Side < 2; ++Side) for (int Round = -1; Round < 2; ++Round)
			{
				FPlan Is; Is.Left = !Side;
				Is.Enter = (Is.Left ? 1.04+Phase*.77 : .99+(Phase-.5)*.77)+Round*.77;
				if (Is.Enter < .62 || Is.Enter > (Way > 0. ? 1.13 : 1.07)) { continue; } // (settled a frame ago: still the same foot)
				const double Goes = ToGo(Is.Left, Is.Enter, true);
				Is.Way = Way > 0. ? Way : std::clamp(Goes, 30., 40.)*std::min(1., Speed*Speed/(320.*320.));
				Is.Stretch = Goes/Is.Way;
				Is.Cost = std::abs(std::log(Is.Stretch));
				if (Is.Cost < Best.Cost) { Best = Is; }
			}
			return Best;
		}
		/** How far they run out. */
		static double Way(double Phase, double Speed) { return Speed > 456. ? Plan(Phase, Speed).Way : PlanJog(Phase, Speed).Way; }
	};

	struct FState
	{
		ETake Playing = ETake::None;
		double Age = 0.;
		double Distance = 0.;
		double Rest = 0.;
		double LastSpeed = 0.;
		double LastForward = 0.;
		double TimeTurning = 0.;
		double Reached = 0., Stretch = 1.;
		bool Left = true, RunsOut = false, Jogs = false; // Jogs: it is a jog that they run out of

		// A reset can be a teleport or a mesh swap while already running.
		// Only start a first step after actually seeing a planted stance.
		FSample Advance(const FFrame& In, double StrideCm, double& Phase)
		{
			if (!(In.Dt > 0. && In.Dt < .102 && In.Travel >= 0. && In.Travel <= In.Dt*1020.+2.
				&& std::abs(In.Yaw) <= .72 && In.Speed >= 0. && In.Speed <= 940. && StrideCm > 0.
				&& std::isfinite(In.Forward) && std::isfinite(In.Desired) && std::isfinite(Phase)))
			{
				*this = {};
				return {};
			}
			FSample Out;
			Out.Take = Playing;
			const bool Straight = In.Forward > .90;
			const bool AtRest = In.Speed < 16.;
			const bool Starting = In.Speed >= 24. && Straight && In.Pushing && (Rest > .064 || Out.Stops())
				&& !(RunsOut && Out.Stops() && In.Speed > 140.);
			const bool Braking = LastForward > .85 && LastSpeed >= 79. && !In.Pushing
				&& (AtRest || LastSpeed - In.Speed > 480.*In.Dt) && !Out.Stops();
			const bool Turning = AtRest && std::abs(In.Yaw) > .47*In.Dt && !(In.FeetStay && !Out.Turns());
			if (Starting)
			{
				const bool Fast = In.Desired > 445.;
				const bool Slow = In.Desired < 221.;
				Out.Take = Slow ? (Left ? ETake::WalkStartL : ETake::WalkStartR)
					: Fast ? (Left ? ETake::SprintStartL : ETake::SprintStartR)
					: (Left ? ETake::RunStartL : ETake::RunStartR);
				Left = !Left;
				Out.Crossfade = Fast ? .105 : .14;
			}
			else if (Braking)
			{
				// Phase 0 is maximum left lead. Account for the final travel
				// before contact in deciding which boot catches the weight.
				const double P = std::fmod(Phase + .25 + In.Travel/StrideCm, 1.);
				const bool CatchL = P < .5;
				Out.Take = LastSpeed > 456. ? (CatchL ? ETake::SprintStopL : ETake::SprintStopR)
					: LastSpeed > 218. ? (CatchL ? ETake::RunStopL : ETake::RunStopR)
					: (CatchL ? ETake::WalkStopL : ETake::WalkStopR);
				Out.Crossfade = LastSpeed > 456. ? .15 : .132;
				Jogs = LastSpeed <= 456. && LastSpeed > 218.;
				RunsOut = (LastSpeed > 456. && In.ToGo > 20.) || (Jogs && In.ToGo > 8.);
				if (RunsOut)
				{
					// (How far they go was decided a frame ago.)
					const double At = Phase-std::floor(Phase);
					const FRunOut::FPlan Plan = Jogs ? FRunOut::PlanJog(At, LastSpeed, In.ToGo) : FRunOut::Plan(At, LastSpeed, In.ToGo);
					Out.Take = Jogs ? (Plan.Left ? ETake::RunStopL : ETake::RunStopR) : Plan.Left ? ETake::SprintStopL : ETake::SprintStopR;
					Reached = Plan.Enter;
					Stretch = Plan.Stretch;
				}
			}
			else if (Turning && (!Out.Stops() || Age > In.StopHolds))
			{
				const ETake Turn = In.Yaw > 0. ? ETake::TurnR : ETake::TurnL;
				if (Out.Take != Turn || Age - TimeTurning > .15)
				{
					Out.Take = Turn;
					Out.Crossfade = .14;
				}
			}
			else if ((Out.Turns() && !AtRest) || (Out.Starts() && (!Straight || AtRest))
				|| (Out.Stops() && In.Pushing && !AtRest))
			{
				Out.Take = ETake::None;
				Out.Crossfade = .1;
			}
			if (Out.Crossfade > 0.) { Age = TimeTurning = Distance = 0.; }
			Rest = AtRest ? Rest+In.Dt : In.Speed < 24. ? Rest : 0.;
			LastForward = In.Forward;
			LastSpeed = In.Speed;
			if (Out.Take == ETake::None) { Playing = ETake::None; return Out; }
			Age += In.Dt;
			Out.Elapsed = Age;
			Distance += In.Travel;
			if (Out.Starts())
			{
				const int Index = static_cast<int>(Out.Take)-static_cast<int>(ETake::WalkStartL);
				const FLaunch& Curve = Index < 2 ? Walk : Index < 4 ? Run : Sprint;
				// This is a time lookup. Never apply the source root motion to
				// the capsule or advance the steady-state clock a second time.
				const double Cm = Distance + 3.;
				Out.Time = Curve.Match(Cm);
				Out.Weight = (1.-Ease(Curve.EnterLoop,Curve.ExitTake,Cm)) * (1.-Ease(.5,.76,Age));
				if (Age < .51)
				{
					const double LoopCm = Index < 2 ? 156.09 : Index < 4 ? 245.81 : 318.59;
					Phase = (Index%2 == 0 ? Curve.LeftPhase : Curve.RightPhase) + Cm/LoopCm;
				}
			}
			else if (Out.Stops() && RunsOut)
			{
				const bool ByLeft = Out.Take == ETake::SprintStopL || Out.Take == ETake::RunStopL;
				if (Out.Crossfade <= 0.)
				{
					const double Goes = In.ToGo > .5 && In.Speed > 12. ? FRunOut::TimeAt(ByLeft, In.ToGo*Stretch, Jogs) : Reached+1.1*In.Dt;
					Reached = std::clamp(Goes, Reached+.25*In.Dt, Reached+3.*In.Dt);
				}
				Out.Time = Reached;
				Out.Weight = 1.-(Jogs ? Ease(1.46, 1.9, Reached) : Ease(1.56, 1.98, Reached));
				// (Standing, they draw their feet in as the performer did.)
				Out.Steps = 1.+(1./std::max(.3, Stretch)-1.)*Ease(0., .1, Age)*(1.-Ease(1.16, 1.61, Reached));
				Out.RunsOut = true;
			}
			else if (Out.Stops())
			{
				// Use the catch and recovery portion. A complete stop take
				// includes several strides preceding the braking impulse.
				const bool Slow = Out.Take <= ETake::WalkStopR;
				const bool Fast = Out.Take >= ETake::SprintStopL;
				Out.Time = (Slow ? 41. : Fast ? 29. : 31.)/30. + Age * (Fast ? 1.24 : 1.09);
				Out.Weight = 1.-Ease(Fast ? .59 : .45, Fast ? .94 : .83, Age);
			}
			else
			{
				if (Turning) { TimeTurning = Age; }
				const double Release = Age-TimeTurning;
				Out.Time = std::min(.39, TimeTurning*.86) + Release;
				Out.Weight = .52*(1.-Ease(.12,.48,Release));
			}
			if (Out.Weight <= .0001) { Out = {}; }
			Playing = Out.Take;
			return Out;
		}
	};
}
