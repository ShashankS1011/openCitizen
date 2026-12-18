#pragma once

#include "SpacePlayerStride.h"

// A short vertical section through the walker's path in body space.
// +Y faces forward. Everything after Trace() operates on numbers only.
namespace SpaceGround
{
	using SpacePlayerStride::Ease;

	struct FPlane
	{
		double Z = 0., XGrade = 0., YGrade = 0.;
		bool Hit = false;

		bool Flat() const { return std::abs(XGrade)+std::abs(YGrade) < .065; }
	};

	struct FEdge
	{
		double Y = 0.;
		double Lateral = 0.;
		double At(double X) const { return Y+Lateral*X; }
	};

	// A single step at the end of a staircase must still support the
	// trailing boot. An isolated ledge is not a staircase. Require a
	// previously measured flight and re-find its last riser this frame.
	struct FFlight
	{
		double Rise = 0., Run = 0., LastY = 0.;
		bool Leaving() const { return Run>0. && LastY<-34. && LastY>-95.; }
	};

	struct FProfile
	{
		static constexpr int Radius = 7;
		static constexpr int N = 2*Radius+1;
		static constexpr double Spacing = 13.;
		FPlane Samples[N];
		FEdge Edges[N-1];
		double Rise = 0., Run = 0., Grade = 0., Center = 0.;
		// Optional local curvature fitted from both sides of a walker's
		// path. Values stay at zero on planar decks and flights of stairs.
		double BendX = 0., BendY = 0.;
		double HoldLimit = 18.;
		int Count = 0;
		bool Valid = false;

		static double At(int I) { return (I-Radius)*Spacing; }

		// Three rays reject a flat, uniform deck. Resolve individual
		// treads only if the heights disagree. Require several consistent
		// walkable surfaces so a ledge, crack or railing cannot pull a foot.
		template<typename TTrace, typename TEdge>
		void Trace(TTrace Probe, TEdge FindEdge, FFlight Flight = {}, bool CheckAhead = false)
		{
			*this = {};
			FPlane& Origin = Samples[Radius];
			Origin = Probe(0.);
			if (!Origin.Hit || std::abs(Origin.Z)>27.) { return; }
			constexpr int Back = Radius-4, Front = Radius+4;
			Samples[Back] = Probe(At(Back));
			Samples[Front] = Probe(At(Front));
			if (!Samples[Back].Hit || !Samples[Front].Hit) { return; }
			if (!Flight.Leaving() && Origin.Flat() && Samples[Back].Flat() && Samples[Front].Flat()
				&& std::abs(Samples[Back].Z-Origin.Z)<4. && std::abs(Samples[Front].Z-Origin.Z)<4.)
			{
				// A pedestrian can reuse a flat patch for up to 16 cm.
				// Check beyond the leading toe before classifying it.
				if (!CheckAhead) { return; }
				const auto Ahead=Probe(At(N-1));
				if (!Ahead.Hit || !Ahead.Flat() || std::abs(Ahead.Z-Origin.Z)<4.) { return; }
			}

			if (!Origin.Flat())
			{
				// An inclined deck has a continuous plane beneath the feet.
				// Reject a drop or a nearby wall on either side of it.
				if (std::abs(Origin.YGrade)>.84 || std::abs(Origin.XGrade)>.76
					|| std::abs(Samples[Back].Z-Origin.Z-Origin.YGrade*At(Back))>12.
					|| std::abs(Samples[Front].Z-Origin.Z-Origin.YGrade*At(Front))>12.) { return; }
				Grade = Origin.YGrade;
				Center = Origin.Z;
				Valid = true;
				return;
			}

			int Index[N-1] = {};
			for (int I=0; I<N; ++I)
			{
				if (I!=Radius && I!=Back && I!=Front) { Samples[I] = Probe(At(I)); }
				const FPlane& A = Samples[I];
				if (!A.Hit || !A.Flat()) { return; }
				if (I==0) { continue; }
				const double Delta = A.Z-Samples[I-1].Z;
				if (std::abs(Delta)<2.) { continue; }
				if (std::abs(Delta)<7. || std::abs(Delta)>23. ||
					(Count>0 && std::abs(Delta-Rise/Count)>2.)) { return; }
				Rise += Delta;
				Index[Count++] = I;
			}
			if (Count<1 || Count>8 || (Count==1 && !Flight.Leaving())) { return; }
			Rise /= Count;
			for (int J=0; J<Count; ++J)
			{
				const int I = Index[J];
				const FEdge Cut = FindEdge(At(I-1),At(I),Samples[I-1].Z,Samples[I].Z);
				if (!(Cut.Y>=At(I-1)-.5 && Cut.Y<=At(I)+.5 && std::abs(Cut.Lateral)<.95)) { return; }
				Edges[J] = Cut;
				if (J==0) { continue; }
				const double Length = Cut.Y-Edges[J-1].Y;
				if (Length<21. || Length>63. || (J>1 && std::abs(Length-Run/(J-1))>5.)) { return; }
				Run += Length;
			}
			if (Count==1)
			{
				if (std::abs(Flight.Rise-Rise)>1.5 || std::abs(Flight.LastY-Edges[0].Y)>3.5) { return; }
				Run = Flight.Run;
			}
			else { Run /= Count-1; }
			Grade = Rise/Run;
			if (!(std::abs(Grade)>.12 && std::abs(Grade)<.8)) { return; }
			Valid = true;
			Center = Mean(0.,0.);
		}

