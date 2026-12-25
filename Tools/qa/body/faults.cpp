// What is wrong with a body besides arms inside it (see README.md here). Built and run by body_check.py, which ranks it all.
//   faults <tape> [bodythings.csv]     one line for each kind of fault of each act, tabs between:
//   kind, what, label, worst, limit, seconds over, longest run, time, frame, who, garment, seated, kneel, stage
// SOLVE, BEFORE in the environment: as body_check.
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <set>
#include <sstream>

#include "solve.h"
#include "SpaceBodyJoints.h"

#if __has_include("limits.inl")
static const FJointMap Maps[Joints] = {
#include "limits.inl"
};
constexpr bool bMaps = true;
#else
static const FJointMap Maps[Joints] = {};
constexpr bool bMaps = false;
#endif

struct FBad { double Worst = 0., Limit = 1., Over = 0., Longest = 0.; const FFrame* At = nullptr; };
struct FRun { double For = 0.; float Last = -9.f; };

struct FFaults
{
	const FTape& T; std::map<std::string, FBad> All; std::map<std::string, FRun> Runs;
	/** Told of every frame in which something could be wrong; how much it is, and what is too much. */
	bool bGoes = false; // (an elbow, hand, knee or foot that flies across; without it a limb only rolls in its sleeve, which is hard to see from three metres)
	std::map<std::string, std::set<std::pair<unsigned, unsigned>>> Moments; // (one person in one frame, however many joints)
	void Tell(const FFrame& F, const char* Kind, const std::string& What, double Much, double Limit)
	{
		if (Much <= Limit) { return; }
		if (!std::strcmp(Kind, "jump") || !std::strcmp(Kind, "just found") || !std::strcmp(Kind, "at the change")) { Moments[Kind].insert({F.Who, F.Frame}); if (bGoes) { Moments[std::string(Kind)+", and goes somewhere"].insert({F.Who, F.Frame}); } }
		const std::string Key = std::string(Kind)+"\t"+What+"\t"+T.Words[F.Label];
		FRun& R = Runs[std::to_string(F.Who)+Kind+What]; FBad& B = All[Key];
		const double Dt = std::min<double>(std::max(F.In.Dt, 0.f), .15);
		R.For = F.Time-R.Last < .2 ? R.For+(F.Time > R.Last ? Dt : 0.) : Dt; B.Over += Dt; R.Last = F.Time;
		B.Longest = std::max(B.Longest, R.For); B.Limit = Limit;
		if (Much > B.Worst) { B.Worst = Much; B.At = &F; }
	}
};

/** Degrees a second no joint of ours should turn at. */
static const double Fast[Joints] = {400., 900., 1100., 1000., 750., 1100., 1000., 600., 400.};

static FX WorldOf(const FInput& In) { return {FQ{In.WorldTurn[0], In.WorldTurn[1], In.WorldTurn[2], In.WorldTurn[3]}.Unit(), {In.World[0], In.World[1], In.World[2]}}; }

static int LegDiscs(const FPose& P, const FShape& Shape, int Side, FDisc* Out)
{
	int N = 0;
	for (int Up = 0; Up < 2; ++Up)
	{
		const FV A = P.B[Of(Up ? Thigh : Calf, Side)].T, B = P.B[Of(Up ? Calf : Foot, Side)].T;
		for (int K = Up ? 2 : 0; K < Stations; ++K) { const double T = (K+.5)/Stations; Out[N++] = {A+(B-A)*T, (B-A).Unit(), std::min(Shape.Leg[Side][1-Up][K].R, Up ? 9.4-2.2*T : 7.4), (B-A).Size()/Stations, 2.5, Up ? Thighs : LowerLeg, Side, T}; }
	}
	return N;
}

struct FBox { FX At; FV Half; std::string Name; };

/** cm3 of a box that are inside somebody: counted on a grid. */
static double Packed(const FBox& Box, const FX& Into, const FPose& P, const FShape& Shape, int& Where)
{
	const FX At = Into*Box.At; double In[Solids] = {}, All = 0.;
	int N[3]; const double H[3] = {Box.Half.X, Box.Half.Y, Box.Half.Z}; double Cell = 1.;
	for (int I = 0; I < 3; ++I) { N[I] = std::clamp(int(2.*H[I]/3.5+.5), 2, 24); Cell *= 2.*H[I]/N[I]; }
	const double Ball = Box.Half.Size();
	for (int S = 0; S < Solids; ++S)
	{
		if (!Shape.bHas[S] || S == Throat || (P.B[BoneOf(S)].At(Shape.Mid[S])-At.T).Size() > Ball+Shape.Round[S]) { continue; }
		for (int X = 0; X < N[0]; ++X) for (int Y = 0; Y < N[1]; ++Y) for (int Z = 0; Z < N[2]; ++Z)
		{
			if (Outside(P, Shape, S, At.At({H[0]*((2*X+1.)/N[0]-1.), H[1]*((2*Y+1.)/N[1]-1.), H[2]*((2*Z+1.)/N[2]-1.)})).Out < -1.8) { In[S] += Cell; }
		}
	}
	Where = 0; for (int S = 0; S < Solids; ++S) { All += In[S]; if (In[S] > In[Where]) { Where = S; } }
	return All;
}

