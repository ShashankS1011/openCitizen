#include "SpaceArmSwing.h"

#include <array>
#include <cassert>
#include <cstdio>
#include <random>

namespace
{
	using namespace SpaceShoulders;

	void Lengths(const FArm& Before,const FArm& After)
	{
		const double Upper = (Before.Elbow-Before.Shoulder).Length();
		const double Lower = (Before.Wrist-Before.Elbow).Length();
		assert(std::abs((After.Elbow-After.Shoulder).Length()-Upper) < 1.e-5);
		assert(std::abs((After.Wrist-After.Elbow).Length()-Lower) < 1.e-5);
	}

	void Wardrobe()
	{
		const FShape Pilot = Profile("SKM_Orbital_flight_pilot");
		const FShape Worker = Profile("SKM_Orbital_colonist");
		const FShape Loose = Profile("SKM_Orbital_heavysetmale");
		const FShape Street = Profile("SK_Street_pilot");
		assert(Pilot.Chest>13. && Pilot.Chest<16.);
		assert(Profile("skm_orbital_Flight_Pilot").Chest==Pilot.Chest);
		assert(Worker.Chest>Pilot.Chest+4. && Loose.Chest>Worker.Chest+4.);
		assert(Street.Upper>4. && Street.Waist>15.);
		assert(Profile("unbaked").Chest==0.);
		assert(Roll(.001,.32,.9,.495)==0.);
		assert(Roll(.44,-1.,0.,.495)==0.);
		assert(Roll(.5,.866,.5,.495)>.32);
		assert(std::abs(Roll(.5,.866,-.5,.495)+Roll(.5,.866,.5,.495))<1.e-10);

		// Relative to the pelvis, measured from the imported idle. Left
		// and right have already been reflected into a shared arm plane.
		const FArm Idle{{12.1,-.5,45.9},{13.5,-3.2,18.0},{12.6,9.5,-6.}};
		const FArm New = Fit(Pilot,Idle,12.9,0.);
		Lengths(Idle,New);
		assert(New.Shoulder.Out>16. && New.Shoulder.Out<18.);
		assert(New.Elbow.Out>22. && New.Elbow.Out<27.5);
		assert(New.Wrist.Out>21. && New.Wrist.Out<27.);
		FArm Sway = Idle;
		Sway.Elbow.Out+=.9;
		Sway.Wrist.Out+=.9;
		const auto Follow = Fit(Pilot,Sway,12.9,0.);
		assert(Follow.Elbow.Out-New.Elbow.Out>.28);
		assert(Accent(Pilot,Idle,1.)==0.);
		const FArm Reply{{12.6,-.2,46.},{19.8,9.,23.},{11.,31.,38.}};
		const double Share = Accent(Pilot,Reply,.85);
		assert(Share>.83 && Accent(Pilot,Reply,0.)==0.);
		const FArm Directed=Fit(Pilot,Reply,12.9,0.,Share);
		Lengths(Reply,Directed);
		assert((Directed.Wrist-Reply.Wrist).Length()<1.4);
		// Recover a short source clavicle only once on the taller skeleton.
		const FArm Tall = Fit(Worker,Idle,18.6,5.3);
		FArm Restored = Idle;
		Restored.Shoulder.Out+=5.3;
		Restored.Elbow.Out+=5.3;
		Restored.Wrist.Out+=5.3;
		const FArm Already = Fit(Worker,Restored,18.6,0.);
		assert(Tall.Shoulder.Out>21. && Tall.Shoulder.Out<23.);
		assert(std::abs(Already.Shoulder.Out-Tall.Shoulder.Out)<.001);
		Lengths(Idle,Tall);
		const FArm Missing = Fit({},Idle,12.9,0.);
		Lengths(Idle,Missing);
		assert(Missing.Elbow.Out>Idle.Elbow.Out+4.);
	}

