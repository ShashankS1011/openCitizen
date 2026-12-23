// How much of whom is inside whom (see README.md here). Built and run by body_check.py.
//   check <tape...>                 one line for every frame of every body, as CSV on standard output
//   draw <skin folder> <out.ppm> <tape> <frame:who[:b]>...   pictures of the real dressed mesh (b: as it was before the last solve)
//   truth <skin folder> <tape> <frame:who>...   the same volumes from the mesh itself, slowly, to test the check
#include <algorithm>
#include <cstdlib>
#include <set>

#include "SpaceBodyHold.h"
#include "SpaceBodyEase.h"
#include "SpaceBodyFeet.h"
#include "SpaceBodyRest.h"
#include "SpaceBodyLegs.h"
#include "tape.h"
#include "solve.h"

using namespace SpaceBody;

static int Check(int N, char** Args)
{
	std::printf("stage,frame,time,who,garment,label,speed,seated,kneel,act,cover,armed,aim,hold_l,hold_r,known");
	for (const char* When : {"b", "a"})
	{
		for (int S = 0; S < 2; ++S) for (int L = 0; L < 4; ++L) for (int V = 0; V < Against; ++V) { std::printf(",%s:%s %s in %s", When, S ? "right" : "left", PartName(L), SolidName(V)); }
		std::printf(",%s:calves in each other,%s:thighs in each other", When, When);
		for (int V = 0; V < Solids; ++V) { std::printf(",%s:weapon in %s", When, SolidName(V)); }
	}
	std::printf("\n");
	for (int I = 0; I < N; ++I)
	{
		FTape T; if (!T.Read(Args[I])) { continue; }
		Resolve(T);
		for (const FFrame& F : T.Frames)
		{
			if (F.In.bDead) { continue; }
			const FShape& Shape = ShapeNamed(T.Words[F.Garment]);
			std::string Label = T.Words[F.Label]; std::replace(Label.begin(), Label.end(), ',', ';');
			std::printf("%d,%u,%.3f,%u,%s,%s,%.0f,%.2f,%.2f,%.2f,%.2f,%.0f,%.2f,%.2f,%.2f,%d", T.Stage, F.Frame, F.Time, F.Who, T.Words[F.Garment].c_str(), Label.c_str(), F.In.Speed, F.In.Seated, F.In.Kneel, F.In.Act, F.In.Cover, F.In.Armed, F.In.Aim, F.In.Hold[0], F.In.Hold[1], Shape.bKnown);
			for (const FPose* P : {&F.Before, &F.After})
			{
				FClip C = Measure(*P, Shape);
				// (A hand in a pocket is inside because it should be.)
				for (int S = 0; S < 2; ++S) { if ((F.In.Pockets>>S)&1) { for (int L : {int(Palm), int(Fingers)}) for (int V : {int(Hips), int(Belly), int(ThighL), int(ThighR)}) { C.Arm[S][L][V] = 0.; } } }
				for (auto& S : C.Arm) for (auto& L : S) for (double V : L) { if (V < .05) { std::printf(",0"); } else { std::printf(",%.1f", V); } }
				std::printf(",%.1f,%.1f", C.Legs[0], C.Legs[1]);
				double Gun[Solids]; MeasureGun(*P, Shape, F.In, Gun); for (const double V : Gun) { std::printf(V < .05 ? ",0" : ",%.1f", V); }
			}
			std::printf("\n");
		}
	}
	return 0;
}

static const FFrame* Find(const FTape& T, const char* Key, bool& bBefore)
{
	unsigned Fr = 0, Who = 0; char B = 0;
	const int N = std::sscanf(Key, "%u:%u:%c", &Fr, &Who, &B);
	bBefore = N == 3 && B == 'b';
	for (const FFrame& F : T.Frames) { if (F.Frame == Fr && F.Who == Who) { return &F; } }
	return nullptr;
}

/** Which of our parts a vertex belongs to: 0 trunk, 1 legs, 2 left arm, 3 right arm. */
static int PieceOf(int Bone)
{
	if (Bone < SideL) { return 0; }
	const int B = (Bone-SideL)%PerSide, S = (Bone-SideL)/PerSide;
	return B == Collar ? 0 : B >= Thigh ? 1 : 2+S;
}

