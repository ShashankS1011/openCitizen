#pragma once

#include <string_view>
#include <vector>

#include "SpaceBodyRig.h"

// How thick a dressed body is and how much of one part of it is inside another, in cubic centimetres. The sizes come from the
// outfits themselves (Tools/qa/body/bake.py). The check and the solve in the game (SpaceBodyHold.h) both go by this.
namespace SpaceBody
{
	/** The trunk and the legs as the space between planes, in the space of a bone. */
	enum ESolid : std::uint8_t { Hips, Belly, Ribs, Chest, Throat, ThighL, ThighR, CalfL, CalfR, Skull, Solids };
	inline const char* SolidName(int I) { static const char* const N[] = {"hips", "belly", "ribs", "chest", "neck", "left thigh", "right thigh", "left calf", "right calf", "head", "other arm"}; return N[I]; }
	inline int BoneOf(int Solid) { static const int B[] = {Pelvis, Spine2, Spine4, Spine5, Neck1, Of(Thigh,0), Of(Thigh,1), Of(Calf,0), Of(Calf,1), Head}; return B[Solid]; }

	constexpr int Planes = 34, Stations = 5;
	struct FWays
	{
		FV N[Planes];
		FWays()
		{
			const double Pi = 3.14159265358979, S = std::sqrt(.5);
			for (int I = 0; I < 16; ++I) { N[I] = {0., std::cos(I*Pi/8.), std::sin(I*Pi/8.)}; }
			for (int I = 0; I < 8; ++I) { const double A = I*Pi/4.; N[16+I] = {S, S*std::cos(A), S*std::sin(A)}; N[24+I] = {-S, S*std::cos(A), S*std::sin(A)}; }
			N[32] = {1.,0.,0.}; N[33] = {-1.,0.,0.};
		}
	};
	inline const FWays& Ways() { static const FWays W; return W; }

	struct FStation { double R = 5., Y = 0., Z = 0.; };
	struct FShape
	{
		double D[Solids][Planes] = {};
		bool bHas[Solids] = {};
		FStation Arm[2][2][Stations], Leg[2][2][Stations]; // [side][upper, lower]
		bool bKnown = false;
		FV Mid[Solids]; double Round[Solids] = {}; // a ball round each solid, to pass over what is far off
	};

	struct FShapeRow { std::string_view Mesh; short Solid[9][Planes]; short Limb[8][Stations][3]; };

	/** By the name of the garment's mesh. One nobody has measured gets an ordinary build. */
	inline FShape ShapeOf(std::string_view Name)
	{
		static const FShapeRow Rows[] = {
#include "../Private/SpaceBodyShapes.inl"
		};
		const auto Same = [](std::string_view A, std::string_view B)
		{
			const auto Low = [](char C) { return C >= 'A' && C <= 'Z' ? char(C+32) : C; };
			if (A.size() != B.size()) { return false; }
			for (size_t I = 0; I < A.size(); ++I) { if (Low(A[I]) != Low(B[I])) { return false; } }
			return true;
		};
		const FShapeRow* Row = nullptr; const FShapeRow* Plain = Rows;
		for (const FShapeRow& R : Rows)
		{
			if (Same(R.Mesh, Name)) { Row = &R; }
			if (Same(R.Mesh, "SKM_Orbital_averagemale")) { Plain = &R; }
		}
		FShape Out;
		Out.bKnown = Row != nullptr;
		if (!Row) { Row = Plain; }
		for (int S = 0; S < 9; ++S)
		{
			for (int I = 0; I < Planes; ++I) { Out.D[S][I] = .25*Row->Solid[S][I]; Out.bHas[S] |= Row->Solid[S][I] != 0; }
		}
		for (int Side = 0; Side < 2; ++Side) for (int L = 0; L < 4; ++L) for (int K = 0; K < Stations; ++K)
		{
			const short* V = Row->Limb[Side*4+L][K];
			(L < 2 ? Out.Arm : Out.Leg)[Side][L&1][K] = {.25*V[0], .25*V[1], .25*V[2]};
		}
		// No outfit has a head: an ordinary one, from the head bone (X up, Y ahead).
		const FV Half{11.4, 9.4, 7.6}, Mid{8.2, 2.2, 0.};
		for (int I = 0; I < Planes; ++I)
		{
			const FV& N = Ways().N[I];
			Out.D[Skull][I] = std::sqrt(N.X*N.X*Half.X*Half.X+N.Y*N.Y*Half.Y*Half.Y+N.Z*N.Z*Half.Z*Half.Z)+N.Dot(Mid);
		}
		Out.bHas[Skull] = true;
		for (int S = 0; S < Solids; ++S)
		{
			const double* D = Out.D[S]; // (planes 0, 4, 8, 12, 32 and 33 make a box)
			Out.Mid[S] = {(D[32]-D[33])*.5, (D[0]-D[8])*.5, (D[4]-D[12])*.5};
			Out.Round[S] = FV{(D[32]+D[33])*.5, (D[0]+D[8])*.5, (D[4]+D[12])*.5}.Size();
		}
		return Out;
	}

