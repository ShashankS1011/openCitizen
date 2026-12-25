// stand_check <tapes>: how people stand who only stand: how far their arms hang from the trunk (as the clip has them, and after the solves), how much of the
// weight is on one leg, how far one foot is before the other, and what hips and chest are turned against the feet. One line a person.
//   clang++ -std=c++20 -O2 -I Source/SpaceGame/Public -I Source/SpaceGame/Private Tools/qa/body/stand_check.cpp -o stand_check
#include "tape.h"
#include "solve.h"
#include <algorithm>
#include <cmath>
using namespace SpaceBody;
namespace
{
	const double Deg = 57.29578;
	double Mid(std::vector<double> V) { if (V.empty()) { return 0.; } std::sort(V.begin(), V.end()); return V[V.size()/2]; }
	double YawOf(const FV& V) { return Deg*std::atan2(-V.X, V.Y); }
	double Off(double A) { while (A > 180.) { A -= 360.; } while (A < -180.) { A += 360.; } return A; }
	struct FLook { double Arm[2], Bow[2], Weight, Hip, Ahead, Wide, Toes[2], Hips, Chest, Hands; };
	FLook Look(const FPose& P)
	{
		FLook L; const FV Up{0., 0., 1.};
		const FV Trunk = (P.B[Neck1].T-P.B[Pelvis].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Up).Unit({1., 0., 0.});
		for (int S = 0; S < 2; ++S)
		{
			const FV A = (P.B[Of(Lower, S)].T-P.B[Of(Upper, S)].T).Unit(), Out = S ? Left*-1. : Left;
			L.Arm[S] = Deg*std::asin(std::clamp(A.Dot(Out), -1., 1.)); // sideways only: what makes a doll of somebody
			L.Bow[S] = Deg*std::acos(std::clamp(A.Dot((P.B[Of(Hand, S)].T-P.B[Of(Lower, S)].T).Unit()), -1., 1.));
			const FV Toe = P.B[Of(Ball, S)].T-P.B[Of(Foot, S)].T; L.Toes[S] = YawOf(Toe);
		}
		// Where the body's middle is between the two feet: 0 on the left foot, 1 on the right one.
		const FV F0 = (P.B[Of(Foot, 0)].T+P.B[Of(Ball, 0)].T)*.5, F1 = (P.B[Of(Foot, 1)].T+P.B[Of(Ball, 1)].T)*.5, Between = (F1-F0).Across(Up);
		const FV Middle = P.B[Pelvis].T*.55+P.B[Spine2].T*.45;
		const double T = std::clamp((Middle-F0).Dot(Between)/std::max(1., Between.Dot(Between)), 0., 1.); L.Weight = std::max(T, 1.-T);
		const double Feet = L.Toes[0]+.5*Off(L.Toes[1]-L.Toes[0]);
		const FV Side = (P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T); L.Hip = std::abs(Deg*std::asin(std::clamp(Side.Unit().Z, -1., 1.)));
		const FV Fore = Up.Cross(Side.Across(Up)).Unit({0., 1., 0.}); L.Hips = Off(YawOf(Fore*(Fore.Y < 0. ? -1. : 1.))-Feet); // (nobody stands with their back to the front)
		const FV Front = Up.Cross(Left); L.Chest = Off(YawOf(Front*(Front.Y < 0. ? -1. : 1.))-Feet);
		const double R = Feet/Deg; const FV Along{-std::sin(R), std::cos(R), 0.}, Across{std::cos(R), std::sin(R), 0.};
		L.Ahead = std::abs((F1-F0).Dot(Along)); L.Wide = std::abs((F1-F0).Dot(Across)); L.Hands = (P.B[Of(Hand, 0)].T-P.B[Of(Hand, 1)].T).Size();
		return L;
	}
}
int main(int N, char** A)
{
	std::printf("who     seconds  arm from the trunk, degrees: clip L R | shown L R   elbow L R   weight on one leg   hip tilt   one foot ahead cm   feet apart cm   hips, chest against feet   hands apart cm   stand\n");
	for (int K = 1; K < N; ++K)
	{
		FTape T; if (!T.Read(A[K])) { continue; }
		Resolve(T); // (SOLVE=1: with the solves as they are now, not as they were when it was filmed)
		struct FAll { std::vector<double> V[14]; double Dt = 0.; std::map<std::string, double> Clip; int Garment = 0; }; std::map<std::uint32_t, FAll> By;
		for (const FFrame& R : T.Frames)
		{
			const auto& I = R.In; if (I.bDead || I.bOther || I.bOwnEyes || I.Seated > .1 || I.Kneel > .1 || I.Speed > 8.) { continue; }
			std::vector<std::string> P(1); for (char C : T.Words[R.Label]) { if (C == '|') { P.emplace_back(); } else { P.back() += C; } }
			if (P[0] != "-" || (P.size() > 3 && P[3] != "None")) { continue; } // (no act and no gesture)
			FAll& Of1 = By[R.Who]; Of1.Dt += std::min(.1f, I.Dt); Of1.Clip[P.size() > 2 ? P[2] : ""] += I.Dt; Of1.Garment = R.Garment;
			const FLook B = Look(R.Before), L = Look(R.After);
			const double V[] = {B.Arm[0], B.Arm[1], L.Arm[0], L.Arm[1], L.Bow[0], L.Bow[1], L.Weight, L.Hip, L.Ahead, L.Wide, L.Hips, L.Chest, L.Hands};
			for (int J = 0; J < 13; ++J) { Of1.V[J].push_back(V[J]); }
		}
		double Sum[13] = {}; int Men = 0;
		for (auto& [Id, P] : By)
		{
			if (P.Dt < 4.) { continue; } double M[13]; for (int J = 0; J < 13; ++J) { M[J] = Mid(P.V[J]); Sum[J] += J == 10 || J == 11 ? std::abs(M[J]) : M[J]; } ++Men;
			std::string Most; double Best = 0.; for (auto& [C, D] : P.Clip) { if (D > Best) { Best = D; Most = C; } }
			std::printf("%-7u %5.1f   clip %4.0f %4.0f | shown %4.0f %4.0f   elbow %3.0f %3.0f   weight %3.0f%%   tilt %4.1f   ahead %4.0f   wide %4.0f   hips %4.0f chest %4.0f   hands %4.0f   %s, %s\n", Id, P.Dt, M[0], M[1], M[2], M[3], M[4], M[5], 100.*M[6], M[7], M[8], M[9], M[10], M[11], M[12], Most.c_str(), T.Words[P.Garment].c_str());
		}
		if (Men) { std::printf("all %d (mean): clip %.0f %.0f | shown %.0f %.0f   elbow %.0f %.0f   weight %.0f%%   tilt %.1f   ahead %.0f   wide %.0f   hips %.0f chest %.0f (sizes)   hands %.0f\n", Men, Sum[0]/Men, Sum[1]/Men, Sum[2]/Men, Sum[3]/Men, Sum[4]/Men, Sum[5]/Men, 100.*Sum[6]/Men, Sum[7]/Men, Sum[8]/Men, Sum[9]/Men, Sum[10]/Men, Sum[11]/Men, Sum[12]/Men); }
	}
}