struct FPicture
{
	int W, H; std::vector<unsigned char> Rgb; std::vector<double> Z;
	FPicture(int InW, int InH) : W(InW), H(InH), Rgb(InW*InH*3, 236), Z(InW*InH, -1.e9) {}
	void Face(const FV (&P)[3], const unsigned char (&C)[3])
	{
		const FV N = (P[1]-P[0]).Cross(P[2]-P[0]).Unit();
		const double L = .32+.68*std::abs(N.Dot(FV{.35,.45,.82}.Unit()));
		const int X0 = std::max(0, int(std::floor(std::min({P[0].X,P[1].X,P[2].X})))), X1 = std::min(W-1, int(std::ceil(std::max({P[0].X,P[1].X,P[2].X}))));
		const int Y0 = std::max(0, int(std::floor(std::min({P[0].Y,P[1].Y,P[2].Y})))), Y1 = std::min(H-1, int(std::ceil(std::max({P[0].Y,P[1].Y,P[2].Y}))));
		const double D = (P[1].X-P[0].X)*(P[2].Y-P[0].Y)-(P[2].X-P[0].X)*(P[1].Y-P[0].Y);
		if (std::abs(D) < 1.e-9) { return; }
		for (int Y = Y0; Y <= Y1; ++Y) for (int X = X0; X <= X1; ++X)
		{
			const double A = ((P[1].X-X)*(P[2].Y-Y)-(P[2].X-X)*(P[1].Y-Y))/D, B = ((P[2].X-X)*(P[0].Y-Y)-(P[0].X-X)*(P[2].Y-Y))/D, G = 1.-A-B;
			if (A < 0. || B < 0. || G < 0.) { continue; }
			const double Dz = A*P[0].Z+B*P[1].Z+G*P[2].Z; const int I = Y*W+X;
			if (Dz <= Z[I]) { continue; }
			Z[I] = Dz; for (int K = 0; K < 3; ++K) { Rgb[I*3+K] = static_cast<unsigned char>(std::min(255., C[K]*L)); }
		}
	}
};

static bool Load(std::map<std::string, FSkin>& Skins, const std::string& Folder, const std::string& Name)
{
	if (Skins.count(Name)) { return Skins[Name].Points > 0; }
	std::string Full = Name;
	if (Full.rfind("SK_StreetWear_", 0) == 0) { Full = "SKM_Orbital_"+Full.substr(14); }
	return Skins[Name].Read(Folder+"/"+Full+".skin");
}

