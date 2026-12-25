#include "SpaceGroundProfile.h"
#include "SpaceStrideView.h"

#include <cassert>
#include <limits>

namespace
{
	using namespace SpaceGround;
	constexpr double Step = 33.1, Rise = 16.;

	double Height(double Y) { return Rise*std::floor(Y/Step); }

	FProfile Stairs(double Direction, double Distance, double Root, double Across = 0.)
	{
		FProfile P;
		P.Trace([&](double Y) { return FPlane{Direction*Height(Distance+Y)-Root,0.,0.,true}; },
			[&](double, double, double A, double B)
			{
				const double Tread = std::max((A+Root)*Direction,(B+Root)*Direction)/Rise;
				return FEdge{Step*Tread-Distance,Across};
			});
		return P;
	}

	void CheckView(double Direction, double Speed, double Dt)
	{
		SpaceStrideView::FResponse Camera;
		double Position = 0., Offset = 0., Worst = 0., Legacy = 0., OldError = 0.;
		double Root = Direction*Height(24.*Direction);
		for (int I=0; I<int(3./Dt); ++I)
		{
			Position += Speed*Dt;
			const double Next = Direction*Height(Position+24.*Direction);
			const FProfile P = Stairs(Direction,Position,Next);
			assert(P.Stairs() && std::abs(P.Grade-Direction*Rise/Step)<1.e-6);
			const double Ideal = Direction*(Position/Step-.5)*Rise;
			assert(std::abs(P.Center+Next-Ideal)<1.e-6);
			const double Delta = Next-Root;
			Offset = Camera.Follow(Dt,Offset,Delta,P.Center,P.Grade*Speed);
			Legacy = std::clamp(Legacy-Delta,-55.,55.)*(1.-std::min(14.*Dt,1.));
			if (I*Dt>.6)
			{
				Worst = std::max(Worst,std::abs(Next+Offset-Ideal));
				OldError = std::max(OldError,std::abs(Next+Legacy-Ideal));
			}
			Root = Next;
		}
		assert(Worst<.008 && OldError>3.);
	}

	void CheckFoot(double Direction)
	{
		// Advance the capsule by two treads over one stationary footprint.
		// The target stays on the same tread in the support frame.
		for (int I=0; I<600; ++I)
		{
			const double Y = I*.1;
			const double Root = Direction*Height(Y+Direction*23.);
			const FProfile S = Stairs(Direction,Y,Root);
			const FPoint A{15.,12.-Y,7.85}, B{15.,26.-Y,2.44};
			const auto P = FPlacement::Resolve(S,A,B,0.,0.,nullptr);
			assert(P.Load==1. && P.Shift==0.);
			assert(std::abs(P.Raise(A.Z,B.Z)+Root)<1.e-6);
			for (double Heel : {-42.,-17.,15.,31.,48.})
			{
				const double Shift = S.PlantShift(8.,Heel,11.,Heel+14.);
				assert(S.Height(8.,Heel+Shift)==S.Height(11.,Heel+14.+Shift));
			}
		}
	}

	void CheckTreadHold()
	{
		// During downhill toe-off the heel can cross into open space
		// while the ball is still supporting the runner on the upper step.
		const FProfile Down = Stairs(-1.,0.,0.);
		FTread Pin;
		const FPoint Ball{12.,34.5,2.44};
		const auto Land = FPlacement::Resolve(Down,{12.,24.,17.44},Ball,0.,0.,nullptr,&Pin);
		assert(Pin.Held && Land.Shift < -4.);
		for (double Y=24.; Y<44.; Y+=.25)
		{
			const auto Rolled = FPlacement::Resolve(Down,{12.,Y,17.44},Ball,0.,0.,nullptr,&Pin);
			assert(Rolled.Shift==Land.Shift);
			assert(Rolled.Toe==0. && Rolled.Heel==0.);
		}
		// A lost trace cannot retain a stale offset on the next staircase.
		FPlacement::Resolve({}, {12.,24.,17.44},Ball,0.,0.,nullptr,&Pin);
		assert(!Pin.Held);
		const auto Up = Stairs(1.,0.,0.);
		for (double Y=27.; Y<39.; Y+=.05)
		{
			const double Gap = 6.;
			const FPoint Heel{8.,Y-12.,18.}, Toe{8.,Y,10.};
			const auto Sole = FPlacement::Resolve(Up,Heel,Toe,Gap,0.,nullptr);
			const double End = Heel.Y+Sole.Shift+12.*std::cos(Sole.Pitch)+8.*std::sin(Sole.Pitch);
			const double Z = Heel.Z+12.*std::sin(Sole.Pitch)-8.*std::cos(Sole.Pitch);
			assert(Z+Sole.Raise(Heel.Z,Z)>=Height(End)+2.44-1.e-6);
		}
	}