	void Crossing()
	{
		// Six adjacent 30 Hz frames of M_Relaxed_Run_Loop_F on the pilot
		// body. A lateral-only clamp on the cuff used to skip 16 cm in one
		// frame when the hand crossed in front of the belt.
		constexpr FPoint Shoulder{12.7,0.,46.};
		const FArm Sprint[] = {
			{Shoulder,{18.7,-13.1,21.9},{11.7,9.9,9.3}},
			{Shoulder,{17.3,-9.3,18.6},{8.0,13.5,7.2}},
			{Shoulder,{15.6,-4.5,16.4},{4.1,18.5,7.6}},
			{Shoulder,{14.2,-.2,16.1},{1.2,23.,10.8}},
			{Shoulder,{13.7,2.9,17.1},{-.4,26.1,16.3}},
			{Shoulder,{14.1,4.6,18.4},{-.5,27.1,22.6}}
		};
		const FShape Pilot = Profile("SKM_Orbital_flight_pilot");
		FPoint Previous, Delta;
		int Index=0;
		for (const FArm& Arm : Sprint)
		{
			const FArm New=Fit(Pilot,Arm,12.9,0.);
			Lengths(Arm,New);
			const FPoint V=New.Wrist-Previous;
			if (Index>0) { assert(V.Length()<10.); }
			if (Index>1) { assert((V-Delta).Length()<6.5); }
			Previous=New.Wrist;
			Delta=V;
			++Index;
		}
		assert(Previous.Out<13. && Previous.Front>19.);
	}

	void Contacts()
	{
		const FShape Cut = Profile("SKM_Orbital_exchange_shortfemale");
		const FArm Counter{{14.,-.3,39.},{18.,9.,17.},{13.,32.,18.}};
		FPoint Last = Fit(Cut,Counter,13.1,0.).Wrist;
		for (int I=0; I<=100; ++I)
		{
			const FArm New = Fit(Cut,Counter,13.1,0.,I*.01);
			Lengths(Counter,New);
			assert((New.Wrist-Last).Length()<.28);
			Last=New.Wrist;
		}
		assert((Last-Counter.Wrist).Length()<1.e-8);
		const FArm Straight{{14.,0.,40.},{14.,23.,40.},{14.,46.,40.}};
		const FArm Extended = Fit(Cut,Straight,13.1,0.,1.);
		Lengths(Straight,Extended);
		assert((Extended.Wrist-Straight.Wrist).Length()<1.e-8);

		std::mt19937 Stream(3871);
		std::uniform_real_distribution<double> Unit(-1.,1.);
		for (int I=0; I<25000; ++I)
		{
			const FPoint Root{17.+3.*Unit(Stream),2.*Unit(Stream),45.+5.*Unit(Stream)};
			const FPoint Mid=Root+FPoint{11.*Unit(Stream),15.*Unit(Stream),-24.+5.*Unit(Stream)};
			const FPoint Hand=Mid+FPoint{16.*Unit(Stream),18.+6.*Unit(Stream),13.*Unit(Stream)};
			const FArm Arm{Root,Mid,Hand};
			const FArm Held=Fit(Cut,Arm,15.,1.,1.);
			Lengths(Arm,Held);
			assert((Held.Wrist-Hand).Length()<1.e-7);
			Lengths(Arm,Fit(Cut,Arm,15.,1.,.5+.5*Unit(Stream)));
		}
	}