static int Draw(int N, char** Args)
{
	FTape T; if (N < 4 || !T.Read(Args[2])) { return 1; }
	Resolve(T);
	std::map<std::string, FSkin> Skins;
	constexpr int Cell = 420, Tall = 560; const double Scale = 2.85;
	const int Rows = N-3, Views = 4;
	FPicture Pic(Cell*Views, Tall*Rows);
	for (int R = 0; R < Rows; ++R)
	{
		bool bBefore; const FFrame* F = Find(T, Args[3+R], bBefore);
		if (!F) { std::fprintf(stderr, "no frame %s\n", Args[3+R]); continue; }
		const FPose& Pose = bBefore ? F->Before : F->After; const std::string& Name = T.Words[F->Garment];
		if (!Load(Skins, Args[0], Name)) { std::fprintf(stderr, "no skin %s\n", Name.c_str()); continue; }
		const FSkin& Skin = Skins[Name]; const FShape& Shape = ShapeNamed(Name);
		std::vector<FV> P = Skin.Pose(Pose);
		// A plain head to go with it.
		std::vector<int> Piece(Skin.Points); std::vector<char> In(Skin.Points, 0);
		for (int I = 0; I < Skin.Points; ++I)
		{
			Piece[I] = PieceOf(Skin.B[I*4]);
			if (Piece[I] >= 2 && !((Skin.B[I*4]-SideL)%PerSide == Upper)) { for (int S = 0; S < Solids; ++S) { if (Shape.bHas[S] && Outside(Pose, Shape, S, P[I]).Out < -.5) { In[I] = 1; } } }
		}
		std::vector<std::uint32_t> Tri = Skin.Tri;
		{
			const FX& H = Pose.B[Head]; const int Base = int(P.size());
			for (int A = 0; A <= 12; ++A) for (int B = 0; B < 20; ++B)
			{
				const double U = A*3.14159/12., V = B*6.28318/20.;
				P.push_back(H.At({8.2+11.4*std::cos(U), 2.2+9.4*std::sin(U)*std::cos(V), 7.6*std::sin(U)*std::sin(V)})); Piece.push_back(B == 0 ? 5 : 4); In.push_back(0);
			}
			for (unsigned A = 0; A < 12; ++A) for (unsigned B = 0; B < 20; ++B) { const unsigned a = Base+A*20+B, b = Base+A*20+(B+1)%20; for (unsigned X : {a, b, a+20, b, b+20, a+20}) { Tri.push_back(X); } }
		}
		if (F->In.Armed > .5f)
		{
			// The weapon as it is measured: a bar.
			const float* G = F->In.Gun; const FX Gun = Pose.B[Of(Hand, 1)]*FX{FQ{G[0], G[1], G[2], G[3]}, {G[4], G[5], G[6]}};
			const bool bLong = F->In.Butt < -8.f; const double Near = bLong ? F->In.Butt : -3., Far = bLong ? 46. : 16., R = bLong ? 2.5 : 1.5, Z = bLong ? 5. : 4.;
			const unsigned Base = unsigned(P.size());
			for (int E = 0; E < 2; ++E) for (int K = 0; K < 8; ++K) { P.push_back(Gun.At({E ? Far : Near, R*std::cos(K*.7854), Z+R*std::sin(K*.7854)})); Piece.push_back(5); In.push_back(0); }
			for (unsigned K = 0; K < 8; ++K) { const unsigned a = Base+K, b = Base+(K+1)%8; for (unsigned X : {a, b, a+8, b, b+8, a+8}) { Tri.push_back(X); } }
		}
		const FV Mid{0.,0.,88.};
		for (int V = 0; V < Views; ++V)
		{
			// From in front, from their left ahead, from their right side, from behind.
			const double A = (V == 0 ? 0. : V == 1 ? .8 : V == 2 ? -1.45 : 3.1416);
			const double C = std::cos(A), S = std::sin(A);
			const auto To = [&](const FV& Q) { const FV D = Q-Mid; const double X = D.X*C-D.Y*S, Y = D.X*S+D.Y*C; return FV{Cell*(V+.5)+X*Scale, Tall*(R+.5)-D.Z*Scale, Y}; };
			for (size_t I = 0; I+2 < Tri.size(); I += 3)
			{
				const FV Q[3] = {To(P[Tri[I]]), To(P[Tri[I+1]]), To(P[Tri[I+2]])};
				if (Q[0].X < Cell*V || Q[0].X > Cell*(V+1)) { continue; }
				static const unsigned char Colour[7][3] = {{150,158,170},{118,128,150},{232,168,92},{104,188,150},{214,180,160},{150,90,80},{226,40,40}};
				const int K = In[Tri[I]]+In[Tri[I+1]]+In[Tri[I+2]] >= 2 ? 6 : Piece[Tri[I]];
				Pic.Face(Q, Colour[K]);
			}
		}
		const FClip C = Measure(Pose, Shape);
		std::printf("%s %s %s:", Args[3+R], Name.c_str(), T.Words[F->Label].c_str());
		for (int S = 0; S < 2; ++S) for (int L = 0; L < 4; ++L) for (int V = 0; V < Against; ++V) { if (C.Arm[S][L][V] > 1.) { std::printf(" %s %s in %s %.0f;", S ? "right" : "left", PartName(L), SolidName(V), C.Arm[S][L][V]); } }
		if (C.Legs[0] > 1.) { std::printf(" calves %.0f;", C.Legs[0]); } if (C.Legs[1] > 1.) { std::printf(" thighs %.0f;", C.Legs[1]); }
		double Gun[Solids]; MeasureGun(Pose, Shape, F->In, Gun); for (int V = 0; V < Solids; ++V) { if (Gun[V] > 1.) { std::printf(" weapon in %s %.0f;", SolidName(V), Gun[V]); } }
		std::printf("\n");
	}
	FILE* Out = std::fopen(Args[1], "wb"); std::fprintf(Out, "P6\n%d %d\n255\n", Pic.W, Pic.H); std::fwrite(Pic.Rgb.data(), 1, Pic.Rgb.size(), Out); std::fclose(Out);
	return 0;
}

