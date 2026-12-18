#pragma once
#include "SpaceShoulders.h"

namespace SpaceShoulders
{
	// A broad winter coat can extend beyond the shoulder seam even when
	// the belt has cleared. Allow a little slack under the upper sleeve.
	inline double Lining(const FShape& Cut,double HalfBind)
	{
		return (.92-.38*Ease(5.9,7.4,Cut.Upper))*Ease(3.8,4.7,Cut.Chest-HalfBind);
	}

	// When a raised palm sweeps across the chest, bring the elbow around
	// the ribs on its hinge circle. A sign or greeting must keep the exact
	// wrist position, orientation, timing and finger pose.
	inline FArm AroundRibs(const FShape& Cut,const FArm& Arm,double Weight)
	{
		const auto A=Arm.Shoulder,E=Arm.Elbow,W=Arm.Wrist;
		if (A.Up<19. || Weight<=0. || Cut.Chest<=0.) { return Arm; }
		const double Height=Ease(.10,.44,W.Up/A.Up);
		const double Cross=1.-Ease(.48,1.22,W.Out/Cut.Chest);
		const double Face=Ease(.36,.76,W.Front/(Cut.Front+Cut.Cuff));
		const FPoint At=E+(W-E)*.48;
		const double X=At.Out/(Cut.Chest+Cut.Cuff+1.),Y=At.Front/(Cut.Front+Cut.Cuff+1.);
		const double Turn=.555*Weight*Height*Cross*Face*(1.-Ease(.63,1.42,X*X+Y*Y));
		const double Reach=(W-A).Length();
		if (Turn<.001 || Reach<5.) { return Arm; }
		const FPoint Axis=(W-A)*(1./Reach);
		const FPoint Centre=A+Axis*(E-A).Dot(Axis);
		const FPoint Pole=E-Centre;
		const double Radius=Pole.Length();
		if (Radius<.2) { return Arm; }
		const FPoint Tangent=FPoint{0.,1.,0.}-Axis*Axis.Front-Pole*(Pole.Front/(Radius*Radius));
		const double Gain=Tangent.Length();
		if (Gain<.01) { return Arm; }
		const double Arc=Turn*Ease(.06,.45,Gain);
		return {A,Centre+Pole*std::cos(Arc)+Tangent*(Radius*std::sin(Arc)/Gain),W};
	}

	// During a count the closed fist passes just below the chin. A high
	// collar needs room for the back of the cuff. Extend only this loose
	// arc, keeping the orientation and the final revealed sign intact.
	inline FArm AboveCollar(const FShape& Cut,const FArm& Arm,double Weight)
	{
		const auto& [A,E,W]=Arm;
		if (Weight<=0. || A.Up<19. || Cut.Chest<=0. || Cut.Front<=0.) { return Arm; }
		const double High=Ease(.52,.90,W.Up/A.Up);
		const double Side=W.Out/Cut.Chest;
		const double Front=Ease(.14,.64,W.Front/Cut.Front);
		// The neckline falls away on either side of the zip.
		const double Pad=(.85-1.88*Side*Side)*Cut.Front+Cut.Cuff+.4;
		const double Gap=std::clamp(Pad-W.Front,0.,10.);
		const double Shift=High*Front*Weight*Gap*Ease(0.,1.5,Gap);
		if (Shift<.001) { return Arm; }
		const FPoint Goal=W+FPoint{0.,Shift,0.};
		const double U=(E-A).Length(),L=(W-E).Length(),Span=(Goal-A).Length();
		if (U<12. || L<12. || Span<std::abs(U-L)+.1 || Span>.99*(U+L)) { return Arm; }
		const FPoint Axis=(Goal-A)*(1./Span);
		const double Along=.5*(Span+(U*U-L*L)/Span);
		const FPoint Pole=E-A-Axis*(E-A).Dot(Axis);
		const double Radius=std::sqrt(std::max(0.,U*U-Along*Along));
		if (Pole.Length()<.5) { return Arm; }
		return {A,A+Axis*Along+Pole*(Radius/Pole.Length()),Goal};
	}