		// Averaging one tread gives a linear path up the flight. Evaluate
		// again under the swing foot so the incline ends at the landing.
		double Mean(double X,double Y) const
		{
			double Z = Samples[0].Z;
			for (int J=0; J<Count; ++J)
			{
				Z += Rise * std::clamp(.5+(Y-Edges[J].At(X))/Run,0.,1.);
			}
			return Z;
		}

		FFlight ContinueFlight(double DeltaX, double DeltaY) const
		{
			if (!Stairs()) { return {}; }
			const double Last = Edges[Count-1].At(DeltaX)-DeltaY;
			return {Rise,Run,Last};
		}

		// A ray passing precisely through a seam can hit the vertical
		// riser instead of a tread. Retry on a slightly shifted lattice
		// only after a measured stair flight. Every accepted sample and
		// edge must still come from this frame's collision geometry.
		template<typename TTrace, typename TEdge>
		void FollowStairs(TTrace Probe, TEdge FindEdge, FFlight Flight)
		{
			if (Valid || Flight.Run<=0.) { return; }
			for (double Bias : {2.6,-2.6})
			{
				FProfile Candidate;
				Candidate.Trace([&](double Y){ return Probe(Y+Bias); },
					[&](double A,double B,double ZA,double ZB)
					{
						FEdge E = FindEdge(A+Bias,B+Bias,ZA,ZB);
						E.Y -= Bias;
						return E;
					},{Flight.Rise,Flight.Run,Flight.LastY-Bias});
				if (!Candidate.Stairs()) { continue; }
				for (int I=0; I<Candidate.Count; ++I) { Candidate.Edges[I].Y += Bias; }
				Candidate.Center = Candidate.Mean(0.,0.);
				// Distinguish an edge hit from a real change in the floor.
				int Agreed = 0;
				for (int I : {Radius-4,Radius,Radius+4})
				{
					const FPlane P = Samples[I].Hit ? Samples[I] : Probe(At(I));
					if (!P.Hit || !P.Flat()) { continue; }
					if (std::abs(Candidate.Height(0.,At(I))-P.Z)<2.) { ++Agreed; }
				}
				if (Agreed<2) { continue; }
				*this = Candidate;
				return;
			}
		}

		bool Stairs() const { return Valid && Count>0; }

		double MotionGrade() const { return Stairs() && Count==1 ? 0. : Grade; }