	enum EPart : std::uint8_t { UpperArm, Forearm, Palm, Fingers, LowerLeg, Thighs, Parts };
	inline const char* PartName(int I) { static const char* const N[] = {"upper arm", "forearm", "hand", "fingers", "calf", "thigh"}; return N[I]; }

	/** A slice of a limb. Give: how far flesh and cloth let it sink in before it counts. */
	struct FDisc { FV At, Axis; double R = 0., Long = 0., Give = 0.; EPart Part = UpperArm; int Side = 0; double Along = 0.; };

	/** Of a disc of this radius, the area behind a line at this distance from its middle (negative: the middle is behind it). */
	inline double Behind(double R, double Distance)
	{
		const double H = std::clamp(Distance/R, -1., 1.);
		return R*R*(std::acos(H)-H*std::sqrt(1.-H*H));
	}

	inline int DiscsOf(const FPose& P, const FShape& Shape, int Side, FDisc* Out)
	{
		int N = 0;
		const int S = Of(0, Side);
		const auto Limb = [&](int A, int B, const FStation* Row, EPart Part, double Give, double Skip)
		{
			const FX& Bone = P.B[S+A];
			const FV Line = P.B[S+B].T-Bone.T;
			const double Long = Line.Size();
			for (int K = 0; K < Stations; ++K)
			{
				const double T = (K+.5)/Stations;
				if (T < Skip) { continue; }
				Out[N++] = {Bone.T+Line*T+Bone.R.Turn({0., Row[K].Y, Row[K].Z}), Line.Unit(), Row[K].R, Long/Stations, Give, Part, Side, T};
			}
		};
		// (The first part of an upper arm belongs to the armpit, where it always touches.)
		Limb(Upper, Lower, Shape.Arm[Side][0], UpperArm, 2.4, .4);
		Limb(Lower, Hand, Shape.Arm[Side][1], Forearm, .9, 0.);
		const FX& H = P.B[S+Hand];
		const FV Knuckle[2] = {P.B[S+Index1].T, P.B[S+Pinky1].T};
		for (const FV& K : Knuckle)
		{
			const FV Line = K-H.T;
			for (int I = 0; I < 2; ++I) { Out[N++] = {H.T+Line*(I ? .85 : .45), Line.Unit(), 1.9, Line.Size()*.42, .7, Palm, Side, I ? .85 : .45}; }
		}
		for (int F = 0; F < 5; ++F)
		{
			const FV A = P.B[S+Thumb1+3*F].T, B = P.B[S+Thumb1+3*F+1].T, C = P.B[S+Thumb1+3*F+2].T, End = C+(C-B)*.95;
			const double R = F == 0 ? 1.05 : F == 4 ? .75 : .85;
			Out[N++] = {(A+B)*.5, (B-A).Unit(), R, (B-A).Size(), .5, Fingers, Side, F+.2};
			Out[N++] = {(B+C)*.5, (C-B).Unit(), R, (C-B).Size(), .5, Fingers, Side, F+.5};
			Out[N++] = {(C+End)*.5, (End-C).Unit(), R*.9, (End-C).Size(), .5, Fingers, Side, F+.8};
		}
		return N;
	}
	constexpr int MostDiscs = 3+Stations+4+15;

	struct FTouch { double Out = 1.e9; FV Way; }; // how far outside the surface a point is, and which way is out

	inline FTouch Outside(const FPose& P, const FShape& Shape, int Solid, const FV& At)
	{
		const FX& Bone = P.B[BoneOf(Solid)];
		const FV L = Bone.Local(At);
		int Best = 0; double Most = -1.e9;
		for (int I = 0; I < Planes; ++I)
		{
			const double D = Ways().N[I].Dot(L)-Shape.D[Solid][I];
			if (D > Most) { Most = D; Best = I; }
		}
		return {Most, Bone.R.Turn(Ways().N[Best])};
	}

	/** Of one slice, how much is behind a surface, cm3. */
	inline double Sunk(const FDisc& D, const FTouch& T)
	{
		if (T.Out > D.R) { return 0.; }
		const double Along = T.Way.Dot(D.Axis);
		const double R = std::max(D.R*std::sqrt(std::max(0., 1.-Along*Along)), .35*D.R);
		return Behind(D.R, (T.Out+D.Give)*D.R/R)*D.Long;
	}

	constexpr int OtherArm = Solids, Against = Solids+1;
	/** What is inside what: [side][part of the arm][what it is in], and the legs in each other. */
	struct FClip
	{
		double Arm[2][4][Against] = {};
		double Legs[2] = {}; // the calves and feet in each other, the thighs in each other
		double Total() const { double T = Legs[0]+Legs[1]; for (auto& S : Arm) for (auto& L : S) for (double V : L) { T += V; } return T; }
	};

	inline FTouch FromLimb(const FV& A, const FV& B, double Ra, double Rb, const FV& At)
	{
		const FV Line = B-A;
		const double T = std::clamp((At-A).Dot(Line)/std::max(Line.Dot(Line), 1.e-6), 0., 1.);
		const FV Off = At-(A+Line*T);
		const double L = Off.Size();
		return {L-Mix(Ra, Rb, T), Off.Unit()};
	}

