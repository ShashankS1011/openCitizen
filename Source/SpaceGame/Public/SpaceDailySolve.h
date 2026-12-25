#pragma once

#include "SpaceDaily.h"

// Where the palms and elbows go for a step of an act (SpaceDaily.h), on a body as it stands or sits this
// instant. Same directions as there. No engine types: the preview tool and the tests use this very code.
namespace SpaceDaily
{
	struct FSpin { double W = 1.; FVec V; };
	inline FSpin operator*(const FSpin& A, const FSpin& B) { return {A.W*B.W-A.V.Dot(B.V), B.V*A.W+A.V*B.W+A.V.Cross(B.V)}; }
	inline FVec Apply(const FSpin& Q, const FVec& V) { const FVec T = Q.V.Cross(V)*2.; return V+T*Q.W+Q.V.Cross(T); }

	/** Fingers, out of the palm, and towards the thumb. */
	struct FTurn { FVec F, P, T; };
	inline FTurn TurnOf(const FVec& Finger, const FVec& Palm, bool bRight)
	{
		FTurn Out;
		Out.F = Finger.Unit({0.,1.,0.});
		Out.P = (Palm-Out.F*Palm.Dot(Out.F)).Unit(std::abs(Out.F.Z) < .9 ? FVec{0.,0.,-1.} : FVec{0.,1.,0.});
		Out.T = bRight ? Out.F.Cross(Out.P) : Out.P.Cross(Out.F);
		return Out;
	}

	/** The turn that takes one set of hand axes to another, or part of the way. */
	inline FSpin Between(const FTurn& A, const FTurn& B)
	{
		// The rotation matrix B*A' as a quaternion (both sets are of the same hand).
		const auto M = [&](int R, int C)
		{
			const auto At = [](const FVec& V, int I) { return I == 0 ? V.X : I == 1 ? V.Y : V.Z; };
			return At(B.F,R)*At(A.F,C)+At(B.P,R)*At(A.P,C)+At(B.T,R)*At(A.T,C);
		};
		const double Trace = M(0,0)+M(1,1)+M(2,2);
		FSpin Q;
		if (Trace > 0.) { const double S = std::sqrt(Trace+1.)*2.; Q = {.25*S, {(M(2,1)-M(1,2))/S, (M(0,2)-M(2,0))/S, (M(1,0)-M(0,1))/S}}; }
		else if (M(0,0) > M(1,1) && M(0,0) > M(2,2)) { const double S = std::sqrt(1.+M(0,0)-M(1,1)-M(2,2))*2.; Q = {(M(2,1)-M(1,2))/S, {.25*S, (M(0,1)+M(1,0))/S, (M(0,2)+M(2,0))/S}}; }
		else if (M(1,1) > M(2,2)) { const double S = std::sqrt(1.+M(1,1)-M(0,0)-M(2,2))*2.; Q = {(M(0,2)-M(2,0))/S, {(M(0,1)+M(1,0))/S, .25*S, (M(1,2)+M(2,1))/S}}; }
		else { const double S = std::sqrt(1.+M(2,2)-M(0,0)-M(1,1))*2.; Q = {(M(1,0)-M(0,1))/S, {(M(0,2)+M(2,0))/S, (M(1,2)+M(2,1))/S, .25*S}}; }
		if (Q.W < 0.) { Q = {-Q.W, Q.V*-1.}; }
		return Q;
	}
	inline FSpin Part(const FSpin& Q, double T)
	{
		const double S = Q.V.Size();
		if (S < 1.e-8) { return {}; }
		const double Half = std::atan2(S, Q.W)*T;
		return {std::cos(Half), Q.V*(std::sin(Half)/S)};
	}
	inline FTurn Turned(const FTurn& A, const FSpin& Q) { return {Apply(Q, A.F), Apply(Q, A.P), Apply(Q, A.T)}; }
	inline FTurn Mix(const FTurn& A, const FTurn& B, double T) { return Turned(A, Part(Between(A, B), T)); }