		static constexpr double SideReach = 21., ForwardReach = 4.*Spacing;
		static double Curve(double Distance, double Reach)
		{
			// Continue the tangent past the last measured sample.
			const double Inside = std::clamp(Distance,-Reach,Reach);
			return Inside*(2.*Distance-Inside);
		}
		double Bank(double X) const
		{
			return Samples[Radius].XGrade+2.*BendX*std::clamp(X,-SideReach,SideReach);
		}
		double Incline(double Y) const
		{
			return Grade+2.*BendY*std::clamp(Y,-ForwardReach,ForwardReach);
		}

		double Height(double X, double Y) const
		{
			if (!Valid) { return 0.; }
			if (!Stairs())
			{
				const double Plane = Center+Samples[Radius].XGrade*X+Grade*Y;
				return BendX==0. && BendY==0. ? Plane
					: Plane+BendX*Curve(X,SideReach)+BendY*Curve(Y,ForwardReach);
			}
			double Z = Samples[0].Z;
			for (int J=0; J<Count; ++J) { if (Y >= Edges[J].At(X)) { Z += Rise; } }
			return Z;
		}

		// Rolling a heel during toe-off changes the required heel
		// margin. Nudge inward before abandoning the occupied tread.
		bool HoldShift(double HeelX, double HeelY, double X, double Y, double Pad, bool Stable, double& Shift) const
		{
			const double Z = Height(X,Y+Shift);
			const int Last = Stable ? 3 : 0;
			for (int I=0; I<=Last; ++I)
			{
				const double Test = Shift-std::copysign(.65*I,Pad);
				if (std::abs(Test)<=(Stable ? HoldLimit : 15.) && Z==Height(X,Y+Test)
					&& Z>=Height(HeelX,HeelY+Test) && Z==Height(X,Y+Test+Pad)
					&& Z>=Height(HeelX,HeelY+Test+Pad))
				{
					Shift = Test;
					return true;
				}
			}
			return false;
		}

		double PlantShift(double HeelX, double HeelY, double ToeX, double ToeY, bool Stable = false) const
		{
			if (!Stairs()) { return 0.; }
			const double Middle = .5*(HeelY+ToeY);
			// On the flight suit the tread extends 5.89 cm behind the
			// ankle and 8.09 cm beyond the ball. Reserve that extra room
			// on the side facing the riser, allowing a slight overhang.
			const double Back = Stable && Grade<0. ? 6.4 : 3.;
			const double Front = Stable && Grade>0. ? 8.7 : 4.;
			double Low = Stable ? -17. : -12., High = -Low;
			for (int J=0; J<Count; ++J)
			{
				const auto& E = Edges[J];
				if (Middle >= E.At(.5*(HeelX+ToeX)))
				{
					Low = std::max({Low,E.At(HeelX)-HeelY+Back,E.At(ToeX)-ToeY+Back});
				}
				else
				{
					High = std::min({High,E.At(HeelX)-HeelY-Front,E.At(ToeX)-ToeY-Front});
				}
			}
			return Low<=High ? std::clamp(0.,Low,High) : 0.;
		}
	};

	// Four-stride, 30 degree retargeted slope loops. The toe and ankle
	// already climb in these poses. Remove that authored plane before
	// laying each boot on the measured surface to avoid climbing twice.
	struct FGrade
	{
		double Blend = 0.;
		double RunShare = 0.;
		double SprintShare = 0.;

		void Advance(const FProfile& Surface, double Dt, double Forward, double Speed, bool HoldDescent=false)
		{
			if (!(Dt>0. && Dt<.102)) { *this = {}; return; }
			const double Target = Surface.Valid ? std::clamp(Surface.MotionGrade()/.57735,-1.,1.)
				* Ease(.76,.96,Forward) * Ease(38.,126.,Speed) * (1.-.255*Ease(380.,590.,Speed)) : 0.;
			// An NPC follows the centre of each tread. Let the trailing
			// ankle clear its riser before returning to the level loop.
			const double Rate = HoldDescent && Blend<Target && Target<=0. ? 8. : 13.;
			Blend += (Target-Blend) * (1.-std::exp(-Rate*Dt));
			if (std::abs(Blend)<.002) { Blend = 0.; }
			SprintShare += (Ease(380.,590.,Speed)-SprintShare) * (1.-std::exp(-16.*Dt));
			RunShare += (Ease(175.,283.,Speed)-RunShare) * (1.-std::exp(-16.*Dt));
		}