	// Both hands support the same rigid case. Give the shoulder a little
	// forward travel if needed, then keep the elbow outside the jacket on
	// the circle of valid solutions for this wrist.
	inline FArm Carry(const FShape& Cut, const FArm& Arm, FPoint Grip)
	{
		const double U=(Arm.Elbow-Arm.Shoulder).Length();
		const double L=(Arm.Wrist-Arm.Elbow).Length();
		if (U<12. || L<12.) { return Arm; }
		FPoint Root=Arm.Shoulder;
		const double Extra=Lift(.91*(U+L),(Grip-Root).Length(),.45);
		Root.Front+=std::min(Extra,4.2);
		const FPoint Delta=Grip-Root;
		const double Reach=Delta.Length();
		if (Reach<std::abs(U-L)+.1) { return Arm; }
		const double D=std::min(Reach,.989*(U+L));
		const FPoint Axis=Delta*(1./Reach);
		const double Along=.5*(D+(U*U-L*L)/D);
		const double Radius=std::sqrt(std::max(0.,U*U-Along*Along));
		const FPoint Centre=Root+Axis*Along;
		const double Width=std::max(Cut.Waist+Cut.Cuff,Cut.Chest+Cut.Upper);
		const FPoint Desire{Width+2.35,.25*Grip.Front,Root.Up-U};
		const FPoint Toward=Desire-Centre;
		const FPoint Pole=Toward-Axis*Toward.Dot(Axis);
		if (Pole.Length()<=.01) { return Arm; }
		return {Root,Centre+Pole*(Radius/Pole.Length()),Root+Axis*D};
	}

	// A free seated wrist can slip behind the thigh during retargeting.
	// Place the cuff above the leg and let the elbow clear the jacket.
	// Raise or extend a hand and the authored motion takes over again.
	inline FArm OnLap(const FShape& Cut,const FArm& Arm,FPoint Hip,FPoint Knee,double Weight,bool Reader=false)
	{
		const FPoint Link=Knee-Hip;
		const double Span=Link.Length();
		if (Weight<=0. || Span<20. || Cut.Chest<=0.) { return Arm; }
		const FPoint W=Arm.Wrist;
		const FPoint Lap=Hip+Link*.54;
		const double High=Lap.Up+std::clamp(.51*Cut.Waist,8.2,14.6)+Cut.Cuff+1.1;
		const double Clear=Reader ? Ease(High+8.,High+32.,W.Up) : Ease(High-1.5,High+5.,W.Up);
		const double Side=Ease(Cut.Waist,Cut.Waist+Cut.Cuff,W.Out);
		const double Rest=Weight*Ease(.36,.74,Link.Front/Span)*(1.-Side)*(1.-Clear);
		if (Rest<.001) { return Arm; }
		// The tablet extends beyond its gripping palm, over the centre of
		// the lap. Rest the opposite hand near the outer trouser seam.
		const double Offset=Reader ? 9.0 : 3.8;
		const FPoint Goal{std::max(W.Out,Lap.Out+Offset),std::max(W.Front,std::max(Lap.Front,Cut.Front+8.6)),
			std::max(W.Up,High)};
		const FArm Target=Carry(Cut,Arm,Goal);
		const auto Blend=[&](FPoint A,FPoint B)
		{
			const FPoint V=A+(B-A)*Rest;
			return V.Length()>.01 ? V*(A.Length()/V.Length()) : A;
		};
		const FPoint Root=Arm.Shoulder+(Target.Shoulder-Arm.Shoulder)*Rest;
		const FPoint Elbow=Root+Blend(Arm.Elbow-Arm.Shoulder,Target.Elbow-Target.Shoulder);
		return {Root,Elbow,Elbow+Blend(W-Arm.Elbow,Target.Wrist-Target.Elbow)};
	}

	// Average the two sagittal bends instead of switching on speed. At a
	// stop the legs can have stopped before the arms finish their arc.
	inline double SagittalBend(FArm Arm)
	{
		const FPoint H = Arm.Elbow-Arm.Shoulder;
		const FPoint F = Arm.Wrist-Arm.Elbow;
		const double A = H.Front*H.Front + H.Up*H.Up;
		const double B = F.Front*F.Front + F.Up*F.Up;
		return (H.Front*F.Front+H.Up*F.Up)/std::sqrt(std::max(A*B,.001));
	}

	inline double Effort(FArm Main, FArm Opposite)
	{
		const double Work=Ease(.23,.72,1.-.5*(SagittalBend(Main)+SagittalBend(Opposite)));
		const auto Inward=[](FArm Arm) {
			return (Arm.Shoulder.Out-Arm.Wrist.Out)/std::max(Arm.Shoulder.Out,10.);
		};
		return std::max(Work,Ease(.0,.87,std::max(Inward(Main),Inward(Opposite))));
	}