	struct FAxes { FVec O, X{1.,0.,0.}, Y{0.,1.,0.}, Z{0.,0.,1.}; FVec Way(const FVec& V) const { return X*V.X+Y*V.Y+Z*V.Z; } FVec At(const FVec& V) const { return O+Way(V); } };

	/** The body this instant, before the act touches its arms. Left first. */
	struct FBones
	{
		FVec Shoulder[2], Elbow[2], Wrist[2];
		FTurn Hand[2];
		double Upper = 28., Fore = 27., Span = 1.; // Span: this hand against an ordinary one
		FAxes Chest, Mouth, Hip, Work;
		FVec Place[3];                             // where the left's, the right's and the second thing stand
		FGrip Gun = GripOf(EItem::Gun);
		const FGrip& Grip(EItem Item) const { return Item == EItem::Gun ? Gun : GripOf(Item); }
	};

	constexpr double PalmAhead = 7.012, PalmOut = 2.049; // from the wrist to the hollow of the palm

	/** What the body does for an act, in the terms the skeleton is turned by. Radians, centimetres. */
	struct FTrunk
	{
		double Lean = 0., Turn = 0., Side = 0.;    // of the back, from the hips up: ahead, to the right, to the right
		double Nod = 0., Look = 0., Tilt = 0.;     // of the head on it: down, to the right, to the right
		double Drop = 0., Back = 0.;               // the hips, over feet that stay where they are
		double Foot = 0.;                          // the right one up behind them, its sole on a wall
	};

	/** Whoever reaches a little lower bends the back and leaves the knees all but straight; only for what is well down do the knees do it. */
	inline bool& BackFirst() { static bool bBack = true; return bBack; }

	inline FTrunk TrunkOf(const FBody& B, double Weight, bool bFeetFree)
	{
		const double W = Ease(Weight);
		FTrunk Out;
		const double Stoop = bFeetFree ? 0. : B.Stoop;
		// (A painter and somebody with a hand scanner stood in half a knee bend, 18 cm down, before a board at the height of the chest.)
		const double Low = std::clamp((Stoop-.45)/.35, 0., 1.), Knees = BackFirst() ? .35+.65*Low*Low*(3.-2.*Low) : 1.;
		const double Bow = B.Lean+(.38+.45*(1.-Knees))*Stoop;
		Out.Lean = Bow*W; Out.Turn = B.Turn*W; Out.Side = B.Side*W;
		// (Somebody bent over still looks ahead, but for what the act asks.)
		Out.Nod = (B.Nod-.42*Bow)*W; Out.Look = B.Glance*W; Out.Tilt = B.Tilt*W;
		Out.Drop = 42.*Stoop*Knees*W; Out.Back = 24.*Stoop*Knees*W; Out.Foot = bFeetFree ? 0. : B.Foot*W;
		return Out;
	}

	/** Hands that come short bring the whole back with them: how much further to bend. */
	inline double BendFor(double Short) { return std::clamp(Short/44., 0., .30); }

	struct FArm
	{
		bool bFree = true;     // nothing to do: leave the clip's arm alone
		FVec Palm, Wrist, Elbow;
		FTurn Hand;
		double Close = .2, Index = .2;
		double Bent = 0., Short = 0.; // degrees at the wrist; how far out of reach it is
		double Share = 0.;     // how far the hand is the act's own rather than the clip's
	};

	/** A thing in a hand: where its origin is and which way it lies. */
	inline FAxes ItemIn(const FArm& Arm, const FGrip& Grip)
	{
		const auto Way = [&](const FVec& V) { return Arm.Hand.F*V.X+Arm.Hand.P*V.Y+Arm.Hand.T*V.Z; };
		FAxes Out;
		Out.O = Arm.Palm+Way(Grip.At);
		Out.Z = Way(Grip.Z).Unit();
		const FVec X = Way(Grip.X);
		Out.X = (X-Out.Z*X.Dot(Out.Z)).Unit({1.,0.,0.});
		Out.Y = Out.Z.Cross(Out.X)*-1.; // (a model's own Y is on its right, as the engine has it)
		return Out;
	}

