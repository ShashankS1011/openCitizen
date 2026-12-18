#include "SpaceCourseShapes.h"

#include "SpaceAtmosphericEntry.h"
#include <cmath>
#include <utility>

namespace spaceflight::course
{
	namespace
	{
		// The broad dim shapes read against bright clouds. Narrow luminous
		// edges carry the same silhouettes against space and shaded terrain.
		struct Ink
		{
			double Light,Alpha;
			double Pulse = 0.;
		};
		constexpr Ink Skin{.18,.24};
		constexpr Ink Rim{.88,.64,.5};
		constexpr Ink Shadow{.03,.44};
		constexpr Ink Hot{1.,.87,1.};

		struct Builder
		{
			ProjectionMesh Shape;
			Builder(int Capacity)
			{
				Shape.Vertices.reserve(Capacity);
				Shape.Faces.reserve(Capacity*3/2);
			}

			void Quad(Vec3d A, Vec3d B, Vec3d C, Vec3d D, Ink Look, double Phase=0., double End=1.)
			{
				auto& V = Shape.Vertices;
				const int I = static_cast<int>(V.size());
				V.push_back({A,Look.Light,Look.Alpha,Phase,Look.Pulse});
				V.push_back({B,Look.Light,Look.Alpha,Phase,Look.Pulse});
				V.push_back({C,Look.Light,Look.Alpha,End,Look.Pulse});
				V.push_back({D,Look.Light,Look.Alpha,End,Look.Pulse});
				auto& F = Shape.Faces;
				F.insert(F.end(),{I,I+1,I+2,I,I+2,I+3});
			}

			// A pair of crossed ribbons remains thin from all directions.
			void Edge(Vec3d A, Vec3d B, double Width, Ink Look, double Phase=0., double End=1.)
			{
				const Vec3d Axis = normalized(B-A);
				const Vec3d Across = normalized(cross(Axis,std::abs(Axis.z)<.85 ? Vec3d(0.,0.,1.) : Vec3d(0.,1.,0.)));
				for (const auto& R : {Across,cross(Axis,Across)})
				{
					const Vec3d Half = R*(Width*.5);
					Quad(A-Half,A+Half,B+Half,B-Half,Look,Phase,End);
				}
			}
		};

		void WyvernSide(Builder& B, double Sign)
		{
			const auto S = [Sign](double X,double Y,double Z){ return Vec3d(X,Sign*Y,Z); };
			// The shoulder stations are also used by the thermal surface.
			auto Lip = [&](int I)
			{
				const auto& P = entry::Profile(I,true);
				return S(P.Front,P.Beam,P.Centre);
			};
			const Vec3d Nose = Lip(0);
			const Vec3d Screen = Lip(8);
			const Vec3d Shoulder = Lip(17);
			const Vec3d Root = Lip(entry::FoilStart);
			const Vec3d Wrist = Lip(32);
			const Vec3d Tip = Lip(entry::HalfSpan);
			const Vec3d Return = S(-8.39,11.1,1.25);
			const Vec3d Pivot = S(-6.05,5.,1.3);
			const Vec3d Back = S(-9.25,2.38,.57);
			const Vec3d Mouth = S(-10.36,4.05,1.513);
			const Vec3d Brow = S(6.13,1.24,2.09);
			const Vec3d Spine = S(-2.,1.73,2.22);
			const Vec3d Neck = S(-8.62,1.62,1.96);
			const Vec3d Chin = S(10.,.94,-.34);
			const Vec3d Belly = S(-5.8,1.72,-.6);
			// Hull, sill and arched canopy surround.
			B.Quad(Nose,Screen,Brow,S(7.,0.,2.14),Skin);
			B.Quad(Screen,Shoulder,Spine,Brow,Skin);
			B.Quad(Brow,Spine,S(-2.,0.,2.52),S(7.,0.,2.14),{.45,.25});
			B.Quad(Spine,Neck,S(-9.,0.,2.1),S(-2.,0.,2.52),Skin);
			B.Quad(Nose,Chin,Belly,Shoulder,{.24,.14});
			B.Quad(Shoulder,Belly,Back,Spine,Skin);
			B.Quad(Neck,Back,S(-9.7,0.,-.18),S(-9.,0.,2.1),Shadow);
			B.Edge(Nose,Screen,.22,Rim);
			B.Edge(Screen,Shoulder,.19,Rim);
			B.Edge(Screen,Brow,.14,Rim);
			B.Edge(Brow,Spine,.13,Rim);
			B.Edge(Spine,Neck,.16,Rim);
			B.Edge(Neck,Back,.18,Rim);
			B.Edge(Back,S(-9.7,0.,-.18),.22,Rim);
			// Broad swept shoulder and forked tips.
			B.Quad(Shoulder,Root,Pivot,Back,{.42,.18});
			const Vec3d Elbow = Pivot+(Return-Pivot)*.72;
			B.Quad(Root,Wrist,Elbow,Pivot,Skin);
			B.Quad(Wrist,Tip,Return,Elbow,{.23,.12});
			B.Edge(Shoulder,Root,.19,Rim);
			B.Edge(Root,Wrist,.23,Rim);
			B.Edge(Wrist,Tip,.21,Rim);
			B.Edge(Pivot,Return,.28,Shadow);
			B.Edge(Pivot,Return,.17,Rim);
			for (double Side : {-1.,1.})
			{
				const Vec3d End = Return+S(.0,.02,Side*.87);
				const Vec3d Tail = Tip+S(-.2,.0,.57*Side);
				B.Quad(Tip,Tail,End,Return,Skin);
				B.Edge(Tail,End,.18,Rim);
				B.Edge(End,Return,.23,Hot);
			}
			// Raked twin fins and engine rings. The tail pulse moves aft.
			const Vec3d Foot = S(-1.65,3.91,1.92);
			const Vec3d Ear = S(-5.43,4.96,4.39);
			const Vec3d End = S(-7.1,5.05,4.31);
			const Vec3d Base = S(-7.58,4.38,2.04);
			B.Quad(Foot,Ear,End,Base,Shadow);
			B.Edge(Foot,Ear,.19,Rim);
			B.Edge(Ear,End,.22,Hot);
			B.Edge(End,Base,.24,Rim);
			B.Edge(Root,Mouth+S(.0,.82,.0),.18,Rim);
			B.Edge(Mouth+S(.0,.0,.85),Base,.17,Rim);
			for (int I=0; I<12; ++I)
			{
				const auto Unit = [&](int N){ return S(.0,std::cos(N*.523598775598),std::sin(N*.523598775598)); };
				const Vec3d A = Unit(I), C = Unit(I+1);
				B.Quad(Mouth+A*.48,Mouth+A*1.07,Mouth+C*1.07,Mouth+C*.48,Shadow);
				B.Quad(Mouth+A*.53,Mouth+A*.86,Mouth+C*.86,Mouth+C*.53,Hot,I/12.,(I+1)/12.);
			}
			for (const auto& R : {S(.0,.47,.0),S(.0,.0,.47)})
			{
				const Vec3d Tail = Mouth-S(17.,.0,.0);
				B.Quad(Mouth-R,Mouth+R,Tail+R*.07,Tail-R*.07,{.95,.52,.85});
				auto& V = B.Shape.Vertices;
				V[V.size()-1].Alpha = V[V.size()-2].Alpha = 0.;
			}
		}