/** Heels and balls lie on one steep plane that passes under the body where a capsule on such a slope stands: right on a hillside, though both feet may be over or
 * under the level of the body. (life found two of three such reports to be slopes of 29 and 39 degrees.) */
static bool OnHillside(const FPose& P)
{
	FV Q[4];
	for (int S = 0; S < 2; ++S) { Q[2*S] = P.B[Of(Foot, S)].T; Q[2*S].Z -= 8.8; Q[2*S+1] = P.B[Of(Ball, S)].T; Q[2*S+1].Z -= 2.; }
	double M[3][4] = {}; // z = X x + Y y + At, least squares
	for (const FV& V : Q) { const double R[3] = {V.X, V.Y, 1.}; for (int I = 0; I < 3; ++I) { for (int J = 0; J < 3; ++J) { M[I][J] += R[I]*R[J]; } M[I][3] += R[I]*V.Z; } }
	for (int I = 0; I < 3; ++I)
	{
		const double D = M[I][I]; if (std::abs(D) < 1.e-6) { return false; }
		for (int J = I; J < 4; ++J) { M[I][J] /= D; }
		for (int K = 0; K < 3; ++K) if (K != I) { const double F = M[K][I]; for (int J = I; J < 4; ++J) { M[K][J] -= F*M[I][J]; } }
	}
	const double X = M[0][3], Y = M[1][3], At = M[2][3], Steep = std::hypot(X, Y);
	double Off = 0.; for (const FV& V : Q) { Off = std::max(Off, std::abs(V.Z-X*V.X-Y*V.Y-At)); }
	const double Under = -34.*(std::sqrt(1.+Steep*Steep)-1.); // (a round foot of the capsule stands on the slope beside its lowest point; the hips are let down to the lower foot)
	return Steep > .21 && Steep < 1.1 && Off < 3. && At > Under-3. && At < 9.;
}