	inline bool bSoftReach = true;

	class FSolver
	{
	public:
		FSolver(const FShown& InShown, const FBones& InBones) : Shown(InShown), Bones(InBones)
		{
			const bool bLeftLast = Leans(0);
			for (int I = 0; I < 2; ++I) { const int Side = bLeftLast ? 1-I : I; Arms[Side] = One(Side); }
			if (Shown.Clip.Of && Shown.Clip.Of->bStick && Shown.Clip.Share > 0.) { OneStick(); }
		}
		const FArm& Arm(int Side) const { return Arms[Side]; }
		/** How firmly the fingers have hold of something while the arm goes by a captured clip. */
		double Held(int Side) const { return Shown.Item[Side] != EItem::None ? Ease(std::min(Shown.Clip.Share, Shown.Weight)) : 0.; }

	private:
		bool Leans(int Side) const { return Shown.Hand[Side].To.In == EFrame::Other || Shown.Hand[Side].From.In == EFrame::Other; }

		/** What the hand holds, or is about to take up. */
		EItem ItemOf(int Side, const FHand& H) const
		{
			const FAct& Plan = ActOf(Shown.Act);
			if (H.In == EFrame::Second) { return Plan.Second; }
			if (H.Held != EItem::None) { return H.Held; }
			if (Shown.Item[Side] != EItem::None) { return Shown.Item[Side]; }
			return (Side == 1) != Shown.Mirrored ? Plan.R : Plan.L;
		}

		struct FEnd { FVec Palm; FTurn Hand; FVec Pole; };

