#pragma once

#include <algorithm>
#include <cmath>
#include <string_view>

// Coordinates in cm relative to the pelvis. The chest turns the frame with
// the performer and both arms are reflected into the same outward half-space.
namespace SpaceShoulders
{
	struct FPoint
	{
		double Out = 0., Front = 0., Up = 0.;

		FPoint operator+(const FPoint& B) const { return {Out+B.Out, Front+B.Front, Up+B.Up}; }
		FPoint operator-(const FPoint& B) const { return {Out-B.Out, Front-B.Front, Up-B.Up}; }
		FPoint operator*(double N) const { return {Out*N, Front*N, Up*N}; }
		double Dot(const FPoint& B) const { return Out*B.Out + Front*B.Front + Up*B.Up; }
		double Length() const { return std::sqrt(Dot(*this)); }
	};

	struct FArm
	{
		FPoint Shoulder, Elbow, Wrist;
	};

	struct FPocket
	{
		// Bone-local centre of the outer panel, in cm.
		double X = 0., Y = 0., Z = 0.;
	};

	struct FShape
	{
		double Chest = 0., Waist = 0., Front = 0., Back = 0., Upper = 0., Cuff = 0.;
		FPocket Left{}, Right{};
	};

	// The table lives in read-only storage. No garment assets or rig objects
	// are touched by the worker thread evaluating the pose.
	inline FShape Profile(std::string_view Name)
	{
		static constexpr struct { std::string_view Mesh; FShape Dimensions; } Cuts[] = {
#include "SpaceSleeveProfiles.inl"
		};
		// A cooked FName can inherit its case from an earlier load.
		const auto Lower = [](char C) { return C>='A' && C<='Z' ? C+('a'-'A') : C; };
		for (const auto& Cut : Cuts)
		{
			if (Name.size()==Cut.Mesh.size() && std::equal(Name.begin(),Name.end(),Cut.Mesh.begin(),
				[&](char A, char B) { return Lower(A)==Lower(B); }))
			{
				return Cut.Dimensions;
			}
		}
		return {};
	}

	// A rig can be wearing an unmeasured outfit, including the stock body.
	inline FShape FromBind(double Span)
	{
		const double Scale = std::clamp(Span / 35., .84, 1.18);
		return {17.7*Scale, 19.5*Scale, 15.5*Scale, 13.5*Scale, 5.8*Scale, 4.3*Scale};
	}

	inline double Ease(double A, double B, double V)
	{
		const double T = std::clamp((V-A)/(B-A),0.,1.);
		return T*T*(3.-2.*T);
	}

	// Transport the actor's elbow plane with the arm. Fade out before
	// either hinge goes straight, where a bend normal becomes undefined.
	inline double Roll(double Bend, double Cosine, double Sine, double Limit)
	{
		const double Weight = Ease(.08,.38,Bend)*Ease(-.72,-.29,Cosine);
		return Weight>0. ? Limit*std::tanh(std::atan2(Sine,Cosine)/.52)*Weight : 0.;
	}

	// An authored open-palm accent can cross the centre of the chest.
	// Retain its path once it has actually cleared the front of the shirt.
	// The resting hand and the approach still need the full sleeve solve.
	inline double Accent(const FShape& Cut, const FArm& Arm, double Weight)
	{
		if (Weight<=0. || Arm.Shoulder.Up<19. || Cut.Front<=0.) { return 0.; }
		return .87*Ease(.18,.72,Weight)*Ease(.32,.77,Arm.Wrist.Up/Arm.Shoulder.Up)*
			Ease(.72,1.20,Arm.Wrist.Front/(Cut.Front+Cut.Cuff));
	}

	// A smooth lower bound lets the elbow continue to move when the sleeve
	// brushes the jacket. Pinning to the side produces a conspicuous pop.
	inline double Lift(double Current, double Lower, double Blend)
	{
		const double Delta = Lower-Current;
		return .5*(Delta+std::sqrt(Delta*Delta+Blend*Blend*4.));
	}

	inline double Side(const FShape& Cut, const FPoint& At, double ShoulderZ, double Layer)
	{
		const double Height = At.Up / ShoulderZ;
		const double Width = Cut.Waist+(Cut.Chest-Cut.Waist)*Ease(.16,.52,Height);
		const double Depth = At.Front >= 0. ? Cut.Front : Cut.Back;
		const double D = std::abs(At.Front)/(Depth+Layer);
		// A rounded rectangle leaves room for pockets. Beyond the front
		// of the jacket a gesture is free to cross the centre line again.
		const double Body = (1.-Ease(.85,1.20,D))/(1.+.72*D*D*D*D);
		const double Hem = 1.-.21*Ease(.03,.42,-Height);
		return ((Width+.45)*Hem+Layer)*Body;
	}