		double SourceHeight(double Y, bool Ball) const
		{
			const double Up = Ball ? 10.-1.6*RunShare : 4.4-3.7*RunShare;
			// On descent the heel rises and the trailing toe tucks
			// much farther under the runner as the sprint takes over.
			const double Late = Ease(-12.,24.,-Y)*RunShare;
			const double Down = Ball ? 4.5 + Late*(3.8+9.*SprintShare) : 1.9+Late*(1.+5.*SprintShare);
			return Blend*(.57735*Y-(Blend>0. ? Up : -Down));
		}
		double Stride(double Flat, const FProfile& Surface) const
		{
			// Median tangent travel of a toe during contact. Root travel
			// differs by as much as seven cm after the retarget.
			const double Walk = Blend>0. ? 137.57 : 127.25;
			const double Jog = Blend>0. ? 201.04 : 211.89;
			const double Natural = Walk+RunShare*(Jog-Walk);
			double Length = Flat+std::abs(Blend)*(Natural-Flat);
			if (Surface.Stairs() && Surface.Count>1)
			{
				// Favour whole treads per step. Stay close to the source
				// cadence if the measured treads are particularly deep.
				const double Pair = 2.*Surface.Run;
				const double Full = Pair*std::round(Length/Pair);
				const double Shift = std::clamp(Full-Length,-.105*Length,.105*Length);
				Length += Shift*Ease(.08,.49,std::abs(Blend));
			}
			return Length;
		}
	};

	struct FPoint
	{
		double X,Y,Z;
	};

	struct FTread
	{
		double ToeOffset = 0.;
		bool Held = false;
		double Release = 0.;
	};

	struct FPlacement
	{
		double Shift = 0.;
		double Pitch = 0.;
		double Heel = 0.;
		double Toe = 0.;
		double Load = 0.;
		double Clearance = 0.;

