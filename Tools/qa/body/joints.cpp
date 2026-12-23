// Learns what our people's joints do (SpaceBodyJoints.h) from captured clips.
//   joints learn <tape...>  > Tools/qa/body/limits.inl      tapes made with -ClipTape: one "person" for each clip
//   joints look <tape...>   ranges of each joint only
// A clip that is itself wrong teaches nothing: one with an arm in the body, or an elbow bent the wrong way, is left out whole. Of the rest the
// loneliest half a percent of the frames of each joint is cut.
#include <algorithm>
#include <cstdlib>
#include <set>
#include <unordered_map>
#include "tape.h"
#include "SpaceBodyJoints.h"

using namespace SpaceBody;

int main(int N, char** Args)
{
	const bool bLearn = N > 1 && std::string(Args[1]) == "learn";
	std::vector<FQ> Turns[Joints]; std::map<std::string, FShape> Shapes;
	int Good = 0; std::map<std::string, int> Bad;
	for (int I = 2; I < N; ++I)
	{
		FTape T; if (!T.Read(Args[I])) { continue; }
		std::map<std::pair<std::uint32_t, int>, std::vector<const FFrame*>> Clips;
		for (const FFrame& F : T.Frames)
		{
			const std::string& L = T.Words[F.Label];
			if (F.In.bDead || L.rfind("-|0|", 0) != 0) { continue; }
			std::string Low = L; for (char& C : Low) { C = char(std::tolower(C)); }
			bool bNot = false; for (const char* W : {"kimodo", "death", "dead", "ragdoll", "fall", "additive", "_ao_", "aimoffset", "_aim_"}) { bNot |= Low.find(W) != std::string::npos; }
			if (!bNot) { Clips[{F.Who, F.Label}].push_back(&F); }
		}
		for (const auto& [Key, All] : Clips)
		{
			const FFrame& First = *All[0]; const std::string& G = T.Words[First.Garment];
			if (!Shapes.count(G)) { Shapes[G] = ShapeOf(G); }
			int Clipped = 0, Bent = 0;
			for (const FFrame* F : All)
			{
				const FClip C = Measure(F->Before, Shapes[G]); double Most = std::max(C.Legs[0], C.Legs[1]);
				for (auto& S : C.Arm) for (int L = 0; L < 2; ++L) for (int V = 0; V <= Skull; ++V) { Most = std::max(Most, S[L][V]); }
				Clipped += Most > 300.;
				double Past = 0.; for (int S = 0; S < 2; ++S) for (int J : {JElbow, JKnee}) { Past = std::max(Past, PastEnds(JointTurn(F->Before, J, S), J)); }
				Bent += Past > 0.;
			}
			if (Clipped*50 > int(All.size()) || Bent*50 > int(All.size())) { ++Bad[T.Words[First.Label]+(Clipped*50 > int(All.size()) ? "  (clips)" : "  (joint)")]; continue; }
			++Good;
			for (const FFrame* F : All) for (int J = 0; J < Joints; ++J) for (int S = 0; S < (bOneOnly(J) ? 1 : 2); ++S) { Turns[J].push_back(JointTurn(F->Before, J, S)); }
		}
	}
	std::fprintf(stderr, "%d clips taken, %d left out\n", Good, int(Bad.size())); for (const auto& [W, C] : Bad) { std::fprintf(stderr, "   out: %s\n", W.c_str()); }
	if (bLearn) { std::printf("// Learned by Tools/qa/body/joints.cpp from %d captured clips. Not by hand.\n", Good); }
	for (int J = 0; J < Joints; ++J)
	{
		static FJointMap M; M = {}; if (Turns[J].empty()) { return 1; }
		// The mean turn, by the way most of them lie.
		FQ Mean = Turns[J][Turns[J].size()/2];
		for (int K = 0; K < 8; ++K) { FV Sum; for (const FQ& Q : Turns[J]) { Sum += (Mean.Inv()*Q).Unit().Vec(); } Mean = (Mean*FQ::Of(Sum*(1./Turns[J].size()))).Unit(); }
		M.Mean[0] = Mean.X; M.Mean[1] = Mean.Y; M.Mean[2] = Mean.Z; M.Mean[3] = Mean.W;
		std::vector<FV> P; P.reserve(Turns[J].size()); for (const FQ& Q : Turns[J]) { P.push_back(SwingRoll(Q, M.Mean)); }
		const auto Box = [](const FV& V, int X, int Y, int Z) { return ((std::int64_t(std::floor(V.X/10.))+X+64)<<16)+((std::int64_t(std::floor(V.Y/10.))+Y+64)<<8)+std::int64_t(std::floor(V.Z/10.))+Z+64; };
		std::unordered_map<std::int64_t, int> Full; for (const FV& V : P) { ++Full[Box(V, 0, 0, 0)]; }
		std::vector<int> Near(P.size()); std::unordered_map<std::int64_t, int> Round;
		for (size_t I = 0; I < P.size(); ++I)
		{
			const auto Key = Box(P[I], 0, 0, 0); const auto It = Round.find(Key);
			if (It != Round.end()) { Near[I] = It->second; continue; }
			int C = 0; for (int X = -1; X < 2; ++X) for (int Y = -1; Y < 2; ++Y) for (int Z = -1; Z < 2; ++Z) { const auto F = Full.find(Box(P[I], X, Y, Z)); C += F == Full.end() ? 0 : F->second; }
			Round[Key] = Near[I] = C;
		}
		std::vector<int> Order = Near; const size_t Cut = P.size()/200; std::nth_element(Order.begin(), Order.begin()+Cut, Order.end());
		for (auto& A : M.Roll) for (auto& B : A) { B[0] = 127; B[1] = -127; }
		FV Lo{1.e9, 1.e9, 1.e9}, Hi = -Lo; int Kept = 0, Cells = 0;
		for (size_t I = 0; I < P.size(); ++I)
		{
			if (Near[I] < Order[Cut]) { continue; }
			const FV& V = P[I]; ++Kept;
			Lo = {std::min(Lo.X, V.X), std::min(Lo.Y, V.Y), std::min(Lo.Z, V.Z)}; Hi = {std::max(Hi.X, V.X), std::max(Hi.Y, V.Y), std::max(Hi.Z, V.Z)};
			std::int8_t* R = M.Roll[std::clamp(int((V.X+180.)/SwingStep), 0, SwingCells-1)][std::clamp(int((V.Y+180.)/SwingStep), 0, SwingCells-1)];
			const int Z = std::clamp(int(std::lround(V.Z/1.5)), -126, 126); R[0] = std::int8_t(std::min<int>(R[0], Z)); R[1] = std::int8_t(std::max<int>(R[1], Z));
		}
		for (auto& A : M.Roll) for (auto& B : A) { Cells += B[0] <= B[1]; }
		std::fprintf(stderr, "%-9s %7d frames, %3d directions; swing %4.0f..%4.0f, %4.0f..%4.0f, roll %4.0f..%4.0f\n", JointName(J), Kept, Cells, Lo.X, Hi.X, Lo.Y, Hi.Y, Lo.Z, Hi.Z);
		if (!bLearn) { continue; }
		std::printf("{{%.6f, %.6f, %.6f, %.6f}, {", M.Mean[0], M.Mean[1], M.Mean[2], M.Mean[3]);
		for (int A = 0; A < SwingCells; ++A) { std::printf("{"); for (int B = 0; B < SwingCells; ++B) { std::printf("{%d,%d}%s", M.Roll[A][B][0], M.Roll[A][B][1], B+1 < SwingCells ? "," : ""); } std::printf("}%s\n", A+1 < SwingCells ? "," : ""); }
		std::printf("}},\n");
	}
	return 0;
}
