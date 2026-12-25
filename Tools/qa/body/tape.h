#pragma once

#include <cstddef>// Reads what -BodyTape wrote (Source/SpaceGame/Private/SpaceBodyTape.cpp), and the skins garments.py writes.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <vector>

#include "SpaceBodyShape.h"

struct FFrame
{
	std::uint32_t Frame = 0, Who = 0; float Time = 0.f;
	int Garment = 0, Label = 0;
	SpaceBody::FInput In;
	SpaceBody::FPose Before, After;
};

struct FTape
{
	int Stage = 0;
	std::vector<std::string> Words;
	std::vector<FFrame> Frames;
	std::vector<FFrame> Changes; // how somebody last stood in the simple body people have from afar, a frame before their first one here

	static void Pose(const unsigned char*& P, SpaceBody::FPose& Out)
	{
		for (auto& B : Out.B)
		{
			float V[3]; std::int16_t Q[4];
			std::memcpy(V, P, 12); std::memcpy(Q, P+12, 8); P += 20;
			B.T = {V[0], V[1], V[2]};
			B.R = SpaceBody::FQ{Q[0]/32767., Q[1]/32767., Q[2]/32767., Q[3]/32767.}.Unit();
		}
	}
	bool Read(const char* Path)
	{
		FILE* F = std::fopen(Path, "rb");
		if (!F) { std::fprintf(stderr, "no %s\n", Path); return false; }
		std::fseek(F, 0, SEEK_END); const long N = std::ftell(F); std::rewind(F);
		std::vector<unsigned char> All(N); if (std::fread(All.data(), 1, N, F) != size_t(N)) { std::fclose(F); return false; } std::fclose(F);
		std::uint32_t Head[4]; if (N < 16) { return false; } std::memcpy(Head, All.data(), 16);
		if (Head[0] != 0x50544231u || Head[1] != SpaceBody::Count) { std::fprintf(stderr, "%s is no tape of this rig\n", Path); return false; }
		Stage = int(Head[3]);
		const size_t InSize = Head[2], Row = 4+4+4+2+2+InSize+2*SpaceBody::Count*20;
		const unsigned char* P = All.data()+16; const unsigned char* End = All.data()+N;
		while (P < End)
		{
			if (*P == 'W')
			{
				if (P+4 > End) { break; }
				std::uint16_t Id; std::memcpy(&Id, P+1, 2); const int L = P[3];
				if (P+4+L > End) { break; }
				if (Words.size() <= Id) { Words.resize(Id+1); }
				Words[Id].assign(reinterpret_cast<const char*>(P+4), L); P += 4+L;
			}
			else if (*P == 'P')
			{
				if (P+1+Row > End) { break; }
				++P; FFrame R; std::uint16_t G, W;
				std::memcpy(&R.Frame, P, 4); std::memcpy(&R.Time, P+4, 4); std::memcpy(&R.Who, P+8, 4); std::memcpy(&G, P+12, 2); std::memcpy(&W, P+14, 2);
				P += 16;
				// (Tapes from before the weapon's butt was noted lack those four bytes.)
				const size_t Cut = InSize+4 == sizeof(R.In) ? offsetof(SpaceBody::FInput, Butt) : InSize;
				std::memcpy(&R.In, P, std::min(Cut, sizeof(R.In)));
				if (Cut != InSize) { R.In.Butt = -22.f; std::memcpy(reinterpret_cast<unsigned char*>(&R.In)+Cut+4, P+Cut, InSize-Cut); }
				P += InSize;
				Pose(P, R.Before); Pose(P, R.After); R.Garment = G; R.Label = W;
				(Words[W].rfind("as before|", 0) == 0 ? Changes : Frames).push_back(R);
			}
			else { std::fprintf(stderr, "%s: lost at byte %ld\n", Path, long(P-All.data())); break; }
		}
		// (Tapes from before 22 December 19:00 say .05 for everybody who is only looked at every few frames.)
		std::map<std::uint32_t, std::uint32_t> Last; std::map<int, int> Often;
		for (const FFrame& R : Frames) { if (R.In.Dt < .0499f) { ++Often[int(R.In.Dt*1.e4f+.5f)]; } }
		float Usual = 1.f/30.f; int Most = 0; for (const auto& [D, N_] : Often) { if (N_ > Most) { Most = N_; Usual = D*1.e-4f; } }
		for (FFrame& R : Frames)
		{
			const auto Was = Last.find(R.Who); const int Gap = Was == Last.end() ? 0 : int(R.Frame-Was->second); Last[R.Who] = R.Frame;
			if (Gap > 1 && Gap < 9 && std::abs(R.In.Dt-.05f) < 1.e-5f) { R.In.Dt = Gap*Usual; }
		}
		return !Frames.empty();
	}
};

struct FSkin
{
	int Bones = 0, Points = 0, Faces = 0;
	std::vector<float> Inv, At, W; std::vector<unsigned char> B; std::vector<std::uint32_t> Tri;
	bool Read(const std::string& Path)
	{
		FILE* F = std::fopen(Path.c_str(), "rb"); if (!F) { return false; }
		char M[4]; std::uint32_t N[3]; std::fread(M, 1, 4, F); std::fread(N, 4, 3, F);
		Bones = N[0]; Points = N[1]; Faces = N[2];
		Inv.resize(Bones*12); At.resize(Points*3); B.resize(Points*4); W.resize(Points*4); Tri.resize(Faces*3);
		std::fread(Inv.data(), 4, Inv.size(), F); std::fread(At.data(), 4, At.size(), F); std::fread(B.data(), 1, B.size(), F); std::fread(W.data(), 4, W.size(), F); std::fread(Tri.data(), 4, Tri.size(), F);
		std::fclose(F); return true;
	}
	std::vector<SpaceBody::FV> Pose(const SpaceBody::FPose& P) const
	{
		using namespace SpaceBody;
		std::vector<double> M(Bones*12);
		for (int I = 0; I < Bones; ++I)
		{
			const FV X = P.B[I].R.Turn({1,0,0}), Y = P.B[I].R.Turn({0,1,0}), Z = P.B[I].R.Turn({0,0,1}), T = P.B[I].T;
			const double A[3][4] = {{X.X,Y.X,Z.X,T.X},{X.Y,Y.Y,Z.Y,T.Y},{X.Z,Y.Z,Z.Z,T.Z}};
			const float* V = &Inv[I*12];
			for (int R = 0; R < 3; ++R) for (int C = 0; C < 4; ++C) { M[I*12+R*4+C] = A[R][0]*V[C]+A[R][1]*V[4+C]+A[R][2]*V[8+C]+(C == 3 ? A[R][3] : 0.); }
		}
		std::vector<FV> Out(Points);
		for (int I = 0; I < Points; ++I)
		{
			const double X = At[I*3], Y = At[I*3+1], Z = At[I*3+2]; double O[3] = {};
			for (int K = 0; K < 4; ++K)
			{
				const double w = W[I*4+K]; if (w <= 0.) { continue; } const double* m = &M[B[I*4+K]*12];
				for (int R = 0; R < 3; ++R) { O[R] += w*(m[R*4]*X+m[R*4+1]*Y+m[R*4+2]*Z+m[R*4+3]); }
			}
			Out[I] = {O[0], O[1], O[2]};
		}
		return Out;
	}
};