		/** Way: 0 where they set out from, 1 where they are going, or below zero for the one place a hand is at all along. */
		FEnd Reach(int Side, const FHand& H, double Way = -1.) const
		{
			const bool bRight = Side == 1;
			const double Sign = bRight ? 1. : -1.;
			FEnd Out;
			const FTurn& Clip = Bones.Hand[Side];
			if (H.In == EFrame::Hang)
			{
				Out.Hand = Clip;
				Out.Palm = Bones.Wrist[Side]+(Clip.F*PalmAhead+Clip.P*PalmOut)*Bones.Span;
				const FVec Line = (Bones.Wrist[Side]-Bones.Shoulder[Side]).Unit(), Knee = Bones.Elbow[Side]-Bones.Shoulder[Side];
				Out.Pole = (Knee-Line*Knee.Dot(Line)).Unit({.2*Sign,-.9,-.2});
				return Out;
			}
			FAxes Frame;
			switch (H.In)
			{
			case EFrame::Chest: Frame = Bones.Chest; break;
			case EFrame::Mouth: Frame = Bones.Mouth; break;
			case EFrame::Hip: Frame = Bones.Hip; break;
			case EFrame::Work: Frame = Bones.Work; break;
			case EFrame::Rest: Frame = Bones.Work; Frame.O = Bones.Place[Side]; break;
			case EFrame::Second: Frame = Bones.Work; Frame.O = Bones.Place[2]; break;
			default:
				// (A hand that lets go of a thing, or comes to it, goes by where that was or will be, not by where the other hand swings it.)
				Frame = ItemIn(Way < 0. || Leans(1-Side) ? Arms[1-Side] : One(1-Side, Way), Bones.Grip(ItemOf(1-Side, Way == 0. ? Shown.Hand[1-Side].From : Shown.Hand[1-Side].To)));
				break;
			}
			const FGrip& Grip = Bones.Grip(ItemOf(Side, H));
			const FVec At = Frame.At(H.At);
			if (H.Point == EPoint::Item && Grip.Top > 0. && H.In == EFrame::Chest)
			{
				// Whatever can be spilt stays level, however far they bend.
				Frame.Z = {0.,0.,1.};
				Frame.Y = FVec{Frame.Y.X, Frame.Y.Y, 0.}.Unit({0.,1.,0.});
				Frame.X = Frame.Y.Cross(Frame.Z);
			}
			const FVec A = Frame.Way(H.Finger), B = Frame.Way(H.Palm);
			if (H.Point == EPoint::Item)
			{
				// From the way the thing lies to the hand that holds it so.
				const FVec Z = B.Unit(), X = (A-Z*A.Dot(Z)).Unit({1.,0.,0.}), C = Z.Cross(X)*Sign;
				const FVec GZ = Grip.Z.Unit(), GX = (Grip.X-GZ*Grip.X.Dot(GZ)).Unit({1.,0.,0.}), GC = GZ.Cross(GX);
				Out.Hand.F = X*GX.X+Z*GZ.X+C*GC.X;
				Out.Hand.P = X*GX.Y+Z*GZ.Y+C*GC.Y;
				Out.Hand.T = X*GX.Z+Z*GZ.Z+C*GC.Z;
				Out.Palm = At-(Out.Hand.F*Grip.At.X+Out.Hand.P*Grip.At.Y+Out.Hand.T*Grip.At.Z);
			}
			else
			{
				Out.Hand = TurnOf(A, B, bRight);
				Out.Palm = At;
				// (With the head sunk on the chest the place under the chin is inside the chest.)
				if (H.In == EFrame::Mouth && ItemOf(Side, H) == EItem::None) { Out.Palm = Out.Palm+Bones.Chest.Y*std::max(0., 13.-(At-Bones.Chest.O).Dot(Bones.Chest.Y)); }
				if (H.Point != EPoint::Palm)
				{
					FArm Here;
					Here.Palm = {0.,0.,0.}; Here.Hand = Out.Hand;
					const FAxes Thing = ItemIn(Here, Grip);
					FVec Point = Thing.O+Thing.X*Grip.Tip.X+Thing.Z*Grip.Tip.Z;
					if (H.Point == EPoint::Rim)
					{
						const FVec Near = Frame.Y*-1.;
						Point = Thing.O+Thing.Z*Grip.Top+(Near-Thing.Z*Near.Dot(Thing.Z)).Unit()*Grip.Radius;
					}
					Out.Palm = At-Point;
				}
			}
			const FVec Pole = H.Pole.Size() > .01 ? Bones.Chest.Way(H.Pole) : FVec{.62*Sign,-.50,-.74};
			Out.Pole = Pole.Unit();
			return Out;
		}