		static FPlacement Resolve(const FProfile& Surface, const FPoint& Ankle, const FPoint& Ball,
			double Gap, double TravelClearance, const SpacePlayerStride::FFootfall* Catch,
			FTread* State = nullptr, bool Stable = false, double Dt = 0.)
		{
			FPlacement P;
			P.Load = 1.-Ease(1.,9.,Gap);
			const bool Landing = Stable && !Surface.Valid;
			Stable = Stable && Surface.Stairs();
			const double Motion = Stable ? Ease(1.4,5.8,TravelClearance) : 0.;
			const bool Loaded = !Stable || (Gap<=4.6 && TravelClearance<=4.6);
			// Both ends lie on one tread, so pitch is independent of its
			// height. Defer choosing that tread until the pitched toe is known.
			if (!Stable)
			{
				P.Shift = Surface.PlantShift(Ankle.X,Ankle.Y,Ball.X,Ball.Y)*P.Load;
				const double A = Ankle.Y+P.Shift;
				const double B = Ball.Y+P.Shift;
				P.Heel = Surface.Height(Ankle.X,A);
				P.Toe = Surface.Height(Ball.X,B);
				if (Surface.Stairs())
				{
					const double Top = std::max(P.Heel,P.Toe);
					const double Plane = Surface.Center+Surface.Grade*.5*(A+B);
					P.Heel = P.Toe = Top+(Plane-Top)*Ease(7.,19.,Gap);
				}
			}
			const double DX = Ball.X-Ankle.X;
			const double DY = Ball.Y-Ankle.Y;
			const double DZ = Ball.Z-Ankle.Z;
			const double Length = std::sqrt(DX*DX+DY*DY+DZ*DZ);
			if (Length>1.)
			{
				const double Want = std::asin(std::clamp((P.Toe-P.Heel-5.41)/Length,-.96,.96));
				const double Actual = std::asin(std::clamp(DZ/Length,-1.,1.));
				// Preserve the heel rise in the original toe-off.
				P.Pitch = P.Load * std::clamp(Want-Actual,-.42,.42)*(1.-Ease(8.,14.,-DZ));
			}
			P.Clearance = std::max({0.,Gap,TravelClearance*(1.-.76*P.Load)});
			if (Landing)
			{
				P.Clearance=std::max(P.Clearance,TravelClearance*(.56+.39*Ease(1.4,5.8,TravelClearance)));
			}
			if (Stable)
			{
				const double Pressure = (1.-Ease(3.8,7.,Gap))*(1.-Motion);
				P.Clearance = std::max(Gap-1.6*Pressure,TravelClearance*(.56+.39*Motion));
			}
			if (Catch) { P.Clearance = std::max(0.,Gap+Catch->Place(Gap,TravelClearance)); }
			if (State && !Surface.Stairs())
			{
				// A planted toe can still be bearing weight on the landing
				// after the previous riser leaves the measured section.
				// Carry the print only. No old floor height survives.
				if (Landing && State->Held && State->Release==0. && Gap<4.6
					&& TravelClearance<4.6 && std::abs(State->ToeOffset)<Surface.HoldLimit)
				{
					const double Flat = std::hypot(DX,DY);
					const double Span = Flat>1.e-5 ? std::cos(P.Pitch)-std::sin(P.Pitch)*DZ/Flat : 1.;
					P.Shift=State->ToeOffset+DY*(1.-Span);
				}
				else { *State = {}; }
			}
			if (Surface.Valid)
			{
				// Ankle pitch changes the toe's horizontal contact point.
				// A boot may roll over its toe, but cannot choose a different
				// tread each frame just because its heel is moving forward.
				const double Flat = std::hypot(DX,DY);
				const double Span = Flat>1.e-5 ? std::cos(P.Pitch)-std::sin(P.Pitch)*DZ/Flat : 1.;
				const double TX = Ankle.X+Span*DX, TY = Ankle.Y+Span*DY;
				const double Pad = Stable ? (Surface.Grade>0. ? 8.1 : -5.9)
					: Surface.Stairs() ? std::copysign(4.-1.3*P.Load,Surface.Grade) : 0.;
				if (Stable)
				{
					P.Shift = Surface.PlantShift(Ankle.X,Ankle.Y,TX,TY,true)*P.Load;
					const double Floor = std::max(Surface.Height(Ankle.X,Ankle.Y+P.Shift),Surface.Height(TX,TY+P.Shift));
					const double Mean = Surface.Mean(.5*(Ankle.X+TX),.5*(Ankle.Y+TY)+P.Shift);
					P.Heel = P.Toe = Floor+(Mean-Floor)*Ease(7.,19.,Gap);
				}
				if (State && Surface.Stairs())
				{
					if (State->Held)
					{
						double Shift = State->ToeOffset+(Ball.Y-TY);
						const double Height = Surface.Height(TX,TY+Shift);
						if (Loaded && State->Release==0. && Surface.HoldShift(Ankle.X,Ankle.Y,TX,TY,Pad,Stable,Shift))
						{
							P.Shift = Shift;
							P.Heel = P.Toe = Height;
						}
						else if (Stable && Dt>0. && Dt<.102)
						{
							// Limit release acceleration. The first frame after
							// a pinned toe can be an entire boot length ahead.
							const double Travel = P.Shift-Shift;
							const double Rate = std::min(1900.,std::max(State->Release,115.)+11900.*Dt);
							const double Limit = Rate*Dt;
							const bool Advance = std::abs(Travel)>Limit && std::abs(Shift)<52.;
							State->Release = Advance ? Rate : 0.;
							if (Advance)
							{
								P.Shift = std::clamp(Shift+std::copysign(Limit,Travel),-29.,29.);
								const double Floor = std::max(Surface.Height(TX,TY+P.Shift), Surface.Height(Ankle.X,Ankle.Y+P.Shift));
								P.Heel = P.Toe = Floor;
								P.Clearance = std::max(P.Clearance,5.5*Ease(1.5,15.,std::abs(Travel)));
							}
						}
					}
					State->ToeOffset = P.Shift+(TY-Ball.Y);
					State->Held = Loaded || State->Release>0.;
				}
				if (Stable && Surface.Rise>0. && TY<0.)
				{
					// Clear the next riser as the rear foot rolls off its
					// tread, before it has started moving forward.
					const double Arc = Ease(.05,5.,Gap)*(1.-Ease(6.,14.,Gap))*(1.-Ease(-14.,0.,TY));
					const double Ahead = Surface.Height(TX,TY+P.Shift+13.);
					P.Toe += std::max(0.,Ahead-P.Toe)*Arc;
				}
				// A high swing already supplies some of the margin.
				const double Lift = Surface.Stairs() ? P.Clearance*std::min(1.,P.Clearance*.08) : 0.;
				P.Heel = std::max(P.Heel,Surface.Height(Ankle.X,Ankle.Y+P.Shift+Pad)-Lift);
				P.Toe = std::max(P.Toe,Surface.Height(TX,TY+P.Shift+Pad)-Lift);
			}
			P.Load *= 1.-.7*Motion;
			return P;
		}

