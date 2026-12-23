// Plays every everyday act (SpaceDailyActs.h) on a dressed body standing, walking, sitting or down on a knee, without the game, onto a
// tape like the game's own. The trunk and the arms are laid as SpaceDailyPose.inl lays them; the legs are simple.
//   sweep <outfit.skin> <out.bin> [seconds an act] [words in the act's name]
// With CHAIN=<minutes> set it plays the joins instead: people who go from one act to any other for so long, some finishing, some called away,
// some with the next begun on top of the last. The rows are named after both (what they left > what they went to).
#include <cstdlib>

#include "SpaceDailySolve.h"
#include "SpaceBodyHands.h"
#include "../../../Source/SpaceGame/Private/SpaceDailyActs.h"
#include "../../../Source/SpaceGame/Private/SpaceGroundPose.h"
#include "tape.h"

using namespace SpaceBody;
namespace D = SpaceDaily;

static D::FVec Of_(const FV& V) { return {-V.X, V.Y, V.Z}; }
static FV To_(const D::FVec& V) { return {-V.X, V.Y, V.Z}; }

static bool Under(int Bone, int Root) { for (int I = Bone; I >= 0; I = Above(I)) { if (I == Root) { return true; } } return false; }
static void Turn(FPose& P, int Bone, const FQ& Q)
{
	const FV O = P.B[Bone].T;
	for (int I = 0; I < Count; ++I) { if (Under(I, Bone)) { P.B[I] = {(Q*P.B[I].R).Unit(), O+Q.Turn(P.B[I].T-O)}; } }
}
static void Shift(FPose& P, const FV& V) { for (FX& B : P.B) { B.T += V; } }

static void Limb(FPose& P, int A, int B, int C, const FV& Goal, const FV& Pole)
{
	const double L1 = (P.B[B].T-P.B[A].T).Size(), L2 = (P.B[C].T-P.B[B].T).Size();
	const FV Raw = Goal-P.B[A].T, Dir = Raw.Unit(); const double Far = std::clamp(Raw.Size(), std::abs(L1-L2)+1.5, (L1+L2)*.992);
	const FV Bend = Pole.Across(Dir).Unit({0,1,0});
	const double Cos = std::clamp((L1*L1+Far*Far-L2*L2)/(2.*L1*Far), -1., 1.);
	const FV Mid = P.B[A].T+(Dir*Cos+Bend*std::sqrt(1.-Cos*Cos))*L1, End = P.B[A].T+Dir*Far;
	Turn(P, A, FQ::Between(P.B[B].T-P.B[A].T, Mid-P.B[A].T));
	Turn(P, B, FQ::Between(P.B[C].T-P.B[B].T, End-P.B[B].T));
}
/** Yaw about up, pitch about ahead's side, roll, shared out along the back. */
static void Share(FPose& P, double Yaw, double Pitch, double Roll, const int* Bones, const double* Shares, int N)
{
	for (int I = 0; I < N; ++I) { Turn(P, Bones[I], FQ::Of(FV{0,0,1}*(Yaw*Shares[I]))*FQ::Of(FV{1,0,0}*(Pitch*Shares[I]))*FQ::Of(FV{0,1,0}*(Roll*Shares[I]))); }
}
static const int Back[] = {Spine1, Spine2, Spine3, Spine4}, Neck[] = {Neck1, Neck2, Head};
static const double BackS[] = {.24,.30,.28,.18}, NeckS[] = {.34,.30,.36};

static void Trunk(FPose& P, const D::FTrunk& B, bool bPlanted)
{
	if (bPlanted)
	{
		const FX Feet[2] = {P.B[Of(Foot,0)], P.B[Of(Foot,1)]};
		Shift(P, {-3.1*B.Side, -13.*B.Lean-B.Back, -.7*std::abs(B.Side)-5.*B.Lean*B.Lean-B.Drop});
		Turn(P, Pelvis, FQ::Of(FV{1,0,0}*(-.30*B.Lean))*FQ::Of(FV{0,1,0}*(-.030*B.Side))*FQ::Of(FV{0,0,1}*(.25*B.Turn)));
		for (int L = 0; L < 2; ++L)
		{
			Limb(P, Of(Thigh,L), Of(Calf,L), Of(Foot,L), Feet[L].T+FV{3.*B.Foot*L, (-20.*B.Foot+9.*std::sin(3.14159*B.Foot))*L, 34.*B.Foot*L}, {(L ? -1. : 1.)*(.12+std::min(B.Drop*.012,.38)), .98, .10});
			Turn(P, Of(Foot,L), FQ::Of(FV{1,0,0}*(-1.15*B.Foot*L))*Feet[L].R*P.B[Of(Foot,L)].R.Inv());
		}
	}
	Share(P, (bPlanted ? .75 : 1.)*B.Turn, -(bPlanted ? .70 : 1.)*B.Lean, .040*B.Side, Back, BackS, 4);
	Share(P, B.Look, -B.Nod, -B.Tilt, Neck, NeckS, 3);
}