	// Change abduction, retaining the recorded fore/aft swing and bone length.
	inline FPoint Open(const FPoint& Link, double Width)
	{
		const double L = Link.Length();
		const double Out = std::clamp(Width,-L,L);
		const double PlanarSq = Link.Front*Link.Front+Link.Up*Link.Up;
		if (PlanarSq<1.e-6) { return Link; }
		const double Ratio = std::sqrt(std::max(0.,L*L-Out*Out)/PlanarSq);
		return {Out,Link.Front*Ratio,Link.Up*Ratio};
	}

	// A planted wrist constrains the elbow to a circle. Choose its closest
	// point to the relaxed elbow, compensating for the new shoulder width.
	inline FArm Pin(const FArm& Raw, FPoint Shoulder, FPoint Preferred)
	{
		const double Upper = (Raw.Elbow-Raw.Shoulder).Length();
		const double Lower = (Raw.Wrist-Raw.Elbow).Length();
		const FPoint Offset = Shoulder-Raw.Shoulder;
		const FPoint Reach = Raw.Wrist-Raw.Shoulder;
		const double MaxReach = Upper+Lower;
		const double A = Offset.Dot(Offset);
		if (A>1.e-8)
		{
			const double B = Reach.Dot(Offset);
			const double Slack = std::max(0.,MaxReach*MaxReach-Reach.Dot(Reach));
			const double Limit = (B+std::sqrt(B*B+A*Slack))/A;
			Shoulder = Raw.Shoulder+Offset*std::clamp(1.-Lift(Limit,1.,.043),0.,1.);
		}
		const FPoint Delta = Raw.Wrist-Shoulder;
		const double D = Delta.Length();
		if (D<std::abs(Upper-Lower)+.1 || D>MaxReach+.0001) { return Raw; }
		const FPoint Axis = Delta*(1./D);
		const double Along = .5*(D+(Upper*Upper-Lower*Lower)/D);
		const double Radius = std::sqrt(std::max(0.,Upper*Upper-Along*Along));
		const FPoint Centre = Shoulder+Axis*Along;
		const FPoint Toward = Preferred-Centre;
		const FPoint Pole = Toward-Axis*Toward.Dot(Axis);
		if (Pole.Length()<.01) { return Raw; }
		return {Shoulder,Centre+Pole*(Radius/Pole.Length()),Raw.Wrist};
	}