		// Call after the ankle tilt so the toe cannot end below its tread.
		double Raise(double AnkleZ, double BallZ) const
		{
			return std::clamp(std::max(Heel+7.85-AnkleZ,Toe+2.44-BallZ)+Clearance,-44.,48.);
		}
	};

	// The downhill take pulls the old heel back as it joins the
	// steady stride. Limit retreat while the toe is still loaded.
	inline double RetreatGuard(double PreviousMinusToe, double Lift, double Dt)
	{
		if (!(Dt>0. && Dt<.102 && PreviousMinusToe>0. && PreviousMinusToe<45.)) { return 0.; }
		const double Allowance = (21.+140.*Ease(1.,12.,Lift))*Dt;
		return std::clamp(PreviousMinusToe-Allowance,0.,30.);
	}

	// A brief streaming hitch can span the middle of a weight transfer.
	// Advance its clock without treating the spike as a teleport. Large
	// displacements, falls, hard turns and changes of support still reset.
	inline double ContactTime(double Dt,double Travel,double Speed,double Climb,double Alignment)
	{
		if (!(Dt>=.102 && Dt<.21 && Travel<98. && std::abs(Climb)<64. && Alignment>.975
			&& std::abs(Travel-Dt*Speed)<4.+.29*Travel)) { return Dt; }
		return Speed<12. && Travel<2. ? .05 : .096;
	}

	// Changing treads can demand most of a leg's spare reach in
	// one frame. Flex into the catch over several frames. The limb
	// solver remains length-limited during the approach.
	inline double Flex(double Previous, double Demand, double Dt)
	{
		const double Step = std::clamp(Dt,0.,.05);
		const double Delta = (Demand-Previous)*(1.-std::exp(-(Demand<Previous ? 28. : 13.)*Step));
		return Previous+std::clamp(Delta,-106.*Step,90.*Step);
	}

	// Project onto the reach sphere vertically first. A straight
	// projection toward the hip can pull a descending heel back into
	// the preceding riser or drag the rear toe through the next one.
	inline double PreserveTread(double Horizontal, double Leg, double Distance)
	{
		const double Rest = std::max(0.,Leg*Leg-Horizontal*Horizontal);
		return std::clamp(Distance-std::sqrt(Rest),0.,18.);
	}

	// Limit pelvis height to keep a loaded leg inside its measured reach.
	// A swinging foot cannot pull the opposite hip down.
	inline double ReachLimit(double SpanCm, double LegCm, double HipZ, double FootZ, double Load, double Level)
	{
		const double Vertical = std::sqrt(std::max(0.,LegCm*LegCm-SpanCm*SpanCm));
		return std::clamp(FootZ+Vertical-HipZ-Level,-18.,0.)*Load;
	}
}