static FQ FromXY(const FV& Xin, const FV& Yin)
{
	const FV X = Xin.Unit(), Z = X.Cross(Yin).Unit(), Y = Z.Cross(X);
	const double M[3][3] = {{X.X,Y.X,Z.X},{X.Y,Y.Y,Z.Y},{X.Z,Y.Z,Z.Z}}, T = M[0][0]+M[1][1]+M[2][2];
	FQ Q;
	if (T > 0.) { const double S = std::sqrt(T+1.)*2.; Q = {(M[2][1]-M[1][2])/S, (M[0][2]-M[2][0])/S, (M[1][0]-M[0][1])/S, .25*S}; }
	else if (M[0][0] > M[1][1] && M[0][0] > M[2][2]) { const double S = std::sqrt(1.+M[0][0]-M[1][1]-M[2][2])*2.; Q = {.25*S, (M[0][1]+M[1][0])/S, (M[0][2]+M[2][0])/S, (M[2][1]-M[1][2])/S}; }
	else if (M[1][1] > M[2][2]) { const double S = std::sqrt(1.+M[1][1]-M[0][0]-M[2][2])*2.; Q = {(M[0][1]+M[1][0])/S, .25*S, (M[1][2]+M[2][1])/S, (M[0][2]-M[2][0])/S}; }
	else { const double S = std::sqrt(1.+M[2][2]-M[0][0]-M[1][1])*2.; Q = {(M[0][2]+M[2][0])/S, (M[1][2]+M[2][1])/S, .25*S, (M[1][0]-M[0][1])/S}; }
	return Q.Unit();
}

static void HandTo(FPose& P, int Side, const FV& Finger, const FV& Palm_)
{
	const double Way = Side ? 1. : -1.;
	Turn(P, Of(Hand,Side), FromXY(Finger*-Way, Palm_*Way)*P.B[Of(Hand,Side)].R.Inv());
}
static void Curl(FPose& P, int Side, const FV& Finger, const FV& Palm_, double Close)
{
	const double Base[3] = {5,7,5}, Shut[3] = {52,62,34};
	const FV Axis = Finger.Cross(Palm_).Unit();
	for (int F = 1; F < 5; ++F)
	{
		double A = 0.;
		for (int J = 0; J < 3; ++J)
		{
			const int B = Of(Thumb1+3*F+J, Side);
			A += (Base[J]+(Shut[J]*(F == 1 ? .86 : 1.)-Base[J])*Close)/57.3;
			const FV Now = J < 2 ? P.B[B+1].T-P.B[B].T : P.B[B].T-P.B[B-1].T;
			if (J < 2) { Turn(P, B, FQ::Between(Now, FQ::Of(Axis*A).Turn(Finger))); }
		}
	}
}

static FQ Rest[Count];
static D::FAxes FrameOf(const FPose& P, int Bone, const FV& At)
{
	const FQ Q = (P.B[Bone].R*Rest[Bone].Inv()).Unit();
	return {Of_(At), Of_(Q.Turn({-1,0,0})), Of_(Q.Turn({0,1,0})), Of_(Q.Turn({0,0,1}))};
}

static D::FBones Bones(const FPose& P, const D::FVec& Work, const D::FRoutine& R)
{
	D::FBones K;
	for (int S = 0; S < 2; ++S)
	{
		const double Way = S ? 1. : -1.;
		K.Shoulder[S] = Of_(P.B[Of(Upper,S)].T); K.Elbow[S] = Of_(P.B[Of(Lower,S)].T); K.Wrist[S] = Of_(P.B[Of(Hand,S)].T);
		const FQ H = P.B[Of(Hand,S)].R;
		K.Hand[S] = D::TurnOf(Of_(H.Turn({-Way,0,0})), Of_(H.Turn({0,Way,0})), S == 1);
	}
	K.Upper = (P.B[Of(Lower,1)].T-P.B[Of(Upper,1)].T).Size(); K.Fore = (P.B[Of(Hand,1)].T-P.B[Of(Lower,1)].T).Size();
	K.Chest = FrameOf(P, Spine4, (P.B[Of(Upper,0)].T+P.B[Of(Upper,1)].T)*.5);
	const FQ Look = (P.B[Head].R*Rest[Head].Inv()).Unit();
	K.Mouth = FrameOf(P, Head, P.B[Head].T+Look.Turn({0.,10.3,-1.}));
	K.Hip = FrameOf(P, Pelvis, P.B[Pelvis].T);
	K.Work.O = Work;
	for (int I = 0; I < 3; ++I) { K.Place[I] = Work+R.Place(I); }
	return K;
}