	inline FPoint Place(double Sideways, double Pitch, double Length)
	{
		const double X=std::clamp(Sideways,-.93*Length,.93*Length);
		const double R=std::sqrt(Length*Length-X*X);
		return {X,R*std::sin(Pitch),-R*std::cos(Pitch)};
	}

	struct FPanel
	{
		FPoint Centre, Axis;
	};

	// The cuff has to start going around a cargo pocket before the glove
	// reaches it. Keep the extra arc broad in the direction of travel so
	// a passing seam cannot kick the hand out for a single frame.
	inline FArm PassPocket(const FShape& Cut, const FPanel& Panel, const FArm& Arm, double Weight, double Drive,
		double Raise, double Sweep, double U, double L)
	{
		if (Panel.Centre.Out<=0. || Cut.Cuff<=0. || Weight<=0. || L<12. || U<12.) { return Arm; }
		const auto& [A,E,W]=Arm;
		// Let an ordinary stroll use the existing path. As a sprint ends
		// the lifted knee and glove can still coincide for another beat.
		const double Stop=Ease(L,1.5*L,Panel.Centre.Front+W.Front);
		Weight*=Stop+(1.-Stop)*Ease(.10,.62,Drive);
		if (Weight<=0.) { return Arm; }
		const auto D=W-Panel.Centre;
		// Keep the ordinary hip clearance below the belt. The raised
		// pocket needs more room only as it approaches pelvis height.
		const double Rise=Ease(-.4*L,0.,Panel.Centre.Up);
		if (Rise<=0.) { return Arm; }
		const double Lead=(D.Front-.55*L)/(2.5*L);
		const double Arc=std::max(0.,1.-Lead*Lead);
		const double Side=1.-Ease(.5*Cut.Cuff,2.8*Cut.Cuff,D.Out);
		const double Reach=1.-Ease(L,2.*L,W.Up);
		const double Fold=(W.Out-E.Out)/L;
		const double Travel=1.28*Cut.Cuff*Arc*Arc*Side*Reach*Rise*(1.-.45*Fold*Fold);
		const double Margin=Cut.Waist+2.75*Cut.Cuff-W.Out;
		const double Shift=Weight*(Lift(0.,Margin,.34)-Lift(Travel,Margin,.34));
		if (Shift<.001) { return Arm; }
		// The forearm can meet a raised pocket halfway to the elbow.
		// Let the elbow follow it slightly, then clear the top edge as
		// the hand crosses inwards. Preserve both segment lengths.
		const double Guard=.42*Shift*(1.-Ease(.46*L,.86*L,E.Up-Panel.Centre.Up));
		const double Bend=.14*(Shift/Cut.Cuff)*(1.-Ease(-.42*L,.06*L,D.Out))*(1.-Ease(.55*L,L,W.Up));
		const auto Elbow=A+Place(E.Out+Guard-A.Out,Raise,U);
		return {A,Elbow,Elbow+Place(W.Out+Shift-Elbow.Out,Sweep+Bend,L)};
	}

	// Sample the sleeve, wrist and base of the palm along the proposed
	// arc. The pocket moves on an independent axis as the knee lifts.
	inline double AcrossPocket(const FPanel& Panel, const FPoint& Elbow, const FPoint& End, double Cuff)
	{
		if (Panel.Centre.Out<=0.) { return 0.; }
		double Pressure=0.;
		for (const double T : {.70,1.,1.22})
		{
			const FPoint Delta=Elbow+(End-Elbow)*T-Panel.Centre;
			const FPoint P=Delta-Panel.Axis*std::clamp(Panel.Axis.Dot(Delta),-5.2,5.2);
			const double Gap=Cuff+2.32-.027*(P.Front*P.Front+P.Up*P.Up);
			const double Need=Lift(P.Out,Gap,.64)*Ease(-17.,-5.,P.Out)/T;
			Pressure=std::max(Pressure,Need);
		}
		return 7.1*std::tanh(Pressure*.116);
	}