		FArm One(int Side, double Fixed = -1.) const
		{
			const FReach& Way = Shown.Hand[Side];
			FArm Out;
			const bool bStays = Way.From.In == Way.To.In;
			const FEnd A = Reach(Side, Way.From, bStays ? -1. : 0.), B = Reach(Side, Way.To, bStays ? -1. : 1.), Clip = Reach(Side, {});
			const double T = std::clamp(Fixed < 0. ? Way.T : Fixed, 0., 1.);
			const double Own = Mix(Way.From.In == EFrame::Hang ? 0. : 1., Way.To.In == EFrame::Hang ? 0. : 1., T)*Shown.Weight;
			Out.Close = Mix(Way.From.Close, Way.To.Close, T);
			const auto Finger = [](const FHand& H) { return H.Index < 0. ? H.Close : H.Index; };
			Out.Index = Mix(Finger(Way.From), Finger(Way.To), T);
			Out.Share = Own;
			if (Own <= .0005)
			{
				Out.Palm = Clip.Palm; Out.Hand = Clip.Hand; Out.Wrist = Bones.Wrist[Side]; Out.Elbow = Bones.Elbow[Side];
				return Out;
			}
			Out.bFree = false;
			FVec Palm = Mix(A.Palm, B.Palm, T);
			FTurn Hand = Mix(A.Hand, B.Hand, T);
			FVec Pole = Mix(A.Pole, B.Pole, T);
			// Up a little and round the body on the way, never through it.
			const double Far = (B.Palm-A.Palm).Size(), Hump = 16.*T*T*(1.-T)*(1.-T);
			Palm.Z += std::min(Far*.10, 5.)*Hump;
			{
				// A way that leads through the middle of them bends out as a whole, on the side it passes.
				const FVec P = A.Palm-Bones.Chest.O, Q = B.Palm-Bones.Chest.O;
				const double Px = P.Dot(Bones.Chest.X), Py = P.Dot(Bones.Chest.Y)+1., Dx = Q.Dot(Bones.Chest.X)-Px, Dy = Q.Dot(Bones.Chest.Y)+1.-Py;
				const double At = std::clamp(-(Px*Dx+Py*Dy)/std::max(Dx*Dx+Dy*Dy, 1.), 0., 1.), Nx = Px+Dx*At, Ny = Py+Dy*At, Clear = std::sqrt(Nx*Nx+Ny*Ny);
				const double Ox = Nx+(Side ? 3. : -3.), Oy = Ny+2., Long = std::max(std::sqrt(Ox*Ox+Oy*Oy), 1.), Level = Mix(P.Z, Q.Z, At);
				const double Push = std::max(0., 20.-Clear)*4.*At*(1.-At)*Hump*std::clamp((Level+68.)/14., 0., 1.)*std::clamp((14.-Level)/14., 0., 1.);
				Palm = Palm+Bones.Chest.X*(Ox/Long*Push)+Bones.Chest.Y*(Oy/Long*Push);
			}
			{
				const FVec In = Palm-Bones.Chest.O;
				const double X = In.Dot(Bones.Chest.X), Y = In.Dot(Bones.Chest.Y), Z = In.Dot(Bones.Chest.Z);
				// (As an oval, deeper in front than behind: it slides round to the side it is on, so a hand that goes behind the back goes past the hip.)
				const double Away = Y+1., Ex = X/21., Ey = Away/(Away > 0. ? 20. : 13.), Out_ = std::sqrt(Ex*Ex+Ey*Ey);
				const double High = std::clamp((Z+68.)/10., 0., 1.)*std::clamp((9.-Z)/8., 0., 1.)*std::min(1., Hump*1.3);
				if (Out_ < 1.)
				{
					const double More = (1./std::max(Out_, .2)-1.)*High;
					Palm = Palm+Bones.Chest.X*(X*More)+Bones.Chest.Y*(Away*More);
				}
			}
			{
				// Nor through the shoulder: from the face to their side it comes down in front of it.
				// (How far depends on the whole way, not on where it is just now: a push that came on by itself would be a jerk.)
				const FVec Whole = B.Palm-A.Palm, Off = Bones.Shoulder[Side]-A.Palm;
				const double At = std::clamp(Off.Dot(Whole)/std::max(Whole.Dot(Whole), 1.), 0., 1.), Clear = (Off-Whole*At).Size();
				Palm = Palm+Bones.Chest.Y*(std::max(0., 27.-Clear)*4.*At*(1.-At)*Hump);
			}
			{
				// A hand that turns far over on its way goes by the way it lies of itself. Turned straight from the one hold to the other
				// it pointed back up its own arm for a moment, and the wrist gave way now to one side, now to the other.
				// (What can be spilt keeps to the straight way: that is level.)
				const FSpin All = Between(A.Hand, B.Hand);
				const double Wide = std::clamp((2.*std::atan2(All.V.Size(), All.W)-1.1)/.9, 0., 1.);
				const EItem Held = Shown.Item[Side];
				if (Wide > 0. && T > 0. && T < 1. && !(Held != EItem::None && Bones.Grip(Held).Top > 0.))
				{
					// (As it lies half way, and the same all along: followed from frame to frame, the shorter way round could change sides.)
					FVec At = Mix(A.Palm, B.Palm, .5)+Bones.Chest.Y*4.; double Far_ = 0.;
					const FVec Elbow = ElbowOf(Side, At, Mix(A.Pole, B.Pole, .5), Far_), Fore = (At-Elbow).Unit();
					const FTurn Easy = TurnOf(Fore, Bones.Chest.X*(Side ? -.8 : .8)-Bones.Chest.Z*.35-Bones.Chest.Y*.5, Side == 1);
					const FTurn By = Mix(Mix(A.Hand, B.Hand, .5), Easy, Wide);
					Hand = Mix(Mix(A.Hand, By, T), Mix(By, B.Hand, T), T);
				}
			}
			if (Shown.Weight < 1.)
			{
				const double W = Ease(Shown.Weight);
				Palm = Mix(Clip.Palm, Palm, W); Hand = Mix(Clip.Hand, Hand, W); Pole = Mix(Clip.Pole, Pole, W);
			}
			const auto Carried = [](EFrame In) { return In == EFrame::Chest || In == EFrame::Hip ? 1. : 0.; };
			const double Free = bSoftReach ? Mix(Carried(Way.From.In), Carried(Way.To.In), T) : 0.;
			// The wrist gives only so far; past that the whole hand comes round with the forearm.
			const double Most = 1.02;
			for (int Pass = 0; Pass < 6; ++Pass)
			{
				Out.Wrist = Palm-(Hand.F*PalmAhead+Hand.P*PalmOut)*Bones.Span;
				Out.Elbow = ElbowOf(Side, Out.Wrist, Pole, Out.Short, Free);
				const FVec Fore = (Out.Wrist-Out.Elbow).Unit();
				const double Angle = std::acos(std::clamp(Fore.Dot(Hand.F), -1., 1.));
				Out.Bent = Angle*57.29578;
				if (Angle <= Most) { break; }
				if (Pass == 5)
				{
					// On the way from one hold to another it can ask for more than any wrist has: the arm stays and the hand follows it.
					const double Over = (Angle-1.22)*Own;
					if (Over > 0.)
					{
						const FVec Last = Hand.F.Cross(Fore).Unit();
						Hand = Turned(Hand, {std::cos(.5*Over), Last*std::sin(.5*Over)});
						Palm = Out.Wrist+(Hand.F*PalmAhead+Hand.P*PalmOut)*Bones.Span;
						Out.Bent = (Angle-Over)*57.29578;
					}
					break;
				}
				const FVec Axis = Hand.F.Cross(Fore).Unit();
				const double Back = (Angle-Most)*Own*.5;
				Hand = Turned(Hand, {std::cos(Back), Axis*std::sin(Back)});
			}
			Out.Palm = Palm; Out.Hand = Hand;
			return Out;
		}

