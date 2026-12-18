#include "SpaceWyvernView.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace wyvern::view;
	constexpr double Rad=.017453292519943295;
	int Checks = 0;
	int Frames = 0;
	double PeakEdge = 0.;
	double OldEdge = 0.;
	double PeakPull = 0.;
	int Cropped = 0;
	int Obstructed = 0;
	int Cuts = 0;

	void Check(bool Good,const char* Label)
	{
		++Checks;
		if (!Good) { std::fprintf(stderr,"camera: %s\n",Label); std::abort(); }
	}

	constexpr Vec3d Middle(1.317,0.,1.472);
	constexpr Vec3d Ahead(6.99875,0.,1.12256);
	constexpr double Aspect = 16./9.;

	// Include positions outside the solver's sample set. Measurements
	// include the bottom of an open shutter, the outer seam of the scoop,
	// the edge of the sprung heel and the trailing tips of the radiators.
	double Extents(const Vec3d& Eye,const Vec3d& Focus,double Tilt,double Lens,double Shape,double Gear,double Ramp)
	{
		const auto F=planet::normalized(Focus-Eye);
		const auto R=planet::normalized(planet::cross({0.,0.,1.},F));
		const auto Up=planet::cross(F,R);
		const auto Right=R*std::cos(Tilt)+Up*std::sin(Tilt);
		const auto Roof=planet::cross(F,Right);
		double Edge=0.;
		const auto Project=[&](Vec3d P)
		{
			const auto D=P-Eye;
			const double Depth=planet::dot(D,F);
			Check(Depth>3.,"eye outside the solid airframe");
			const double U=std::abs(planet::dot(D,Right));
			const double V=std::abs(planet::dot(D,Roof))*Shape;
			Edge=std::max(Edge,std::max(U,V)/Depth);
		};
		Visit(Gear,Ramp,Project);
		for (double S : {-1.,1.})
		{
			Project({4.942,S*4.821,1.778});
			Project({5.213,S*3.342,.833});
			Project({-10.55,S*7.631,3.107});
			Project({-4.97,S*10.94,.09});
			Project({-8.62,S*10.81,1.81});
			Project({-8.84,S*4.93,.59});
			Project({-3.67,S*10.91,1.0});
			Project({-2.22,S*3.44,-.52-1.13*Gear});
			Project({-10.12-1.19*Ramp,S*.89,-.08-1.52*Ramp});
		}
		return Edge/(std::tan(.5*Lens*Rad)*std::min(1.,Shape/Aspect));
	}

	void Take(double Yaw,double Pitch,double Lens,double Shape,double Roll,double Gear,double Ramp,Vec3d Lag)
	{
		const Vec3d Back(-std::cos(Yaw)*std::cos(Pitch),-std::sin(Yaw)*std::cos(Pitch),std::sin(Pitch));
		const Vec3d Request=Middle+Vec3d(0.,0.,7.016)+Back*26.7225+Lag;
		const auto View=Solve(Request,Middle,Ahead,Back.x,Roll,Lens,Shape,Gear,Ramp);
		const double Edge=Extents(View.Eye,View.Focus,Roll,Lens,Shape,Gear,Ramp);
		PeakEdge=std::max(PeakEdge,Edge);
		PeakPull=std::max(PeakPull,View.RetreatM);
		Check(std::isfinite(Edge) && Edge<.926,"a wing left the frame");
		Check(View.Swing>=0. && View.Swing<=1.,"look recentered");
		if (Lens==84. && Shape==Aspect && Roll==0.)
		{
			const double Before=Extents(Request,Middle+Ahead,Roll,Lens,Shape,Gear,Ramp);
			OldEdge=std::max(OldEdge,Before);
			Cropped+=Before>1. ? 1 : 0;
			++Frames;
			if (Yaw==0. && Pitch==0. && Ramp==0.)
			{
				Check(planet::length(View.Eye-Request)<1.e-8,"original chase distance");
				Check(planet::length(View.Focus-Middle-Ahead)<1.e-8,"original nose projection");
			}
		}
	}

	// Horizontal and vertical constraints use the same sphere radius as
	// the actual chase sweep. The floor represents a raised landing pad
	// over empty space, where the terrain guard alone would be useless.
	struct Plane { Vec3d N; double OffsetM; };
	constexpr Vec3d Pivot(1.317,0.,3.5768);
	void Shelter(double HalfX,double HalfY,double Height)
	{
		const Plane Limits[] = {
			{{1.,0.,0.},HalfX-.38},{{-1.,0.,0.},HalfX-.38},
			{{0.,1.,0.},HalfY-.38},{{0.,-1.,0.},HalfY-.38},
			{{0.,0.,1.},Pivot.z+1.68-.38},{{0.,0.,-1.},Height-Pivot.z-.38}
		};
		const auto Sweep=[&](Vec3d End,Vec3d& Stop,Vec3d& Normal)
		{
			double Fraction=1.;
			for (const auto& Wall : Limits)
			{
				const double Range=-planet::dot(Wall.N,End);
				if (Range*Fraction<=Wall.OffsetM) { continue; }
				Fraction=Wall.OffsetM/Range;
				Normal=Wall.N;
			}
			Stop=End*Fraction;
			return Fraction<1.;
		};
		const auto Clear=[&](Vec3d Delta)
		{
			for (const auto& Wall : Limits)
			{
				if (planet::dot(Wall.N,Delta)<-Wall.OffsetM-.0001) { return false; }
			}
			return true;
		};
		for (int P=-11; P<=19; ++P)
		{
			Vec3d Last;
			const double Pitch=P*.05;
			for (int A=0; A<=360; ++A)
			{
				const double Yaw=A*.5*Rad;
				const Vec3d Back(-std::cos(Yaw)*std::cos(Pitch),-std::sin(Yaw)*std::cos(Pitch),std::sin(Pitch));
				const auto Aim=Middle+Vec3d(0.,0.,7.016)+Back*26.7225;
				const auto Fit=Solve(Aim,Middle,Ahead,Back.x,0.,84.,Aspect,1.,1.);
				Vec3d Wanted=Fit.Eye-Pivot;
				Vec3d End,N;
				if (Sweep(Wanted,End,N))
				{
					++Obstructed;
					const auto Prior=planet::normalized(Wanted)*std::max(14.62,planet::length(End));
					Cuts+=Clear(Prior) ? 0 : 1;
					for (int Pass=0; Pass<2; ++Pass)
					{
						Wanted=Slide(Wanted,End,N);
						if (!Sweep(Wanted,End,N)) { break; }
					}
				}
				Check(Clear(End),"lens cleared walls, ceiling and pad");
				Check(std::abs(End.x)>13.1 || std::abs(End.y)>11.6 || End.z>1.35,"lens clear of wing tips and tail");
				Check(!A || planet::length(End-Last)<.59,"continuous camera through hangar corners");
				Last=End;
			}
		}
	}

	void Release()
	{
		for (int Hz : {15,24,30,60,120,144,240})
		{
			const double Dt = 1./Hz;
			double T=0.;
			double Angle=180.;
			double Previous=1.;
			for (int Frame=0; Frame<Hz; ++Frame)
			{
				const double Factor=ReturnFactor(T,Dt);
				Check(Factor>0. && Factor<=Previous,"steady return");
				Check(Angle*(1.-Factor)<600.*Dt,"limited return speed");
				Previous=Factor;
				Angle*=Factor;
				Check(Settle(T)>=Settle(T+Dt),"settles in one direction");
				T+=Dt;
			}
			Check(std::abs(Angle-180.*(1.+8.75)*std::exp(-8.75))<.0001,"independent of frame rate");
		}
	}
}