		void Pylon(Builder& B, const Gate& G, double Side)
		{
			const Vec3d X = G.Forward*G.HalfWidthM;
			const Vec3d Y = G.Right*(G.HalfWidthM*Side);
			const Vec3d Z = G.Up*G.HalfHeightM;
			const Vec3d Tip = Y*.923;
			const Vec3d Rib = Y*1.021;
			for (double Sign : {-1.,1.})
			{
				const Vec3d Cap = Y*1.083+Z*(Sign*.232);
				const Vec3d Tail = Y*1.064+Z*(Sign*.128);
				const Vec3d End = Y*1.037+Z*(Sign*.177);
				// Offset the vanes from the gate plane. Their crown and
				// slim nose meet that plane exactly at the scoring radius.
				B.Quad(Tip,Rib+X*.06,Cap+X*.022,Tail,Shadow);
				B.Quad(Rib-X*.03,Y*1.1,Cap+X*.022,End-X*.03,{.2,.42});
				B.Edge(Tip,Tail,1.9,Rim);
				B.Edge(End-X*.03,Cap+X*.022,1.32,Hot);
				B.Edge(Tail,Cap+X*.022,.95,Rim);
				B.Edge(Y*.973+Z*(Sign*.029),Rib+Z*(Sign*.068),1.4,Hot);
			}
			B.Edge(Y*1.01,Y*1.158,1.95,Hot);
		}

		void Path(Builder& B, const Track& Route, int Next)
		{
			const auto& G = Route.Rings[Next];
			const double Start = Next>0 ? Route.Rings[Next-1].PaceSec : -6.;
			const double Scale = G.HalfWidthM;
			// Sparse pairs just below the sight line. Each turn follows
			// the real Hermite segment, including its vertical profile.
			for (int I=1; I<5; ++I)
			{
				const double K = I*.2;
				const double Time = Start+(G.PaceSec-Start)*K;
				// Track::At clamps to the starting plane. Extend the
				// incoming tangent behind it for the run-up.
				const auto Point = Next==0 ? Aim{G.CenterM+G.Forward*(Time*G.VelocityMps),
					G.Forward*G.VelocityMps} : Route.At(Time);
				const Vec3d Forward = normalized(Point.VelocityMps);
				const Vec3d Across = normalized(cross(Vec3d(0.,0.,1.), Forward));
				const Vec3d Top = cross(Forward, Across);
				const double Angle = Next==0 ? G.BankRad :
					Route.Rings[Next-1].BankRad*(1.-K)+G.BankRad*K;
				const Vec3d Wing = Across*std::cos(Angle)-Top*std::sin(Angle);
				const Vec3d P = Point.PositionM-G.CenterM-cross(Forward,Wing)*(Scale*.128);
				for (double Side : {-1.,1.})
				{
					const Vec3d A = P+Wing*(Side*.106*Scale);
					const Vec3d C = P+(Wing*(Side*.174)-Forward*.056)*Scale;
					B.Edge(A,C,1.14,{.04,.51});
					B.Edge(A,C,.67,{.93,.71,.94},K,K+.06);
				}
			}
		}
	}

	ProjectionMesh DrawPaceShip()
	{
		Builder B(720);
		for (double Side : {-1.,1.}) { WyvernSide(B,Side); }
		return std::move(B.Shape);
	}

	ProjectionMesh DrawBeacons(const Track& Route, int Next)
	{
		if (Next<0 || Next>Legs) { return {}; }
		Builder B(340);
		for (double Side : {-1.,1.}) { Pylon(B,Route.Rings[Next],Side); }
		Path(B,Route,Next);
		return std::move(B.Shape);
	}
}