	void CheckSurveyContinuity()
	{
		// The seven one-frame holes in pilots04_14, from motion_{232..239}.
		// Compare to the support line through the adjacent good frames.
		struct FSample { double Direction, Edge, Base, Prior, X, PriorZ, Z, Expected; };
		const FSample Frames[] = {
			{1.,120.7,0.,329.198,333.556,120.703,124.168,-13.609},
			{-1.,101.1,0.,381.735,385.910,-130.036,-132.648,-13.237},
			{-1.,101.1,0.,393.763,397.734,-140.697,-142.090,-9.501},
			{-1.,101.1,0.,461.477,465.135,-174.090,-174.086,-10.086},
			{-1.,101.1,0.,540.420,544.303,-207.326,-208.660,-13.788},
			{-1.,101.1,0.,584.554,589.278,-228.681,-232.875,-11.309},
			{-1.,866.,-304.,1303.355,1310.391,-510.844,-513.176,-13.847}
		};
		for (const auto& F : Frames)
		{
			const FProfile Previous = Stairs(F.Direction,F.Prior-F.Edge+Step,F.PriorZ-F.Base);
			assert(Previous.Stairs());
			const FFlight Flight = Previous.ContinueFlight(0.,F.X-F.Prior);
			const auto Face = [&](double,double,double A,double B)
			{
				const double Level = std::max(A*F.Direction,B*F.Direction)+(F.Z-F.Base)*F.Direction;
				return FEdge{F.Edge-F.X-Step+Step*Level/Rise,0.};
			};
			for (int I=0; I<FProfile::N; ++I)
			{
				const auto Probe = [&](double Y)
				{
					const double Z = F.Base+F.Direction*Height(F.X-F.Edge+Step+Y)-F.Z;
					return FPlane{Z,0.,0.,std::abs(Y-FProfile::At(I))>.12};
				};
				FProfile P;
				P.Trace(Probe,Face,Flight);
				assert(!P.Valid);
				P.FollowStairs(Probe,Face,Flight);
				assert(P.Stairs() && std::abs(P.Center-F.Expected)<.45);
				assert(std::abs(P.MotionGrade()-F.Direction*Rise/Step)<1.e-5);
				for (int Y=-80; Y<80; ++Y) { assert(std::abs(P.Height(0.,Y)-Probe(Y).Z)<.01); }
			}
			// A real hole must not inherit the previous support.
			const auto Broken = [&](double Y)
			{
				const double Z = F.Base+F.Direction*Height(F.X-F.Edge+Step+Y)-F.Z;
				return FPlane{Z,0.,0.,std::abs(Y)>6.};
			};
			FProfile Hole;
			Hole.Trace(Broken,Face,Flight);
			Hole.FollowStairs(Broken,Face,Flight);
			assert(!Hole.Valid);
		}
		// On a landing, keep the last riser under the trailing boot
		// without continuing the climb across the level floor.
		FProfile Tail;
		const auto Landing = [](double Y){ return FPlane{Y < -61. ? 16. : 0.,0.,0.,true}; };
		const auto Face = [](double,double,double,double){ return FEdge{-61.,0.}; };
		Tail.Trace(Landing,Face);
		assert(!Tail.Valid);
		Tail.Trace(Landing,Face,{-16.,Step,-54.});
		assert(!Tail.Valid);
		Tail.Trace(Landing,Face,{-16.,Step,-60.9});
		assert(Tail.Stairs() && Tail.Center==0. && Tail.MotionGrade()==0. && Tail.Height(0.,-67.)==16.);
		assert(Tail.Mean(0.,69.)==0.);
	}

	void CheckTreadRelease()
	{
		// Rolling the heel back half a centimetre may take it over the
		// edge. Slide inward a few millimetres, never an entire tread.
		const FProfile Down = Stairs(-1.,0.,0.);
		FTread Pin;
		const auto Land = FPlacement::Resolve(Down,{0.,6.4,7.85},{0.,17.,2.44},0.,0.,nullptr,&Pin,true,.025);
		const auto Roll = FPlacement::Resolve(Down,{0.,5.7,7.85},{0.,17.,2.44},0.,0.,nullptr,&Pin,true,.025);
		assert(Pin.Held && Land.Shift==0. && Roll.Shift>0. && Roll.Shift<1. && Roll.Heel==Land.Heel);
		assert(5.7+Roll.Shift>5.89);
		Pin.ToeOffset -= 21.;
		const auto Swing = FPlacement::Resolve(Down,{0.,26.7,13.},{0.,38.,7.5},5.,3.,nullptr,&Pin,true,1./90.);
		assert(Swing.Clearance>=5. && Swing.Shift<-16. && Pin.Release>0.);
		const auto Up = Stairs(1.,0.,0.);
		const auto Toe = FPlacement::Resolve(Up,{0.,15.,7.85},{0.,30.,2.44},0.,0.,nullptr,nullptr,true,.016);
		assert(30.+Toe.Shift+8.09<Step);
		assert(RetreatGuard(20.,1.,.03)>19. && RetreatGuard(60.,1.,.03)==0.);
		assert(ContactTime(.148,23.3,156.,11.,1.)<.10);
		assert(ContactTime(.109,0.,0.,0.,1.)<=.05);
		assert(ContactTime(.148,23.3,156.,11.,.8)==.148);
		assert(ContactTime(.148,56.,156.,11.,1.)==.148);
		assert(ContactTime(.148,23.3,156.,113.,1.)==.148);
		for (double Hz : {20.,24.,30.,60.,90.,144.})
		{
			double Sink=0.;
			for (int I=0; I<static_cast<int>(Hz); ++I)
			{
				const double Target = I<Hz*.5 ? -17. : 0.;
				const double Next = Flex(Sink,Target,1./Hz);
				assert(std::abs(Next-Sink)<=106./Hz+1.e-6);
				Sink=Next;
				const double Lowest = 75.+Sink;
				const double Lift = PreserveTread(44.,79.,Lowest);
				assert(std::hypot(44.,Lowest-Lift)<=79.0001);
			}
			assert(std::abs(Sink)<.15);
		}
	}
}