/** Times round the point the surface goes (Van Oosterom): about one inside, about none outside, whatever holes it has. */
static double Winding(const std::vector<FV>& P, const std::vector<std::uint32_t>& Tri, const FV& At)
{
	double Sum = 0.;
	for (size_t I = 0; I < Tri.size(); I += 3)
	{
		const FV A = P[Tri[I]]-At, B = P[Tri[I+1]]-At, C = P[Tri[I+2]]-At;
		const double a = A.Size(), b = B.Size(), c = C.Size();
		Sum += 2.*std::atan2(A.Dot(B.Cross(C)), a*b*c+A.Dot(B)*c+B.Dot(C)*a+C.Dot(A)*b);
	}
	return std::abs(Sum)/(4.*3.14159265);
}

static int Truth(int N, char** Args)
{
	FTape T; if (N < 3 || !T.Read(Args[1])) { return 1; }
	Resolve(T);
	std::map<std::string, FSkin> Skins;
	std::printf("frame,label,side,part,check,truth\n");
	for (int R = 2; R < N; ++R)
	{
		bool bBefore; const FFrame* F = Find(T, Args[R], bBefore); if (!F) { continue; }
		const std::string& Name = T.Words[F->Garment]; if (!Load(Skins, Args[0], Name)) { continue; }
		const FSkin& Skin = Skins[Name]; const FShape& Shape = ShapeNamed(Name); const FPose& Pose = bBefore ? F->Before : F->After;
		const std::vector<FV> P = Skin.Pose(Pose);
		std::vector<std::uint32_t> Body;
		for (int I = 0; I < Skin.Faces; ++I) { bool b = true; for (int K = 0; K < 3; ++K) { b &= PieceOf(Skin.B[Skin.Tri[I*3+K]*4]) < 2; } if (b) { for (int K = 0; K < 3; ++K) { Body.push_back(Skin.Tri[I*3+K]); } } }
		const FClip C = Measure(Pose, Shape);
		for (int Side = 0; Side < 2; ++Side)
		{
			FDisc D[MostDiscs]; const int M = DiscsOf(Pose, Shape, Side, D);
			double Real[4] = {}, Mine[4] = {};
			for (int I = 0; I < M; ++I)
			{
				const FV A = (std::abs(D[I].Axis.Z) < .9 ? FV{0,0,1} : FV{1,0,0}).Cross(D[I].Axis).Unit(), B = D[I].Axis.Cross(A);
				int In = 0, All = 0;
				for (double r : {.35, .8}) for (int K = 0; K < (r < .5 ? 5 : 11); ++K)
				{
					const double G = K*6.28318/(r < .5 ? 5 : 11); const double Rr = std::max(0., D[I].R*r-D[I].Give*r);
					In += Winding(P, Body, D[I].At+A*(std::cos(G)*Rr)+B*(std::sin(G)*Rr)) > .5; ++All;
				}
				Real[D[I].Part] += 3.14159*D[I].R*D[I].R*D[I].Long*In/All;
			}
			for (int L = 0; L < 4; ++L) { for (int V = 0; V < Skull; ++V) { Mine[L] += C.Arm[Side][L][V]; } std::printf("%s,%s,%s,%s,%.0f,%.0f\n", Args[R], T.Words[F->Label].c_str(), Side ? "right" : "left", PartName(L), Mine[L], Real[L]); }
		}
	}
	return 0;
}

int main(int N, char** A)
{
	const std::string What = N > 1 ? A[1] : "";
	if (What == "check") { return Check(N-2, A+2); }
	if (What == "draw") { return Draw(N-2, A+2); }
	if (What == "truth") { return Truth(N-2, A+2); }
	std::fprintf(stderr, "check | draw | truth\n"); return 2;
}