	inline FClip Measure(const FPose& P, const FShape& Shape)
	{
		FClip Out;
		FDisc Discs[2][MostDiscs];
		int N[2];
		for (int Side = 0; Side < 2; ++Side) { N[Side] = DiscsOf(P, Shape, Side, Discs[Side]); }
		for (int Side = 0; Side < 2; ++Side)
		{
			for (int I = 0; I < N[Side]; ++I)
			{
				const FDisc& D = Discs[Side][I];
				// Each slice once, in whatever it is deepest in.
				double Most = 0.; int In = -1;
				for (int S = 0; S < Solids; ++S)
				{
					if (!Shape.bHas[S]) { continue; }
					const double V = Sunk(D, Outside(P, Shape, S, D.At));
					if (V > Most) { Most = V; In = S; }
				}
				if (In >= 0) { Out.Arm[Side][D.Part][In] += Most; }
				if (Side == 1)
				{
					// The arms in each other, counted to the right one.
					const int L = Of(0, 0);
					double Arm = 0.;
					for (int Seg = 0; Seg < 3; ++Seg)
					{
						const FStation* Row = Shape.Arm[0][Seg == 0 ? 0 : 1];
						const FV A = P.B[L+(Seg == 0 ? Upper : Seg == 1 ? Lower : Hand)].T, B = Seg == 2 ? P.B[L+Middle1].T : P.B[L+(Seg == 0 ? Lower : Hand)].T;
						const double Ra = Seg == 2 ? 2.4 : Row[0].R, Rb = Seg == 2 ? 2. : Row[4].R;
						FTouch T = FromLimb(A, B, Ra, Rb, D.At);
						// (Two round things: the surface curves away from the slice.)
						T.Out += .35*std::max(0., D.R-T.Out)*D.R/(D.R+Ra);
						Arm = std::max(Arm, Sunk(D, T));
					}
					// Fingers over fingers is how hands are folded.
					if (D.Part == Palm || D.Part == Fingers) { Arm *= .35; }
					Out.Arm[1][D.Part][OtherArm] += Arm;
				}
			}
		}
		for (int Upper_ = 0; Upper_ < 2; ++Upper_)
		{
			const int A = Upper_ ? Thigh : Calf, B = Upper_ ? Calf : Foot;
			const FV A0 = P.B[Of(A,0)].T, B0 = P.B[Of(B,0)].T, A1 = P.B[Of(A,1)].T, B1 = P.B[Of(B,1)].T;
			// (The leg and not what hangs round it: the two halves of a coat lie against each other at every step.)
			const auto Leg = [&](int Side, int K) { return std::min(Shape.Leg[Side][1-Upper_][K].R, Upper_ ? 9.4-2.2*(K+.5)/Stations : 7.4); };
			for (int K = Upper_ ? 2 : 0; K < Stations; ++K)
			{
				const double T = (K+.5)/Stations;
				const FDisc D{A1+(B1-A1)*T, (B1-A1).Unit(), Leg(1, K), (B1-A1).Size()/Stations, Upper_ ? 2.5 : 1.2, Upper_ ? Thighs : LowerLeg, 1, T};
				FTouch C = FromLimb(A0, B0, Leg(0, 0), Leg(0, 4), D.At);
				C.Out += .35*std::max(0., D.R-C.Out)*.5;
				Out.Legs[Upper_] += Sunk(D, C);
			}
		}
		return Out;
	}

	/** The weapon in the right hand against the body it belongs to: receiver and barrel as one bar over the grip. */
	inline void MeasureGun(const FPose& P, const FShape& Shape, const FInput& In, double (&Out)[Solids])
	{
		for (double& V : Out) { V = 0.; }
		if (In.Armed < .5f) { return; }
		const FX Gun = P.B[Of(Hand, 1)]*FX{FQ{In.Gun[0], In.Gun[1], In.Gun[2], In.Gun[3]}, {In.Gun[4], In.Gun[5], In.Gun[6]}};
		const bool bLong = In.Butt < -8.f;
		// (The butt belongs in the shoulder when it is aimed.)
		const double From = bLong ? In.Butt+(In.Aim > .3f ? 9. : 0.) : -3., To = bLong ? 46. : 16., Step = (To-From)/12.;
		for (int I = 0; I < 12; ++I)
		{
			const FDisc D{Gun.At({From+(I+.5)*Step, 0., bLong ? 5. : 4.}), Gun.R.Turn({1.,0.,0.}), bLong ? 2.5 : 1.5, Step, .8, Palm, 1, 0.};
			double Most = 0.; int In_ = -1;
			for (int S = 0; S < Solids; ++S) { if (!Shape.bHas[S]) { continue; } const double V = Sunk(D, Outside(P, Shape, S, D.At)); if (V > Most) { Most = V; In_ = S; } }
			if (In_ >= 0) { Out[In_] += Most; }
		}
	}
}