	void FreeArms()
	{
		const FShape Cut=Profile("SKM_Orbital_flight_pilot");
		assert(Cut.Left.X<0. && Cut.Right.X>0.);
		const FShape Dock=Profile("SKM_Orbital_dock_master");
		assert(Dock.Left.X<0. && Dock.Right.X==0.);
		// Two opposite moments of the real gait from #86. The old right
		// wrist stayed ahead of the hip even when it should have trailed.
		const FArm Left[]={
			{{17.22,-.13,48.52},{26.67,7.23,23.21},{18.82,31.41,13.76}},
			{{17.08,-.72,46.36},{24.24,-7.64,20.20},{27.63,-3.80,-6.45}}
		};
		const FArm Right[]={
			{{17.51,.12,46.94},{25.34,-2.41,20.19},{27.06,7.28,-5.09}},
			{{17.51,.57,48.77},{27.33,2.74,22.65},{22.60,22.99,5.22}}
		};
		for (int Beat=0; Beat<2; ++Beat)
		{
			const double Drive=Effort(Left[Beat],Right[Beat]);
			assert(Drive<.12 && Drive==Effort(Right[Beat],Left[Beat]));
			const FArm A=Swing(Cut,Left[Beat],Right[Beat],Drive,1.,{});
			const FArm B=Swing(Cut,Right[Beat],Left[Beat],Drive,1.,{});
			Lengths(Left[Beat],A);
			Lengths(Right[Beat],B);
			assert((Beat==0 ? A:B).Wrist.Front>12.);
			assert((Beat==0 ? B:A).Wrist.Front< -4.);
			assert(std::abs((A.Wrist.Front+B.Wrist.Front)*.5)<7.);
			assert(A.Wrist.Out>22. && A.Wrist.Out<30.);
			assert(B.Wrist.Out>22. && B.Wrist.Out<30.);
			assert((A.Shoulder-Left[Beat].Shoulder).Length()==0.);
		}
		const FArm RestL{{17.18,-2.62,46.94},{26.11,-2.32,20.41},{25.47,12.89,-2.04}};
		const FArm RestR{{17.31,-2.72,46.53},{26.18,-6.45,20.25},{27.22,6.21,-3.72}};
		const FPanel Seam{{25.2,4.,-13.2},{-.2,-.34,.92}};
		const auto Still=Swing(Cut,RestL,RestR,0.,1.,{});
		const auto Over=Swing(Cut,RestL,RestR,0.,1.,Seam);
		assert(Over.Wrist.Out>Still.Wrist.Out+2.);
		assert(Over.Wrist.Out<32. && std::abs(Over.Elbow.Out-Still.Elbow.Out)<.01);
		FArm Last=Swing(Cut,RestL,RestR,0.,0.,Seam);
		assert((Last.Wrist-RestL.Wrist).Length()==0.);
		for (int I=1; I<=100; ++I)
		{
			const auto Next=Swing(Cut,RestL,RestR,0.,.01*I,Seam);
			Lengths(RestL,Next);
			assert((Next.Wrist-Last.Wrist).Length()<.22);
			Last=Next;
		}
		const FArm RunL{{17.23,1.91,49.45},{30.36,-10.68,28.17},{26.29,3.50,5.39}};
		const FArm RunR{{17.32,3.55,50.13},{27.30,17.35,27.92},{9.75,31.84,42.70}};
		const double Power=Effort(RunL,RunR);
		assert(Power>.94);
		const auto Fast=Swing(Cut,RunL,RunR,Power,1.,{});
		const auto Reach=Swing(Cut,RunR,RunL,Power,1.,{});
		assert(Fast.Elbow.Out<29. && Fast.Elbow.Out>25. && Fast.Elbow.Front< -9.);
		assert(Reach.Wrist.Up>39. && Reach.Wrist.Out<12. && Reach.Wrist.Front>29.);
		Lengths(RunL,Fast);
		Lengths(RunR,Reach);
	}