int main(int N, char** Args)
{
	FTape T; if (N < 2 || !T.Read(Args[1])) { return 2; }
	Resolve(T);
	const bool bBefore = std::getenv("BEFORE") != nullptr;
	const double Margin = std::getenv("MARGIN") ? std::atof(std::getenv("MARGIN")) : 15.;
	std::map<std::pair<unsigned, unsigned>, std::vector<FBox>> Loads; std::map<std::pair<unsigned, unsigned>, std::vector<std::pair<std::string, double>>> Hits;
	struct FAbout { FV At; bool bBack; }; std::map<std::pair<unsigned, unsigned>, FAbout> About;
	std::map<std::pair<unsigned, unsigned>, double> Aloft; // (life) what is under them, how far down
	if (N > 2)
	{
		std::ifstream File(Args[2]); std::string Line;
		while (std::getline(File, Line))
		{
			std::vector<std::string> C; std::stringstream S(Line); std::string One; while (std::getline(S, One, ',')) { C.push_back(One); }
			if (C.size() == 4 && C[0] == "A") { Aloft[{unsigned(std::stoul(C[1])), unsigned(std::stoul(C[2]))}] = std::atof(C[3].c_str()); }
			if (C.size() < 6) { continue; }
			const std::pair<unsigned, unsigned> Key{unsigned(std::stoul(C[1])), unsigned(std::stoul(C[2]))}; const auto D = [&](int I) { return std::atof(C[I].c_str()); };
			if (C[0] == "T") { Hits[Key].push_back({C[3]+" in "+C[5], D(4)}); }
			else if (C[0] == "L" && C.size() >= 14 && C[3].rfind("SM_Head", 0) != 0) { Loads[Key].push_back({{FQ{D(7), D(8), D(9), D(10)}.Unit(), {D(4), D(5), D(6)}}, {D(11), D(12), D(13)}, C[3]}); }
			else if (C[0] == "F" && C.size() >= 7) { About[Key] = {{D(3), D(4), D(5)}, C[6].rfind("back", 0) == 0}; }
		}
	}

	FFaults Out{T};
	const auto ShapeFor = [&](const FFrame& F) -> const FShape& { return ShapeNamed(T.Words[F.Garment]); };
	const auto PoseOf = [&](const FFrame& F) -> const FPose& { return bBefore ? F.Before : F.After; };

	// How long everybody's limbs are.
	std::map<unsigned, std::vector<float>> Long[8];
	const auto Limb = [&](const FPose& P, int I) { const int S = I&1, A[] = {Upper, Lower, Thigh, Calf}, B[] = {Lower, Hand, Calf, Foot}; return (P.B[Of(A[I/2], S)].T-P.B[Of(B[I/2], S)].T).Size(); };
	for (const FFrame& F : T.Frames) { for (int I = 0; I < 8; ++I) { Long[I][F.Who].push_back(float(Limb(PoseOf(F), I))); } }
	std::map<unsigned, double> Own[8]; for (int I = 0; I < 8; ++I) for (auto& [W, V] : Long[I]) { std::nth_element(V.begin(), V.begin()+V.size()/2, V.end()); Own[I][W] = V[V.size()/2]; }

	std::map<unsigned, std::vector<const FFrame*>> Around; for (const FFrame& F : T.Frames) { Around[F.Frame].push_back(&F); }
	std::map<unsigned, const FFrame*> Was; std::map<unsigned, std::vector<const FFrame*>> At;
	double Step = 1.; for (const FFrame& F : T.Frames) { if (F.In.Dt > .004f) { Step = std::min(Step, double(F.In.Dt)); } } // (one frame of the game; the clock of older tapes ran fast where people were looked at seldom)
	std::map<unsigned, std::pair<int, double>> Looked;
	struct FFro { double Rest = 0., Far = 0., Since = 0., Last = -100.; bool bOut = false; }; std::map<unsigned, FFro> Fro;
	std::map<unsigned, std::pair<FV, float>> Runs1; // where somebody under way was last seen to get anywhere, and when
	std::map<unsigned, const FFrame*> First; // as they are found when they come into sight
	std::map<unsigned, const FFrame*> Changed; size_t Next = 0; std::map<unsigned, double> ChangedAt; // the simple body gave way to this one
	std::map<unsigned, double> Spun; int Seen = 0, Held = 0, HeldArm = 0, HeldLeg = 0;
	// Which way the hips face over the ground, in degrees.
	const auto Heading = [&](const FFrame& F)
	{
		const FQ W = WorldOf(F.In).R; const FPose& P = PoseOf(F); const FV Up = W.Turn({0., 0., 1.}), E = (std::abs(Up.Z) > .9 ? FV{1., 0., 0.} : FV{0., 0., 1.}).Across(Up).Unit();
		FV L = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T; L.Z = 0.; L = W.Turn(L); return 57.29578*std::atan2(L.Dot(Up.Cross(E)), L.Dot(E));
	};
	for (const FFrame& F : T.Frames)
	{
		while (Next < T.Changes.size() && T.Changes[Next].Frame < F.Frame) { Changed[T.Changes[Next].Who] = &T.Changes[Next]; ++Next; }
		if (F.In.bDead) { continue; }
		if (const auto It = Changed.find(F.Who); It != Changed.end()) { if (F.Frame-It->second->Frame <= 8) { Was[F.Who] = It->second; ChangedAt[F.Who] = F.Time; } Changed.erase(It); }
		At[F.Frame].push_back(&F);
		const FPose& P = PoseOf(F); const FShape& Shape = ShapeFor(F); const FInput& In = F.In;
		const FFrame* Last = nullptr; if (const auto It = Was.find(F.Who); It != Was.end() && F.Frame-It->second->Frame <= 8 && In.Dt > 0.f) { Last = It->second; }
		// (How often they were looked at since they came into sight: a leap in the first pictures of somebody is a fault of how they are found, not of the act.)
		int& Looks = Looked[F.Who].first; if (double& Then = Looked[F.Who].second; F.Time-Then > .8 || Looks == 0) { Looks = 1; Then = F.Time; } else { ++Looks; Then = F.Time; }
		Out.bGoes = false;
		const auto Then1 = ChangedAt.find(F.Who); const bool bChanging = Then1 != ChangedAt.end() && F.Time-Then1->second < .4;
		if (Last)
		{
			const FPose& O = PoseOf(*Last); const double Took = std::max({double(In.Dt), (F.Frame-Last->Frame)*Step, 1./60.});
			for (int S = 0; S < 2; ++S) for (const int B : {int(Lower), int(Hand), int(Calf), int(Foot)})
			{
				const int From = B == Lower || B == Hand ? Above(Of(Collar, S)) : int(Pelvis), I = Of(static_cast<EBone>(B), S);
				Out.bGoes |= (P.B[From].Local(P.B[I].T)-O.B[From].Local(O.B[I].T)).Size() > 450.*Took;
			}
		}
		// Legs that run, and a body that stays where it is.
		{
			auto& [At1, When] = Runs1[F.Who]; const FV Here = WorldOf(In).T; const auto It = Was.find(F.Who);
			if (It == Was.end() || F.Time-It->second->Time > .5f || In.Speed < 60.f || In.bOther || In.bAir || When > F.Time || (Here-At1).Size() > 25. || When == 0.f) { At1 = Here; When = F.Time; }
			else if (F.Time-When > 1.f) { Out.Tell(F, "gets nowhere", "legs under way on one spot", F.Time-When, 1.); }
		}
		// Turned away on the spot and straight back, and that again and again: two that do not agree which way they are to face.
		// (Not of those who lie: on their side their hips face no way over the ground at all.)
		{
			FFro& R = Fro[F.Who]; const double Now = Heading(F);
			const auto It = Was.find(F.Who); const FFrame* Before1 = It != Was.end() ? It->second : nullptr;
			if (!Before1 || F.Time-Before1->Time > 1.f || (WorldOf(In).T-WorldOf(Before1->In).T).Size() > 1.5 || In.Seated > .1f || T.Words[F.Label].find("weapon_") != std::string::npos || T.Words[F.Label].rfind("laid down", 0) == 0) { const double Last1 = R.Last; R = {Now}; R.Last = Last1; }
			const double Off = std::abs(std::remainder(Now-R.Rest, 360.));
			if (Off > 60.) { if (!R.bOut) { R.bOut = true; R.Since = F.Time; R.Far = 0.; } R.Far = std::max(R.Far, Off); }
			if (R.bOut && F.Time-R.Since > 5.) { R = {Now}; }
			else if (R.bOut && Off < 15.) { if (F.Time-R.Last < 15.) { Out.Tell(F, "to and fro", "turned away and straight back again", R.Far, 60.); } R.bOut = false; R.Last = F.Time; }
		}
		// Found sitting or on their knees, and only then going down to it: a body made anew opened with a standing pose.
		if (const auto It = Was.find(F.Who); It == Was.end() || F.Time-It->second->Time > 1.f) { First[F.Who] = &F; }
		else if (const auto Found = First.find(F.Who); Found != First.end() && F.Time-Found->second->Time > .3f)
		{
			const FFrame& A = *Found->second; const std::string& Doing = T.Words[F.Label]; const bool bSits = A.In.Seated > .9f && In.Seated > .9f && Doing.find("_into") == std::string::npos && Doing.find("_out") == std::string::npos;
			if (F.Time-A.Time < 1.f && (bSits || (A.In.Kneel > .9f && In.Kneel > .9f))) { Out.Tell(A, "found standing", "their hips over the seat", PoseOf(A).B[Pelvis].T.Z-P.B[Pelvis].T.Z, 9.); }
			First.erase(Found);
		}
		Was[F.Who] = &F;
		if (Last)
		{
			// Turned about as a whole faster than anybody turns. (Somebody who is put down somewhere else has not turned.)
			const double By = std::remainder(Heading(F)-Heading(*Last), 360.), Moved = (WorldOf(F.In).T-WorldOf(Last->In).T).Size(); double& Sum = Spun[F.Who];
			Sum = std::abs(By)/std::max<double>(In.Dt, 1./60.) > 700. && Moved < 40.+2.*In.Speed*In.Dt && !In.bOther ? Sum+By : 0.;
			Out.Tell(F, "whirled", "the whole body, round", std::abs(Sum), 50.);
			// The hips somewhere else round altogether from one look to the next, lying down as well, where "whirled" does not look: turned end for end. Told one by
			// one, with whom and when. (Seen every few frames, a body may have turned on in between. Put down somewhere else, it has not.)
			{
				const FX A = WorldOf(Last->In)*PoseOf(*Last).B[Pelvis], B = WorldOf(In)*P.B[Pelvis]; const double Gone = std::max({double(In.Dt), (F.Frame-Last->Frame)*Step, 1./60.}), Q = std::abs((A.R.Inv()*B.R).Unit().W);
				if (const double Turn = 2.*57.29578*std::acos(std::min(1., Q)); Turn > std::max(60., 900.*Gone) && Gone < .15 && (A.T-B.T).Size() < 170.)
				{
					char Told[64]; std::snprintf(Told, sizeof(Told), "the hips, person %u at %.1f s", F.Who, F.Time); Out.Tell(F, "flipped", Told, Turn, 60.);
				}
			}
			// How often the speed limit of the last solve has hold of somebody (SpaceBodyPace.h): it hides a leap, and should be seen to fall.
			bool bArm = false, bLeg = false;
			for (int I = 1; I < Count; ++I)
			{
				const double Can = FPace::Most(I)*In.Dt/57.29578; if (Can <= 0.) { continue; }
				const FPose& L0 = PoseOf(*Last); const double A = ((L0.B[Above(I)].R.Inv()*L0.B[I].R).Unit().Inv()*(P.B[Above(I)].R.Inv()*P.B[I].R).Unit()).Unit().Vec().Size();
				if (A > .985*Can && A < 1.015*Can) { (I >= SideL && (I-SideL)%PerSide < Thigh ? bArm : bLeg) = true; }
			}
			++Seen; Held += bArm || bLeg; HeldArm += bArm; HeldLeg += bLeg;
		}
		for (int J = 0; J < Joints; ++J) for (int S = 0; S < (bOneOnly(J) ? 1 : 2); ++S)
		{
			const FQ Q = JointTurn(P, J, S); const std::string Name = bOneOnly(J) ? JointName(J) : std::string(S ? "right " : "left ")+JointName(J);
			if (PastEnds(Q, J) > 0.)
			{
				double Bend, Side; HingeOf(Q, Bend, Side);
				Out.Tell(F, "rolled", Name+(Bend < -8. ? " bent backwards" : std::abs(Side) > 14. ? " bent sideways" : " shut"), PastEnds(Q, J), 6.);
			}
			if (bMaps) { Out.Tell(F, "rolled", Name+" past its range", PastMap(SwingRoll(Q, Maps[J].Mean), Maps[J]), J == JWrist ? Margin+10. : Margin); }
			// (By the frames since the last look on the tape: with one missing between them, two frames of turning were counted as one.)
			if (Last) { Out.Tell(F, bChanging ? "at the change" : Looks <= 3 ? "just found" : "jump", Name, (JointTurn(PoseOf(*Last), J, S).Inv()*Q).Unit().Vec().Size()*57.29578/std::max({double(In.Dt), (F.Frame-Last->Frame)*Step, 1./60.}), Fast[J]*(J >= JHip && J <= JAnkle ? 1.27*(1.+.45*Ease(250., 400., In.Speed)) : 1.)); } // (1.27: a leg may be a quarter faster for a frame, to keep its foot out of the floor: SpaceBodyPace.h)
		}
		static const char* Limbs[8] = {"left upper arm", "right upper arm", "left forearm", "right forearm", "left thigh", "right thigh", "left calf", "right calf"};
		for (int I = 0; I < 8; ++I) { Out.Tell(F, "stretched", Limbs[I], std::abs(Limb(P, I)-Own[I][F.Who]), 1.5); }

		// What anybody sees: where elbows and knees are, against the trunk. (The limits were set on drawings: README.md.)
		for (int S = 0; S < 2; ++S)
		{
			const FSeen A = SeenOf(P, false, S), G = SeenOf(P, true, S); const std::string Whose = S ? "right " : "left ";
			// An elbow stuck out behind at the height of the shoulder, the hand hanging from it.
			const double Behind = 57.29578*std::asin(std::clamp(-A.Along.Y, 0., 1.));
			if (In.Reload < 0.f && A.Along.Z > -.42 && P.B[Of(Hand, S)].T.Z < P.B[Of(Lower, S)].T.Z-6.) { Out.Tell(F, "twisted", Whose+"elbow stuck out behind", Behind, 47.); }
			// (Which way a knee may point says something of people on their feet: lying flat, a leg drawn out to the side is as they lie.)
			if (G.Sure > .9 && (P.B[Spine5].T-P.B[Pelvis].T).Unit().Z > .45 && P.B[Pelvis].T.Z > std::min(P.B[Of(Foot, 0)].T.Z, P.B[Of(Foot, 1)].T.Z)+24.) { Out.Tell(F, "twisted", Whose+"knee bent the wrong way", std::abs(G.Turned), 140.); }
			// (Looked at, all of these are what people do, or are seen by nobody.)
			Out.Tell(F, "rolled", Whose+"arm far behind the back", Behind, 54.);
			if (A.Sure > .9) { Out.Tell(F, "rolled", Whose+"forearm turned too far", A.Turned > 0. ? A.Turned+60. : -A.Turned, 165.); }
			Out.Tell(F, "rolled", Whose+"elbow shut too far", A.Bend, 158.); Out.Tell(F, "rolled", Whose+"knee shut too far", G.Bend, 162.);
			if (In.Armed < .5f && In.Hold[S] < .5f && SeenOf(P, false, 1-S).Along.Z < .4 && T.Words[F.Label].find("|2|") == std::string::npos && T.Words[F.Label].find("|7|") == std::string::npos) { Out.Tell(F, "raised", Whose+"arm flung up", 57.29578*std::asin(std::clamp(A.Along.Z, 0., 1.)), 58.); }
		}
		// (Laid on the shoulder or thrown back, by somebody up and about: a captured man rolled his neck while he held a crate, and this check found nothing. Drinking and a yawn go back, a call lies on the shoulder.)
		if (FV Tall; !In.bOther && !In.bDead && In.Seated < .1f && In.Kneel < .1f && In.Armed < .1f && In.Cover < .1f)
		{
			const double Is = FNeck::TurnOf(P, Tall); const FV L = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(L), Ahead = Front*std::cos(Is)-L*std::sin(Is), Up = P.B[Head].R.Turn({1., 0., 0.});
			const std::string& Act = T.Words[F.Label]; const bool bBack = Act.find("drink") != std::string::npos || Act.find("cup") != std::string::npos || Act.find("yawn") != std::string::npos, bAside = Act.find("call") != std::string::npos || Act.find("easing") != std::string::npos;
			if (!bBack) { Out.Tell(F, "head", "thrown back", -57.29578*std::atan2(Up.Dot(Ahead), Up.Dot(Tall)), 24.); }
			// (By little and little: against upright this time, for a trunk that leans back takes the head along. A second of it is a look; more, with nothing up there, is
			// somebody who stares at the sky in the lane. Those who watch a ship, stretch or feel the rain are told apart by what they do.)
			const FV Flat = FV{Ahead.X, Ahead.Y, 0.}.Unit({0., 1., 0.}); const double High = -57.29578*std::atan2(Up.Dot(Flat), Up.Z);
			const bool bSky = Act.find("over the eyes") != std::string::npos || Act.find("stretch") != std::string::npos || Act.find("rain") != std::string::npos || Act.find("flask") != std::string::npos;
			FRun& Holds = Out.Runs[std::to_string(F.Who)+"up"]; const double Dt = std::min<double>(std::max(F.In.Dt, 0.f), .15);
			if (High > 12.5) { Holds.For = F.Time-Holds.Last < .2 ? Holds.For+Dt : Dt; Holds.Last = F.Time; if (Holds.For > 1.6 && !bBack && !bSky && !bAside) { Out.Tell(F, "head", "held back, at nothing", High, 12.5); } }
			if (!bAside) { Out.Tell(F, "head", "laid on the shoulder", 57.29578*std::abs(std::atan2(Up.Dot(Tall.Cross(Ahead)), Up.Dot(Tall))), 22.); }
		}
		if (FV Tall; !In.bOther) { Out.Tell(F, "twisted", "head turned past the shoulder", 57.29578*std::abs(FNeck::TurnOf(P, Tall)), 80.); Out.Tell(F, "twisted", "head bent too far on the neck", 57.29578*std::acos(std::clamp(P.B[Head].R.Turn({1., 0., 0.}).Dot(Tall), -1., 1.)), 75.); }
		// On one knee and yet under way: a clip that goes down for a turn, on somebody who runs on.
		if (!In.bOther && !In.bAir && !In.bDead && In.Speed > 200.f && In.Seated < .1f && In.Cover < .05f) { Out.Tell(F, "skates", "along on one knee", std::min(P.B[Of(Calf, 0)].T.Z, P.B[Of(Calf, 1)].T.Z) < 19. ? In.Speed : 0., 200.); }
		if (!In.bOther && !In.bAir && !In.bDead && In.Seated < .1f)
		{
			// A foot that points backwards: the body went round without it. (Not one that hangs with the toes straight down.)
			const FV Hip = P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T, Front = FV{-Hip.Y, Hip.X, 0.}.Unit();
			for (int S = 0; S < 2; ++S)
			{
				FV Toe = P.B[Of(Ball, S)].T-P.B[Of(Foot, S)].T; if (std::abs(Toe.Z) > .75*Toe.Size()) { continue; } Toe.Z = 0.;
				// (Nor one swung up behind them, sole to the sky, on the run or as they set off.)
				if (In.Speed > 40.f && P.B[Of(Foot, S)].T.Z > P.B[Of(Foot, 1-S)].T.Z+(In.Speed > 200.f ? 14. : 9.)) { continue; }
				Out.Tell(F, "twisted", S ? "right foot turned backwards" : "left foot turned backwards", 57.29578*std::acos(std::clamp(Toe.Unit().Dot(Front), -1., 1.)), T.Words[F.Label].find("_Turn_") != std::string::npos ? 135. : 100.); // (as captured they come round on the ball of the foot)
			}
		}
		// The rifle has gone to rest and the hand that was under its barrel is still out there, round nothing.
		if (In.Armed > .5f && In.Aim < .1f && In.Reload < 0.f && In.Seated < .1f && In.Cover < .05f && In.Hold[0] < .1f && !In.bOther && !In.bAir && !In.bDead)
		{
			const FX Gun = P.B[Of(Hand, 1)]*FX{FQ{In.Gun[0], In.Gun[1], In.Gun[2], In.Gun[3]}, {In.Gun[4], In.Gun[5], In.Gun[6]}};
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
			const FV Out0 = P.B[Of(Hand, 0)].T-P.B[Of(Upper, 0)].T, Line = Gun.R.Turn({1., 0., 0.}), From = P.B[Of(Hand, 0)].T-Gun.T;
			const double Off = (From-Line*std::clamp(From.Dot(Line), -25., 65.)).Size();
			Out.Tell(F, "raised", "free hand held out, round nothing", Out0.Dot(Front) > 34. && Out0.Dot(Tall) > -24. ? Off : 0., 18.);
		}
		// Sitting back with the arm out straight to what it holds on the table, for good: they would come up to it.
		if (In.Armed < .5f && In.Speed < 10.f && In.Kneel < .1f && !In.bOther && !In.bAir && !In.bDead)
		{
			const FV Left = (P.B[Of(Thigh, 0)].T-P.B[Of(Thigh, 1)].T).Across({0., 0., 1.}).Unit({1., 0., 0.}), Front = FV{0., 0., 1.}.Cross(Left);
			const double Sits = .5*std::abs((P.B[Of(Calf, 0)].T-P.B[Of(Thigh, 0)].T).Unit().Dot(Front)+(P.B[Of(Calf, 1)].T-P.B[Of(Thigh, 1)].T).Unit().Dot(Front));
			for (int S = 0; S < 2 && Sits > .55; ++S)
			{
				const FV U = P.B[Of(Upper, S)].T, H = P.B[Of(Hand, S)].T; if (In.Hold[S] < .8f || (H-U).Dot(Front) < 20.) { continue; }
				Out.Tell(F, "held off", S ? "right arm out straight from the seat" : "left arm out straight from the seat", 100.*(H-U).Size()/((P.B[Of(Lower, S)].T-U).Size()+(H-P.B[Of(Lower, S)].T).Size()), 96.);
			}
		}
		if (In.Armed > .5f && In.Aim > .6f && In.Reload < 0.f)
		{
			// Taking aim, and the barrel at the sky or behind them.
			const FV Barrel = (P.B[Of(Hand, 1)].R*FQ{In.Gun[0], In.Gun[1], In.Gun[2], In.Gun[3]}).Unit().Turn({1., 0., 0.});
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Front = Tall.Cross(Left);
			Out.Tell(F, "rolled", "weapon aims at the sky or the ground", 57.29578*std::abs(std::asin(std::clamp(Barrel.Z, -1., 1.))), 50.);
			if (std::abs(Barrel.Z) < .8) { Out.Tell(F, "rolled", "weapon aims past what the chest faces", 57.29578*std::abs(std::atan2(Barrel.Dot(Left), Barrel.Dot(Front))), 95.); }
		}

		// An elbow over the shoulder when nothing they do asks for it.
		const std::string& L = T.Words[F.Label];
		if (L.rfind("-|0|", 0) == 0 && In.Aim < .1f && In.Cover < .1f && !In.bOther && !In.bAir && In.Reload < 0.f)
		{
			for (int S = 0; S < 2; ++S) { if (In.Hold[S] < .1f && In.OnBody[S] < .1f) { Out.Tell(F, "raised", S ? "right elbow over the shoulder" : "left elbow over the shoulder", P.B[Of(Lower, S)].T.Z-P.B[Of(Upper, S)].T.Z, 6.); } }
		}

		// Legs in their own trunk, and a shin or foot in the other thigh.
		FDisc D[2*Stations];
		for (int S = 0; S < 2; ++S)
		{
			const int M = LegDiscs(P, Shape, S, D); double V[2][Solids] = {};
			for (int I = 0; I < M; ++I) for (int K : {int(Hips), int(Belly), int(Ribs), int(Chest), int(S ? ThighL : ThighR)})
			{
				const bool bThigh = D[I].Part == Thighs; if (!Shape.bHas[K] || (bThigh && (K == Hips || K >= ThighL))) { continue; }
				FDisc E = D[I]; if (bThigh) { E.Give = 5.; } // (sitting low, a thigh lies on the belly)
				V[bThigh][K] += Sunk(E, Outside(P, Shape, K, E.At));
			}
			for (int B = 0; B < 2; ++B) for (int K = 0; K < Solids; ++K) { Out.Tell(F, "clip", std::string(S ? "right " : "left ")+(B ? "thigh" : "calf")+" in "+SolidName(K), V[B][K], B ? 900. : 500.); }
		}

		const std::pair<unsigned, unsigned> Key{F.Frame, F.Who};
		if (const auto It = Hits.find(Key); It != Hits.end()) { for (const auto& [What, Deep] : It->second) { Out.Tell(F, "through", What, Deep, 4.); } }
		if (const auto It = Aloft.find(Key); It != Aloft.end() && !In.bAir && !In.bOther) { Out.Tell(F, "in the air", "feet over the ground", It->second, 25.); Out.Tell(F, "off the floor", "feet sunk into the ground", -It->second, 8.); }
		// Standing or kneeling with both feet off the level they are set down on: they are drawn up out of ground they have sunk into, or stand over it.
		if (!In.bAir && !In.bOther && !In.bDead && In.Seated < .1f && In.Speed < 10.f && !In.bWalking && !OnHillside(P))
		{
			const double A = P.B[Of(Ball, 0)].T.Z-2., B = P.B[Of(Ball, 1)].T.Z-2.; // (a ball of the foot at rest is 2 cm up, in its sole)
			Out.Tell(F, "off the floor", "both feet over their floor", std::min(A, B), 8.); Out.Tell(F, "off the floor", "both feet under their floor", -std::max(A, B), 8.);
			if (std::max(A, B) >= -8.) { Out.Tell(F, "off the floor", "one foot under their floor", -std::min(A, B), 10.); }
		}
		if (const auto It = Loads.find(Key); It != Loads.end()) { for (const FBox& Box : It->second) { int K; const double V = Packed(Box, {}, P, Shape, K); Out.Tell(F, "load", Box.Name+" in "+SolidName(K), V, 1200.); } }
		if (const auto It = About.find(Key); It != About.end())
		{
			const FV Tall = (P.B[Neck1].T-P.B[Spine2].T).Unit(), Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Ahead = FV{-Left.Y, Left.X, 0.}.Unit({0., 1., 0.})*(It->second.bBack ? -1. : 1.);
			FV A = Ahead, To = It->second.At-P.B[Pelvis].T; A.Z = To.Z = 0.; // (from the hips, and by the line of the shoulders: whoever bends over a thing has the chest above it, facing the floor)
			// (Of three who talk, whoever is in the middle has one of them behind: right, as long as they face another. People further off are not on the tape in every frame.)
			const auto Somebody = [&](auto&& Is) { for (int D = -12; D <= 12; ++D) { const auto Row = Around.find(F.Frame+D); if (Row == Around.end()) { continue; } for (const FFrame* B : Row->second) { if (B->Who == F.Who) { continue; } FV Off = WorldOf(In).Local(WorldOf(B->In).T)-P.B[Pelvis].T; Off.Z = 0.; if (Is(Off)) { return true; } } } return false; };
			const bool bThird = !It->second.bBack && A.Unit().Dot(To.Unit()) < .8 && Somebody([&](const FV& O) { return (O-To).Size() < 45.; }) && Somebody([&](const FV& O) { return (O-To).Size() > 60. && O.Size() < 200. && O.Unit().Dot(A.Unit()) > .7; });
			if (To.Size() > 25. && !bThird) { Out.Tell(F, "turned away", It->second.bBack ? "their back" : "their chest", 57.29578*std::acos(std::clamp(A.Unit().Dot(To.Unit()), -1., 1.)), 35.); }
		}
	}

	// One person in another, and what one carries in another.
	for (const auto& [Frame, Them] : At)
	{
		for (size_t I = 0; I < Them.size(); ++I) for (size_t K = 0; K < Them.size(); ++K)
		{
			if (I == K) { continue; }
			const FFrame& A = *Them[I]; const FFrame& B = *Them[K];
			const FX Wa = WorldOf(A.In), Wb = WorldOf(B.In), Into{(Wb.R.Inv()*Wa.R).Unit(), Wb.Local(Wa.T)};
			if (Into.T.Size() > 190.) { continue; }
			const FPose& Pa = PoseOf(A); const FPose& Pb = PoseOf(B); const FShape& Sa = ShapeFor(A); const FShape& Sb = ShapeFor(B);
			FDisc D[MostDiscs+2*Stations]; double Arm = 0., Leg = 0.;
			for (int S = 0; S < 2; ++S)
			{
				int M = DiscsOf(Pa, Sa, S, D); M += LegDiscs(Pa, Sa, S, D+M);
				for (int Q = 0; Q < M; ++Q)
				{
					if (D[Q].Part == Palm || D[Q].Part == Fingers) { continue; }
					FDisc E = D[Q]; E.At = Into.At(E.At); E.Axis = Into.R.Turn(E.Axis); double Most = 0.;
					for (int V = 0; V < Solids; ++V) { if (Sb.bHas[V] && (Pb.B[BoneOf(V)].At(Sb.Mid[V])-E.At).Size() < Sb.Round[V]+E.R) { Most = std::max(Most, Sunk(E, Outside(Pb, Sb, V, E.At))); } }
					(E.Part == UpperArm || E.Part == Forearm ? Arm : Leg) += Most;
				}
			}
			Out.Tell(A, "person", "an arm in somebody else", Arm, 400.); Out.Tell(A, "person", "a leg in somebody else", Leg, 500.);
			if (I < K)
			{
				double Deep = 0.; for (int Bone : {int(Pelvis), int(Spine2), int(Spine4), int(Head)}) for (int V : {int(Hips), int(Belly), int(Ribs), int(Chest), int(Skull)}) { if (Sb.bHas[V]) { Deep = std::max(Deep, -Outside(Pb, Sb, V, Into.At(Pa.B[Bone].T)).Out); } }
				Out.Tell(A, "person", "their trunk in somebody else's", Deep, .5);
			}
			if (const auto It = Loads.find({Frame, A.Who}); It != Loads.end()) { for (const FBox& Box : It->second) { int V; Out.Tell(A, "load", Box.Name+" in somebody else", Packed(Box, Into, Pb, Sb, V), 1200.); } }
		}
	}
	double Minutes = 0.; { std::map<unsigned, unsigned> Then; for (const FFrame& F : T.Frames) { const unsigned W = Then.count(F.Who) ? F.Frame-Then[F.Who] : 1; Minutes += std::min(W, 8u)*Step/60.; Then[F.Who] = F.Frame; } }
	if (std::getenv("LEAPS")) { for (const auto& [K, All] : Out.Moments) { for (const auto& [W, N] : All) { std::fprintf(stderr, "%s %u:%u\n", K.c_str(), N, W); } } }
	std::printf("#leaps\t%d\t%d\t%d\t%.4f\t%d\t%d\n", T.Stage, int(Out.Moments["jump"].size()), int(Out.Moments["just found"].size()), Minutes, int(Out.Moments["jump, and goes somewhere"].size()), int(Out.Moments["just found, and goes somewhere"].size()));
	std::printf("#held\t%s\t%d\t%d\t%d\t%d\n", std::to_string(T.Stage).c_str(), Seen, Held, HeldArm, HeldLeg);
	for (const auto& [Key, B] : Out.All)
	{
		const FFrame& F = *B.At;
		std::printf("%s\t%.1f\t%.1f\t%.3f\t%.3f\t%.3f\t%u\t%u\t%s\t%.2f\t%.2f\t%d\n", Key.c_str(), B.Worst, B.Limit, B.Over, B.Longest, F.Time, F.Frame, F.Who, T.Words[F.Garment].c_str(), F.In.Seated, F.In.Kneel, T.Stage);
	}
	return 0;
}