		/** Both hands of a clip on one long thing: it passes through the hand that has it, its head stands on the ground, and the lower hand comes to it. */
		void OneStick()
		{
			const int Top = Shown.Item[1] != EItem::None ? 1 : 0, Low = 1-Top;
			const double Share = Ease(std::min(Shown.Clip.Share, Shown.Weight));
			if (Shown.Item[Top] == EItem::None || !Arms[Top].bFree || !Arms[Low].bFree || Share <= .0005) { return; }
			const FGrip& Grip = Bones.Grip(Shown.Item[Top]);
			const double Long = -Grip.At.Z; // from the hand to the head
			const FVec Up = Arms[Top].Palm, Other = Arms[Low].Palm;
			// (It lies as theirs lay; ours has another length, so both hands go up or down with it by what that leaves.)
			FVec Down = (FVec{Other.X-Up.X, Other.Y-Up.Y, std::min(Other.Z-Up.Z, -12.)}+Bones.Hip.Y*2.).Unit({0.,.4,-.9});
			const double Lift = std::clamp(Long*-Down.Z+1.-Up.Z, -11., 11.), Steep = std::clamp((Up.Z+Lift-1.)/Long, .45, .999), Flat = std::sqrt(1.-Steep*Steep);
			const FVec Way = FVec{Down.X, Down.Y, 0.}.Unit({0.,1.,0.});
			Down = {Way.X*Flat, Way.Y*Flat, -Steep};
			const auto Hold = [&](int Side, const FVec& Palm, const FVec& Along)
			{
				FArm& Arm = Arms[Side];
				const FTurn& Is = Arm.Hand;
				// The fist turns no further than it must to have the stick through it.
				const FVec Axis = Is.F*Along.X+Is.P*Along.Y+Is.T*Along.Z, To = Side == Top || Axis.Dot(Down) < 0. ? Down*-1. : Down, Round = Axis.Cross(To);
				const double Angle = std::atan2(Round.Size(), Axis.Dot(To))*Share;
				const FTurn Hand = Turned(Is, {std::cos(.5*Angle), Round.Unit()*std::sin(.5*Angle)});
				const FVec At = Mix(Arm.Palm, Palm, Share), Middle = (Bones.Shoulder[Side]+Bones.Wrist[Side])*.5;
				const FVec Pole = (Bones.Elbow[Side]-Middle).Unit();
				Arm.Wrist = At-(Hand.F*PalmAhead+Hand.P*PalmOut)*Bones.Span;
				Arm.Elbow = ElbowOf(Side, Arm.Wrist, Pole, Arm.Short);
				Arm.Palm = Arm.Wrist+(Hand.F*PalmAhead+Hand.P*PalmOut)*Bones.Span; Arm.Hand = Hand;
				Arm.Bent = std::acos(std::clamp((Arm.Wrist-Arm.Elbow).Unit().Dot(Hand.F), -1., 1.))*57.29578;
				Arm.bFree = false; Arm.Share = Share; Arm.Close = Arm.Index = Grip.Close;
			};
			Hold(Top, Up+FVec{0.,0.,Lift}, Grip.Z);
			// (Where that arm would not reach it, further up; not so far that the fists meet.)
			double At = std::clamp((Other-Up).Dot(Down), 16., 62.);
			for (int Pass = 0; Pass < 4; ++Pass)
			{
				const FVec To = Arms[Top].Palm+Down*At+(Bones.Wrist[Low]-Other)-Bones.Shoulder[Low];
				At = std::max(14., At-std::max(0., To.Size()-.985*(Bones.Upper+Bones.Fore)));
			}
			Hold(Low, Arms[Top].Palm+Down*At, {0.,0.,1.});
		}