struct FOut
{
	FILE* F; std::vector<std::string> Words;
	template <typename T> void Add(const T& V) { std::fwrite(&V, sizeof(T), 1, F); }
	std::uint16_t Word(const std::string& S)
	{
		for (size_t I = 0; I < Words.size(); ++I) { if (Words[I] == S) { return std::uint16_t(I); } }
		Words.push_back(S); Add(std::uint8_t('W')); Add(std::uint16_t(Words.size()-1)); Add(std::uint8_t(S.size())); std::fwrite(S.data(), 1, S.size(), F);
		return std::uint16_t(Words.size()-1);
	}
	void Pose(const FPose& P)
	{
		for (const FX& B : P.B)
		{
			const float V[3] = {float(B.T.X), float(B.T.Y), float(B.T.Z)}; Add(V); const double S = B.R.W < 0. ? -32767. : 32767.;
			const std::int16_t Q[4] = {std::int16_t(B.R.X*S), std::int16_t(B.R.Y*S), std::int16_t(B.R.Z*S), std::int16_t(B.R.W*S)}; Add(Q);
		}
	}
};

int main(int N, char** A)
{
	FSkin Skin; if (N < 3 || !Skin.Read(A[1])) { return 2; }
	const double Long = N > 3 ? std::atof(A[3]) : 20.; const std::string Only = N > 4 ? A[4] : "";
	FPose Bind;
	for (int I = 0; I < Count; ++I)
	{
		const float* M = &Skin.Inv[I*12];
		const FV X{M[0],M[1],M[2]}, Y{M[4],M[5],M[6]}; // the inverse's rows are the bone's own axes
		Bind.B[I].R = FromXY(X, Y); const FV T{M[3],M[7],M[11]};
		Bind.B[I].T = -Bind.B[I].R.Turn(T);
		Rest[I] = Bind.B[I].R;
	}
	for (int I = 1; I < Count; ++I) { if (Skin.Inv[I*12+3] == 0.f && Skin.Inv[I*12+7] == 0.f && Skin.Inv[I*12+11] == 0.f) { Bind.B[I] = Bind.B[Above(I)]; if (I == Head) { Bind.B[I].T += FV{0.,2.,6.}; } } }
	FPose Stand = Bind;
	for (int S = 0; S < 2; ++S)
	{
		const double W = S ? -1. : 1.;
		Turn(Stand, Of(Upper,S), FQ::Between(Stand.B[Of(Lower,S)].T-Stand.B[Of(Upper,S)].T, {.20*W,-.10,-1.}));
		const FV Fore = FV{.05*W,.24,-.97}.Unit();
		Turn(Stand, Of(Lower,S), FQ::Between(Stand.B[Of(Hand,S)].T-Stand.B[Of(Lower,S)].T, Fore));
		HandTo(Stand, S, Fore, {-W,0.,0.}); Curl(Stand, S, Fore, {-W,0.,0.}, .22);
	}
	FPose Sit = Stand;
	Shift(Sit, {0.,0.,55.-Sit.B[Pelvis].T.Z});
	Share(Sit, 0., -.05, 0., Back, BackS, 4);
	for (int L = 0; L < 2; ++L) { const double W = L ? -1. : 1.; Limb(Sit, Of(Thigh,L), Of(Calf,L), Of(Foot,L), {W*13., L ? 38. : 43., 8.6}, {W*.16,.74,.66}); }
	const auto Name = [](const std::string& P) { const size_t I = P.find_last_of('/')+1; return P.substr(I, P.find_last_of('.')-I); };
	FOut Out{std::fopen(A[2], "wb"), {}};
	Out.Add(std::uint32_t(0x50544231)); Out.Add(std::uint32_t(Count)); Out.Add(std::uint32_t(sizeof(FInput))); Out.Add(int(0));
	const std::uint16_t G = Out.Word(Name(A[1])); std::uint32_t Frame = 0, Who = 0; double Time = 0.;
	const auto Show = [&](D::FRoutine& R, const int Id, const unsigned How, const std::string& From)
	{
		const D::FAct& Act = D::ActOf(D::EAct(Id));
		const bool bSeat = How == D::Seated, bKneel = How == D::Kneeling;
			FPose P = bSeat ? Sit : Stand;
			const D::FShown& Shown = R.Now();
			D::FVec Work = bSeat ? D::FVec{0.,P.B[Pelvis].T.Y+44.,74.} : D::FVec{0.,46.,100.};
			if (Act.Usual.Z > 1.) { Work = Act.Usual; }
			if (bKneel)
			{
				SpaceGroundPose::FBody S; const auto Plain = [](const FV& V) { return SpaceGroundPose::FVec{V.X,V.Y,V.Z}; };
				FQ Soles[2]; for (int L = 0; L < 2; ++L) { Soles[L] = P.B[Of(Foot,L)].R; S.Ankle[L] = Plain(P.B[Of(Foot,L)].T); S.Ball[L] = Plain(P.B[Of(Ball,L)].T); }
				const double W = Shown.Weight, Lean = Shown.Body.Lean*W;
				Turn(P, Pelvis, FQ::Of(FV{1,0,0}*(-(.24+.30*Lean)))*FQ::Of(FV{0,0,1}*(.3*Shown.Body.Turn*W)));
				for (int L = 0; L < 2; ++L) { S.Hip[L] = Plain(P.B[Of(Thigh,L)].T); } S.Thigh = (P.B[Of(Calf,0)].T-P.B[Of(Thigh,0)].T).Size(); S.Calf = (P.B[Of(Foot,0)].T-P.B[Of(Calf,0)].T).Size();
				const auto Plan = SpaceGroundPose::Kneel(S, 1., std::getenv("SPLAY") ? std::atof(std::getenv("SPLAY")) : 1.);
				Shift(P, {Plan.HipShift.X, Plan.HipShift.Y, Plan.HipShift.Z});
				for (int L = 0; L < 2; ++L)
				{
					const auto& W_ = Plan.Leg[L]; Limb(P, Of(Thigh,L), Of(Calf,L), Of(Foot,L), {W_.Ankle.X,W_.Ankle.Y,W_.Ankle.Z}, {W_.Pole.X,W_.Pole.Y,W_.Pole.Z});
					Turn(P, Of(Foot,L), FQ::Of(FV{1,0,0}*-W_.Pitch)*Soles[L]*P.B[Of(Foot,L)].R.Inv());
				}
				Share(P, .7*Shown.Body.Turn*W, -(.60+Lean), 0., Back, BackS, 4);
				Share(P, Shown.Body.Glance*W, .10-.35*Lean-Shown.Body.Nod*W, 0., Neck, NeckS, 3);
				Work = {0., P.B[Of(Calf,1)].T.Y+32., P.B[Of(Calf,1)].T.Z+6.};
			}
			else if (Id)
			{
				D::FTrunk B = D::TrunkOf(Shown.Body, Shown.Weight, bSeat || How == D::Walking);
				if (How == D::Walking) { B.Lean *= .7; B.Turn *= .5; B.Look *= .8; }
				Trunk(P, B, How == D::Standing);
			}
			FInput In; In.Dt = 1.f/30.f; In.Seated = bSeat; In.Kneel = bKneel; In.bWalking = How == D::Walking; In.Act = float(D::Ease(Shown.Weight));
			if (Id)
			{
				if (Act.R == D::EItem::Cloth && false) { Work.Z += 1.; }
				const D::FBones K = Bones(P, Work, R); const D::FSolver Sol(Shown, K);
				for (int S = 0; S < 2; ++S)
				{
					const D::FArm& Arm = Sol.Arm(S); if (Arm.bFree) { continue; }
					Limb(P, Of(Upper,S), Of(Lower,S), Of(Hand,S), To_(Arm.Wrist), To_(Arm.Elbow-(K.Shoulder[S]+Arm.Wrist)*.5).Unit());
					HandTo(P, S, To_(Arm.Hand.F), To_(Arm.Hand.P)); Curl(P, S, To_(Arm.Hand.F), To_(Arm.Hand.P), Arm.Close);
				}
				HandsOfAct(In, Shown, In.Act);
			}
			Out.Add(std::uint8_t('P')); 
			// (The words first: a record may not begin with one half written.)
			std::fseek(Out.F, -1, SEEK_CUR);
			const std::uint16_t L = Out.Word(Id ? std::string(From)+Act.Words+(How == D::Walking ? " (walking)" : "")+"||||None|" : "-|0|standing at ease|None|None|");
			Out.Add(std::uint8_t('P')); Out.Add(Frame++); Out.Add(float(Time)); Time += 1./30.; Out.Add(Who); Out.Add(G); Out.Add(L); Out.Add(In); Out.Pose(P); Out.Pose(P);
	};
	if (const char* Chain = std::getenv("CHAIN"))
	{
		std::uint32_t Dice = 77u; const auto Roll = [&]() { Dice = Dice*1664525u+1013904223u; return (Dice>>8)/16777216.; };
		const unsigned Ways[] = {D::Standing, D::Standing, D::Standing, D::Walking, D::Seated, D::Kneeling};
		const int People = 24;
		for (int I = 0; I < People; ++I)
		{
			const unsigned How = Ways[I%6]; std::vector<int> Can;
			for (int Id = 1; Id < int(D::EAct::Count); ++Id) { const D::FAct& X = D::ActOf(D::EAct(Id)); if (X.Steps && X.Postures&How && !(How == D::Walking && X.Postures&D::Standing && Roll() < .5)) { Can.push_back(Id); } }
			if (Can.empty()) { continue; }
			++Who; D::FRoutine R; int Id = Can[int(Roll()*Can.size())]; std::string Left; double Since = 0., Stays = 2.+5.*Roll(); int End = int(Roll()*3.);
			R.Begin(D::EAct(Id), Dice, false, false);
			for (double T = 0.; T < std::atof(Chain)*60./People; T += 1./30.)
			{
				Since += 1./30.; D::FNow Now; Now.bWalking = How == D::Walking; Now.bSpeaking = int(T/2.3)&1; Now.bListening = !Now.bSpeaking;
				// 0: put away, and the next one as the arms are on their way down; 1: called away; 2: the next one at once.
				Now.bStop = Since > Stays && End == 0; Now.bHurry = Since > Stays && End == 1;
				R.Advance(1./30., Now);
				if (R.Idle() || (Since > Stays && (End == 2 || (End == 0 && R.Leaving()))) || Since > Stays+9.)
				{
					Left = std::string(D::ActOf(D::EAct(Id)).Words)+(End == 0 ? " > " : End == 1 ? " >! " : " >> ");
					Id = Can[int(Roll()*Can.size())]; R.Begin(D::EAct(Id), Dice, false, Roll() < .4); Since = 0.; Stays = 1.+5.*Roll(); End = int(Roll()*3.);
				}
				Show(R, Id, How, Since < 2.2 ? Left : std::string());
			}
			Time += 1.;
		}
		std::fclose(Out.F); std::printf("%s: %u poses\n", A[2], Frame);
		return 0;
	}
	for (int Id = 0; Id < int(D::EAct::Count); ++Id)
	{
		const D::FAct& Act = D::ActOf(D::EAct(Id));
		if (Id && !Act.Steps) { continue; }
		if (!Only.empty() && std::string(Act.Words).find(Only) == std::string::npos) { continue; }
		// (Leaning, down on the heels and on an edge: played on straight legs here.)
		const unsigned Can = Act.Postures|(Act.Postures&(D::Leaning|D::Squatting|D::Perched) ? D::Standing : 0);
		for (const unsigned How : {unsigned(D::Standing), unsigned(D::Walking), unsigned(D::Seated), unsigned(D::Kneeling)})
		{
			if (Id ? !(Can&How) || (How == D::Walking && Can&D::Standing) : How != D::Standing) { continue; }
			for (unsigned Seed = 1; Seed <= 2; ++Seed)
			{
				++Who; D::FRoutine R; if (Id) { R.Begin(D::EAct(Id), Seed*131u+Id, false, false); }
				for (double T = 0.; T < Long; T += 1./30.)
				{
					D::FNow Now; Now.bWalking = How == D::Walking; Now.bSpeaking = int(T/2.3)&1; Now.bListening = !Now.bSpeaking;
					if (Id) { R.Advance(1./30., Now); if (R.Idle()) { break; } }
					Show(R, Id, How, "");
				}
				Time += 1.;
			}
		}
	}
	std::fclose(Out.F); std::printf("%s: %u poses\n", A[2], Frame);
	return 0;
}