	// A shoulder pivot is inside the sleeve. A hanging elbow and wrist have
	// to clear two separate layers of fabric. The jacket is measured per
	// mesh and the active rig supplies the limb lengths, even during blends.
	inline FArm Fit(const FShape& Shape, const FArm& Raw, double HalfBind, double Retarget,
		double Planted=0., double Lining=0.)
	{
		const double Upper = (Raw.Elbow-Raw.Shoulder).Length();
		const double Lower = (Raw.Wrist-Raw.Elbow).Length();
		if (Upper<12. || Upper>49. || Lower<12. || Lower>49. || HalfBind<8. || HalfBind>32.
			|| Raw.Shoulder.Up<19. || Raw.Shoulder.Up>78.) { return Raw; }
		const FShape Cut = Shape.Chest>0. ? Shape : FromBind(2.*HalfBind);
		const double Full = Ease(19.,22.3,Cut.Chest)*Ease(3.3,4.5,Cut.Chest-HalfBind);
		const double Cap = std::clamp(Cut.Chest+.31*Cut.Upper+.55-HalfBind,1.65,4.55+2.2*Full)+Lining;
		const double Shift = Cap+std::clamp(Retarget,0.,9.);
		// Keep the collar where it was fitted. Take up a small amount of
		// slack at the shoulder seam, without moving the neck or head.
		const FPoint Anchor = Raw.Shoulder+FPoint{Shift,0.,.19*Cap};
		const FPoint Humerus = Raw.Elbow-Raw.Shoulder;
		const FPoint FreeElbow = Anchor+Humerus;
		const FPoint Sleeve = Anchor+Humerus*.67;
		const double ElbowSide = Side(Cut,FreeElbow,Anchor.Up,.57*Cut.Upper+.43*Cut.Cuff);
		const double MidSide = Side(Cut,Sleeve,Anchor.Up,Cut.Upper);
		const double Belt = Side(Cut,{0.,FreeElbow.Front,0.},Anchor.Up,.96*Cut.Cuff);
		const double Down = Ease(.03,.62,-Humerus.Up/Upper);
		// Carry lateral weight shifts through the soft contact. A fixed
		// limit on both sides would erase the small asymmetries of an
		// idle and most of the side-to-side motion in a walk.
		const double Sway = Raw.Elbow.Out-HalfBind+std::clamp(Retarget,0.,9.)-.68;
		const double Travel = Sway>0. ? 1.65 : .74;
		const double Drift = Down*Travel*std::tanh(.46*Sway/Travel);
		const double Floor = std::max(std::max(ElbowSide,MidSide+.25),Belt-1.55)+Drift+.68*Lining;
		const double Spread = Lift(FreeElbow.Out,Floor,1.57);
		const double Bend = std::min(Spread,.42*Upper)*(.32+.68*Down);
		const FPoint Elbow = Anchor+Open(Humerus,Humerus.Out+Bend);
		if (Planted>=1.) { return Pin(Raw,Anchor,Elbow); }

		const double Reach = Ease(.36,1.55,Raw.Wrist.Front/(Cut.Front+Cut.Cuff));
		const double High = Ease(.20,.84,Raw.Wrist.Up/Anchor.Up);
		const double Action = 1.-(1.-Reach)*(1.-High);
		const FPoint FreeWrist = Raw.Wrist+(Elbow-Raw.Elbow)*(.42-.16*Action);
		const auto Swing = [&](const FPoint& Target)
		{
			const FPoint Link = Target-Elbow;
			return Elbow+(Link.Length()>.1 ? Link*(Lower/Link.Length()) : Raw.Wrist-Raw.Elbow);
		};
		FPoint Wrist = Swing(FreeWrist);
		// Push along the local radius of the jacket.
		// A forearm naturally sweeps forward and across the belly during
		// a run. Check the shaft too, especially for cross-body gestures.
		for (const double T : {1.,.61})
		{
			const FPoint At = Elbow+(Wrist-Elbow)*T;
			const double H = At.Up/Anchor.Up;
			const double Width = (Cut.Waist+(Cut.Chest-Cut.Waist)*Ease(.16,.52,H))*(1.-.21*Ease(.03,.42,-H));
			const double D = At.Front>=0. ? Cut.Front : Cut.Back;
			const double SideR = Width+Cut.Cuff+.62;
			const double FrontR = D+Cut.Cuff+1.35;
			const double X = At.Out/SideR, Y = At.Front/FrontR;
			const double R = std::sqrt(X*X+Y*Y+.001);
			// A vertical forearm sweeps past the hip. Give it lateral
			// clearance without magnifying the recorded fore/aft speed
			// as it passes the widest part of the belt.
			const double Downward = Ease(.34,.86,(Elbow.Up-Wrist.Up)/Lower);
			const double YShare = 1.-.91*Downward*Ease(.15,.48,X);
			const double A = X*X+Y*Y*YShare*YShare;
			const double B = X*X+Y*Y*YShare;
			const double Across = Ease(.1,.4,H)*Ease(.35,.85,(Wrist.Front-Elbow.Front)/Lower);
			const double Extra = Lift(R,.992+.075*Across,.028);
			const double Delta = Extra*(2.*R+Extra);
			const double Push = Delta/(T*(B+std::sqrt(B*B+A*Delta)+.001));
			Wrist = Swing(Wrist+FPoint{At.Out,At.Front*YShare,0.}*Push);
		}
		if (Planted<=0.) { return {Anchor,Elbow,Wrist}; }

		// Blend directions during a reach while preserving bone lengths.
		// At full contact the old wrist location is exact.
		const FArm Held = Pin(Raw,Anchor,Elbow);
		const auto Mix = [&](const FPoint& A,const FPoint& B) { return A+(B-A)*Planted; };
		const auto Turn = [&](const FPoint& A,const FPoint& B,double Length)
		{
			const FPoint Direction = Mix(A,B);
			return Direction.Length()>.001 ? Direction*(Length/Direction.Length()) : A;
		};
		const FPoint Root = Mix(Anchor,Held.Shoulder);
		const FPoint BendPoint = Root+Turn(Elbow-Anchor,Held.Elbow-Held.Shoulder,Upper);
		return {Root,BendPoint,BendPoint+Turn(Wrist-Elbow,Held.Wrist-Held.Elbow,Lower)};
	}
}