		/** Free, 0 to 1: what is only carried along need not be where it was asked for to the centimetre. Near the end of its reach such an
			arm gives way gradually; against a hard stop the elbow stood still and then sprang open at every stride. */
		FVec ElbowOf(int Side, FVec& Wrist, const FVec& Pole, double& Short, double Free = 0.) const
		{
			const FVec From = Bones.Shoulder[Side], To = Wrist-From;
			const double Most = .992*(Bones.Upper+Bones.Fore), Least = std::abs(Bones.Upper-Bones.Fore)+1.5;
			const double Want = To.Size(), Eases = .92*(Bones.Upper+Bones.Fore), Soft = Want > Eases ? Eases+(Most-Eases)*(1.-std::exp(-(Want-Eases)/(Most-Eases))) : Want;
			const double Far = std::clamp(std::min(Want, Most)+(Soft-std::min(Want, Most))*Free, Least, Most);
			Short = std::max(0., Want-Most);
			const FVec Dir = To.Unit();
			const FVec Bend = (Pole-Dir*Pole.Dot(Dir)).Unit({0.,-1.,0.});
			const double Cos = std::clamp((Bones.Upper*Bones.Upper+Far*Far-Bones.Fore*Bones.Fore)/(2.*Bones.Upper*Far), -1., 1.);
			Wrist = From+Dir*Far;
			return From+(Dir*Cos+Bend*std::sqrt(1.-Cos*Cos))*Bones.Upper;
		}

		const FShown& Shown;
		const FBones& Bones;
		FArm Arms[2];
	};
}