	// Use the paired performance as the clock. Preserve a slight lead or
	// lag between sides, but recover a backswing when one hand stays in
	// front of the belt throughout a walk. The full run keeps its pitch.
	inline FArm Swing(const FShape& Cut, const FArm& Main, const FArm& Other, double Drive, double Weight, FPanel Panel)
	{
		const FPoint A=Main.Shoulder, E=Main.Elbow, W=Main.Wrist;
		const FPoint H=E-A, F=W-E, Opp=Other.Elbow-Other.Shoulder;
		const double U=H.Length(), L=F.Length();
		if (Weight<=0. || Cut.Chest<=0. || A.Up<19. || U<12. || L<12. || U>49. || L>49.) { return Main; }
		// Side lifts and overhead reaches do not have a stable fore/aft axis.
		Weight*=1.-Ease(.78,.925,std::max(std::abs(H.Out)/U,std::abs(F.Out)/L));
		if (Weight<=0.) { return Main; }
		const double Pitch = std::atan2(H.Front,-H.Up);
		const double Wrist = std::atan2(F.Front,-F.Up);
		const double OppPitch = std::atan2(Opp.Front,-Opp.Up);
		const double Phase = .5*((W.Front-A.Front)-(Other.Wrist.Front-Other.Shoulder.Front))/(U+L);
		const double Back = .55*Pitch-.26*OppPitch+.34*Phase-.079;
		const double Flex = .297+.48*Phase+.12*std::clamp(Wrist-Pitch-.53,-.3,.6);
		const double Relax = Weight*(1.-Drive)*(1.-Ease(1.52,2.50,std::abs(Wrist)));
		const double Raise = Pitch + Relax*(Back-Pitch);
		const double Sweep = Wrist + Relax*(Back+Flex-Wrist);
		// Keep the elbow free to pass the belt without throwing it out
		// sideways at every reversal. A larger sleeve needs more space.
		const double Core=std::max(Cut.Chest+Cut.Upper,Cut.Waist+Cut.Cuff-1.);
		const double Cap=Core+.68+Drive*1.22;
		const double Tuck=.83*Lift(Cap,E.Out,1.05);
		const double Floor=std::max(Cut.Chest+Cut.Upper+1.55+Ease(22.,26.,Cut.Chest),Cut.Waist+.88*Cut.Cuff);
		const double Side=E.Out-Weight*Tuck+Relax*.82*Lift(E.Out-Tuck,Floor,.66);
		const FPoint Elbow=A+Place(Side-A.Out,Raise,U);
		const double Belt=Cut.Waist+Cut.Cuff+1.1;
		const double Near=Elbow.Front+L*std::sin(Sweep);
		const double Reach=Ease(.35,1.35,std::abs(Near)/(Cut.Front+Cut.Cuff));
		const double Raised=Ease(-.14,.60,W.Up/A.Up);
		const double Clearance=Panel.Centre.Out>0. ? 1.06 : .70;
		const double Rest=.59*Belt+.41*Elbow.Out+.15*std::clamp(F.Out,-6.,6.)-1.98*Reach+Clearance;
		const double Low=Rest+(.43+.57*Raised)*(W.Out-Rest-.24*Tuck);
		const double Across=W.Out+Weight*(Rest+Drive*(Low-Rest)-W.Out);
		const FPoint Test=Elbow+Place(Across-Elbow.Out,Sweep,L);
		const double Push=AcrossPocket(Panel,Elbow,Test,Cut.Cuff)*Weight*(1.-.92*Raised);
		const FPoint End=Elbow+Place(Across+Push-Elbow.Out,Sweep,L);
		return PassPocket(Cut,Panel,{A,Elbow,End},Weight,Drive,Raise,Sweep,U,L);
	}

	// Knuckle, middle and terminal joints flex successively toward the
	// little finger. The thumb has its own opposition and flexion. These
	// are local angles, shared by the mirrored MetaHuman finger chains.
	struct FDigit
	{
		double Flex = 0., Spread = 0.;

		static FDigit Relaxed(int Digit, int Joint, double Flex, double Spread, double Drive)
		{
			if (Digit<0 || Digit>4 || Joint<0 || Joint>2 || std::abs(Flex)>125. || std::abs(Spread)>75.
				|| !std::isfinite(Flex+Spread+Drive)) { return {Flex,Spread}; }
			constexpr double Rest[][3] = {
				{23.,26.,13.},{30.,32.,16.},{26.,36.,19.},{19.,38.,20.},{21.,14.,12.}
			};
			constexpr double Add[][3] = {
				{12.,15.,8.},{11.,15.,8.},{10.,13.,8.},{10.,12.,8.},{5.,6.,6.}
			};
			constexpr double Splay[] = {0.,1.,7.,13.,29.};
			const double Curl = Rest[Digit][Joint]+Add[Digit][Joint]*Drive;
			return {Flex+.74*(Curl-Flex),Joint==0 ? Spread+.76*(Splay[Digit]-Spread) : Spread};
		}
	};
}