int main()
{
	CheckTreadHold();
	CheckSurveyContinuity();
	CheckTreadRelease();
	for (double Sign : {1.,-1.})
	{
		CheckFoot(Sign);
		for (double Hz : {20.,24.,30.,60.,120.,144.})
		for (double Speed : {156.,320.,650.}) { CheckView(Sign,Speed,1./Hz); }
	}
	const auto NoEdge=[](double A,double B,double,double){return FEdge{.5*(A+B),0.};};
	SpaceGround::FProfile P;
	int Cost=0;
	P.Trace([&](double){++Cost;return FPlane{-.2,0.,0.,true};},NoEdge);
	assert(!P.Valid && Cost==3);
	for (double Drop : {12.,16.,42.,108.})
	{
		P.Trace([&](double Y){return FPlane{Y<0. ? -Drop : 0.,0.,0.,true};},NoEdge);
		assert(!P.Valid);
	}
	P.Trace([](double Y){return FPlane{Height(Y),0.,0.,std::abs(Y)<78.};},NoEdge);
	assert(!P.Valid);
	P.Trace([](double Y){return FPlane{Height(std::abs(Y)),0.,0.,true};},NoEdge);
	assert(!P.Valid);
	P.Trace([](double Y){return FPlane{Y*.46,-.17,.46,true};},NoEdge);
	assert(P.Valid && !P.Stairs() && std::abs(P.Height(8.,14.)-5.08)<1.e-6);
	// A slab with a bevelled edge is crossed as level ground, wherever the feet are on it; a ramp of four metres is one from its first hand's breadth to its last.
	SpaceGround::FProfile Edge;
	for (double Wide : {3.,8.,14.})
	for (double Slope : {.1,.2,.5})
	for (double At=-90.; At<90.; At+=.7)
	{
		Edge.Trace([&](double Y){const double D=Y+At; const bool On=D>0. && D<Wide; return FPlane{Slope*(std::clamp(D,0.,Wide)-std::clamp(At,0.,Wide)),0.,On ? Slope : 0.,true};},NoEdge);
		assert(!Edge.Valid);
	}
	for (double At=2.; At<398.; At+=1.3)
	{
		Edge.Trace([&](double Y){const double D=Y+At; return FPlane{.2*(std::clamp(D,0.,400.)-At),0.,D>0. && D<400. ? .2 : 0.,true};},NoEdge);
		assert(Edge.Valid && std::abs(Edge.Grade-.2)<1.e-9);
	}
	FGrade Grade;
	for (int I=0; I<90; ++I) { Grade.Advance(P,.033,1.,156.); }
	assert(Grade.Blend>.78 && Grade.Blend<.82 && Grade.RunShare==0.);
	assert(Grade.Stride(156.,P)>135. && Grade.Stride(156.,P)<145.);
	assert(Grade.SourceHeight(44.,true)>8. && Grade.SourceHeight(-44.,true)<-20.);
	for (int I=0; I<90; ++I) { Grade.Advance(P,.033,0.,320.); }
	assert(Grade.Blend==0. && Grade.Stride(245.,P)==245.);
	assert(ReachLimit(80.,80.,86.,8.,0.,0.)==0.);
	assert(ReachLimit(20.,80.,86.,-8.,1.,-4.)<0.);

	SpaceStrideView::FResponse View;
	double Z = View.Follow(1./30.,0.,16.,0.,0.);
	assert(Z+16.<2.3 && Z>-16.);
	for (int I=0; I<30; ++I) { Z=View.Follow(1./30.,Z,0.,0.,0.); }
	assert(std::abs(Z)<.001);
	for (int I=0; I<155; ++I)
	{
		View.Balance(.016,I<65 ? 650. : 0.,true);
		assert(std::abs(View.Forward)<1.63 && std::abs(View.Dip)<1.01);
	}
	assert(std::abs(View.Forward)<.001 && std::abs(View.Dip)<.001);
	assert(View.Follow(.5,0.,530.,0.,0.)==0.);
	assert(View.Follow(.033,0.,0.,std::numeric_limits<double>::quiet_NaN(),0.)==0.);
}