int main()
{
	for (int A=-30; A<=30; ++A)
	for (int B=-11; B<=19; ++B)
	{
		const double Yaw=A*6.*Rad;
		const double Pitch=.05*B;
		Take(Yaw,Pitch,84.,Aspect,0.,0.,0.,{});
		Take(Yaw,Pitch,84.,Aspect,0.,1.,1.,{});
		for (double Width : {4./3.,Aspect,21./9.,32./9.})
		for (double Sign : {1.,-1.})
		{
			Take(Yaw,Pitch,72.,Width,Sign*8.5*Rad,.63,.64,{-1.2,2.4*Sign,-1.8*Sign});
			Take(Yaw,Pitch,96.,Width,Sign*8.5*Rad,0.,0.,{-3.4,2.4*Sign,1.8*Sign});
		}
	}
	Release();
	Shelter(100.,100.,100.);
	Shelter(28.,18.,12.);
	Shelter(18.,16.,10.);
	Shelter(16.,14.,9.);
	Shelter(14.,13.,7.);
	Check(Cuts>1000,"exercise the previous minimum boom distance");
	std::printf("Blocked sweeps %d, clipped through raised pads, walls or ceiling %d -> 0\n",Obstructed,Cuts);
	std::printf("PASS %d checks, original crop %d/%d, old edge %.3f, new %.3f, max pull %.2f m\n",
		Checks,Cropped,Frames,OldEdge,PeakEdge,PeakPull);
}