	void Hands()
	{
		// Undo the hyperextension of the walking clip. Each finger
		// retains its own bent joints, with a stronger curl on the run.
		double Last=0.;
		for (int I=0; I<4; ++I)
		{
			const auto Rest=FDigit::Relaxed(I,1,-9.,.2,0.);
			const auto Power=FDigit::Relaxed(I,1,-9.,.2,1.);
			assert(Rest.Flex>Last && Power.Flex>Rest.Flex);
			assert(Power.Flex<54. && Rest.Spread==.2);
			Last=Rest.Flex;
		}
		const auto Thumb=FDigit::Relaxed(4,0,5.,32.,0.);
		assert(Thumb.Flex>15. && Thumb.Flex<22. && Thumb.Spread<31.);
		// Keep the held tablet in the opposite hand and yield the free
		// hand to the throw. Eamon's observed lap pose from #317.
		const FShape Coat=Profile("SKM_Orbital_transit_tallfemale");
		const FArm Reader{{18.9,-.4,45.5},{23.2,-3.2,17.5},{6.5,12.1,2.6}};
		const FPoint Hip{9.3,.7,-2.3},Knee{15.3,45.2,-8.9};
		FArm LastArm=OnLap(Coat,Reader,Hip,Knee,0.);
		assert((LastArm.Wrist-Reader.Wrist).Length()==0.);
		for (int I=1; I<=100; ++I)
		{
			const FArm New=OnLap(Coat,Reader,Hip,Knee,.01*I);
			Lengths(Reader,New);
			assert((New.Wrist-LastArm.Wrist).Length()<.28);
			LastArm=New;
		}
		assert(LastArm.Wrist.Up>9. && LastArm.Wrist.Up<13.);
		assert(LastArm.Wrist.Front>24. && LastArm.Wrist.Out>14.);
		assert(LastArm.Elbow.Out<30.);

		// At the lowest point of the second sign the right sleeve had
		// gone through the ribs. Keep #316's wrist fixed through the arc.
		const FShape Jumper=Profile("SKM_Orbital_transit_tallmale");
		const FArm Sign{{23.9,-3.4,52.4},{20.7,14.6,27.},{-5.1,19.4,41.9}};
		FPoint Previous=Sign.Elbow;
		for (int I=0; I<=100; ++I)
		{
			const FArm New=AroundRibs(Jumper,Sign,.01*I);
			Lengths(Sign,New);
			assert((New.Wrist-Sign.Wrist).Length()==0.);
			assert((New.Shoulder-Sign.Shoulder).Length()==0.);
			assert((New.Elbow-Previous).Length()<.2);
			Previous=New.Elbow;
		}
		assert(Previous.Front>21. && Previous.Out<29. && Previous.Up<Sign.Wrist.Up);
		assert(Lining(Coat,16.)==0.);
		const double Slack=Lining(Profile("SKM_Orbital_heavysetfemale"),17.5);
		assert(Slack>.7 && Slack<1.);
	}

	void Cases()
	{
		// Both sizes of the four-piece case. The wrist targets are
		// relative to a single load, even on the extreme turn in #37.
		const FShape Vest=Profile("SKM_Orbital_quay_dock_master");
		const FArm Raw[]={
			{{16.33,-2.89,48.69},{28.36,23.08,52.31},{38.58,47.43,62.75}},
			{{18.50,-4.77,49.47},{1.53,15.21,37.42},{-19.71,32.81,30.69}}
		};
		for (const bool Large : {false,true})
		{
			const double Width=92.5*(Large ? .26:.23);
			const double Depth=Vest.Front+52.2*(Large ? .36:.32)+3.;
			for (int I=0; I<2; ++I)
			{
				const FPoint Target{Width+(I ? 2.049:2.529),Depth-(I ? (Large ? 9.512:9.012):7.521),24.54};
				const auto Arm=Carry(Vest,Fit(Vest,Raw[I],18.5,0.),Target);
				assert((Arm.Wrist-Target).Length()<.001);
				assert(Arm.Elbow.Out>27. && Arm.Elbow.Out<33.);
				Lengths(Raw[I],Arm);
			}
		}
	}
}

int main()
{
	Wardrobe();
	Crossing();
	Contacts();
	FreeArms();
	Hands();
	Cases();
	std::puts("Shoulders, sleeve contact, paired swings, fingers, lap, two cases and 25,000 reaches passed");
}
