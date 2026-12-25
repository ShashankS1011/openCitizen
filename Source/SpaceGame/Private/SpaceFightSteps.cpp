#include "SpaceFightSteps.h"
#include "SpaceFightCost.h"
#include "SpaceAnimInstance.h"
#include "SpaceBodyTakes.h"
#include "SpaceBodyTape.h"
#include "Components/SkeletalMeshComponent.h"

using namespace SpaceBody;

/** (A name of its own, for the header.) Whether both hands are on a weapon in it. */
struct FSpaceFightTakes : FTakes
{
	bool bArms = true;
	FSpaceFightTakes(const TCHAR* InFolder, FKindOf InKindOf, bool bInArms) : FTakes(InFolder, InKindOf, true), bArms(bInArms)
	{
		// A stop is theirs from wherever they already brake, down to the last half step: how fast they are is asked for each time.
		Trim = [](FStrideTake& Take)
		{
			if (Take.Kind != EStride::Stop) { return; }
			Take.Cruise = 0.;
			const FSpot End = Take.At(Take.Ends);
			Take.Latest = 0.;
			while (Take.Latest+.05 < Take.Ends) { const FSpot Is = Take.At(Take.Latest+1./FStrideTake::Rate); if (std::hypot(End.X-Is.X, End.Y-Is.Y) < 34.) { break; } Take.Latest += 1./FStrideTake::Rate; }
		};
	}
};

namespace
{
	bool IsTurn(const FString& Name) { return Name.Contains(TEXT("_TurnLeft_")) || Name.Contains(TEXT("_TurnRight_")); }
	bool IsGait(const FString& Name, const TCHAR* End) { return Name.EndsWith(End) && (Name.Contains(TEXT("_Jog_")) || Name.Contains(TEXT("_Walk_"))); }
	/** Up on their feet, with that weapon. */
	EStride ArmedKind(const FString& Name, const TCHAR* Weapon)
	{
		return !Name.StartsWith(Weapon) || Name.Contains(TEXT("Crouch")) ? EStride::None : IsTurn(Name) ? EStride::Turn : IsGait(Name, TEXT("_Start")) ? EStride::Start : IsGait(Name, TEXT("_Stop")) ? EStride::Stop : EStride::None;
	}
	FSpaceFightTakes& ArmedTakes(bool bPistol)
	{
		static const TCHAR* const Folder = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"); // (the pistol's are in there as well)
		static FSpaceFightTakes Rifle(Folder, [](const FString& Name) { return ArmedKind(Name, TEXT("MH_MM_Rifle_")); }, true);
		static FSpaceFightTakes Pistol(Folder, [](const FString& Name) { return ArmedKind(Name, TEXT("MH_MM_Pistol_")); }, true);
		return bPistol ? Pistol : Rifle;
	}
	/** Away at a run to the side or right about. Filmed with nothing in the hands: the arms come from the weapon's own run. */
	FSpaceFightTakes& AwayTakes()
	{
		static FSpaceFightTakes Away(TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog"),
			[](const FString& Name) { return Name.Contains(TEXT("_Run_Reface_Start_F_")) || Name.Contains(TEXT("Relaxed_Run_Reface_Start_180_")) ? EStride::Away : EStride::None; }, false);
		return Away;
	}
	/** Bent low: out of a kneel, and into one. */
	FSpaceFightTakes& LowTakes(bool bPistol)
	{
		static const TCHAR* const Folder = TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle");
		static const auto Kind = [](const FString& Name, const TCHAR* Whose) { return !Name.StartsWith(Whose) ? EStride::None : IsTurn(Name) ? EStride::Turn : !Name.Contains(TEXT("_Walk_")) ? EStride::None : Name.EndsWith(TEXT("_Start")) ? EStride::Start : Name.EndsWith(TEXT("_Stop")) ? EStride::Stop : EStride::None; };
		static FSpaceFightTakes Rifle(Folder, [](const FString& Name) { return Kind(Name, TEXT("MH_MM_Rifle_Crouch_")); }, true);
		static FSpaceFightTakes Pistol(Folder, [](const FString& Name) { return Kind(Name, TEXT("MH_MM_Pistol_Crouch_")); }, true);
		return bPistol ? Pistol : Rifle;
	}
	/** Shot, from each side: a step or two with the breath gone and the back bent. (They end on their feet still: made to be let go of there.) */
	FSpaceFightTakes& HitTakes()
	{
		static FSpaceFightTakes Hits = []
		{
			FSpaceFightTakes Made(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"), [](const FString& Name) { return Name.StartsWith(TEXT("MH_MM_Death_")) ? EStride::Start : EStride::None; }, true);
			Made.Trim = [](FStrideTake& Take) { Take.Begins = Take.Latest = 0.; Take.Ends = FMath::Min(Take.Length(), .84); Take.Cruise = 0.; };
			return Made;
		}();
		return Hits;
	}
	/** With the butt of a rifle, with a pistol. */
	FSpaceFightTakes& StrikeTakes(bool bPistol)
	{
		static const auto Made = [](FTakes::FKindOf KindOf)
		{
			FSpaceFightTakes All(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/CQC"), KindOf, true);
			All.Trim = [](FStrideTake& Take) { Take.Begins = Take.Latest = 0.; Take.Ends = Take.Length(); Take.Cruise = 0.; };
			return All;
		};
		static FSpaceFightTakes Rifle = Made([](const FString& Name) { return Name == TEXT("MH_MM_Rifle_Melee") ? EStride::Start : EStride::None; });
		static FSpaceFightTakes Pistol = Made([](const FString& Name) { return Name == TEXT("MH_MM_Pistol_Melee") ? EStride::Start : EStride::None; });
		return bPistol ? Pistol : Rifle;
	}
	/** On watch. */
	FSpaceFightTakes& RestTakes(bool bPistol)
	{
		static const auto Made = [](FTakes::FKindOf KindOf)
		{
			FSpaceFightTakes All(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle"), KindOf, true);
			All.Trim = [](FStrideTake& Take) { Take.Begins = Take.Latest = 0.; Take.Ends = Take.Length(); Take.Cruise = 0.; };
			return All;
		};
		static FSpaceFightTakes Rifle = Made([](const FString& Name) { return Name.Contains(TEXT("_Rifle_IdleBreak_")) ? EStride::Turn : EStride::None; });
		static FSpaceFightTakes Pistol = Made([](const FString& Name) { return Name.Contains(TEXT("_Pistol_IdleBreak_")) ? EStride::Turn : EStride::None; });
		return bPistol ? Pistol : Rifle;
	}
	/** Walking on, to eight sides. (By the feet these are measured as a corner that never comes.) */
	FSpaceFightTakes& Walking()
	{
		static FSpaceFightTakes Walks(TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk"), [](const FString& Name)
		{
			static const TCHAR* const Ones[] = {TEXT("MH_M_Relaxed_Walk_Loop_F"), TEXT("MH_M_Relaxed_Walk_Loop_FL"), TEXT("MH_M_Relaxed_Walk_Loop_FR"), TEXT("MH_M_Relaxed_Walk_Loop_B"), TEXT("MH_M_Relaxed_Walk_Loop_BL"), TEXT("MH_M_Relaxed_Walk_Loop_BR"), TEXT("MH_M_Neutral_Walk_Loop_LL"), TEXT("MH_M_Neutral_Walk_Loop_RR")};
			for (const TCHAR* One : Ones) { if (Name == One) { return EStride::Corner; } }
			return EStride::None;
		}, false);
		return Walks;
	}
	/** From one direction to another over the ground, to the right positive. */
	double RoundTo(const FVector& From, const FVector& To, const FVector& Up) { return FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(From, To), Up), FVector::DotProduct(From, To)); }
	double Apart(double A, double B) { return FMath::Abs(Round(A-B)); }
}

bool FSpaceFightSteps::Low() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightLow")); return !bPrior && On(); }

bool FSpaceFightSteps::On() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightSteps")); return !bPrior; }

void FSpaceFightSteps::Tell(const FWho& Who, const double Off) const
{
	if (!SpaceBodyTape::On() || !Who.Pose) { return; }
	UE_LOG(LogTemp, Display, TEXT("[turns] %u %.0f degrees by %s from %.2f s, bent by %.0f, aside %.0f, tempo %.2f, frame %llu"), Who.Pose->GetOwningActor() ? Who.Pose->GetOwningActor()->GetUniqueID() : 0u, FMath::RadiansToDegrees(Off),
		*GetNameSafe(From->Clips[Stride.Take->Clip].Get()), Stride.Time, FMath::RadiansToDegrees(Stride.More), FMath::RadiansToDegrees(Stride.Skew), Stride.Quick, GFrameCounter);
}

/** For this body, and how far a take may be bent for it. */
void FSpaceFightSteps::Ready(const FWho& Who)
{
	Stride.Size = FMath::Max(.5, Who.Size);
	Stride.Bends = .96; Stride.Slants = .8; Stride.Stretch = 1.3; Stride.bAtOnce = true;
}

FSpot FSpaceFightSteps::Play(const FWho& Who, const double Bent, const double Dt)
{
	const FStride Was = Stride;
	FSpot D = Stride.Step(Dt);
	Left -= D.Turn;
	D.Turn += Bent;
	Feet.Step(Was, Stride, D, From->Swings[Stride.Take->Clip]);
	Moved = GFrameCounter; Stood = Who.At;
	auto& Shown = Who.Pose->Stepping;
	Shown.Clip = From->Clips[Stride.Take->Clip].Get();
	Shown.Time = static_cast<float>(Stride.Time);
	Shown.Phase = static_cast<float>(Stride.Phase());
	Shown.Frame = GFrameCounter;
	Shown.bArmed = true; Shown.bStrolls = false; Shown.bArms = From->bArms; Shown.bGoes = !bTurn; Shown.bPistol = bWithPistol;
	Shown.Left = bRest ? 1.f : static_cast<float>(Left); // (as if they were still turning: the arms are the clip's)
	for (int32 S = 0; S < 2; ++S) { Shown.Feet[S] = FVector(Feet.Off[S].X, Feet.Off[S].Y, Feet.Off[S].Turn); }
	return D;
}

bool FSpaceFightSteps::Turns(FVector& Facing, const FVector& Toward, const FWho& Who, const double Dt)
{
	if (!On() || !Who.Pose || Dt <= 0. || Dt > .1) { Drop(); return false; }
	const double Off = RoundTo(Facing, Toward, Who.Up);
	FSpaceFightSteps::Look(Who, Dt);
	FSpaceFightTakes& All = Low() && IsDown() ? LowTakes(Who.bPistol) : ArmedTakes(Who.bPistol);
	if (!All.Ready()) { return false; }
	// (Put elsewhere, not looked at for a moment, or by now they want to look somewhere quite different.)
	if (Stride.On() && (!bTurn || bRest || !Playing() || Who.bPistol != bWithPistol || FVector::DistSquared(Who.At, Stood) > 6.*6. || Apart(Off, Left) > .7)) { Drop(); Pause = .12; }
	Pause -= Dt;
	if (!Stride.On())
	{
		if (FMath::Abs(Off) < .62 || Pause > 0.) { return false; }
		FWanted Want;
		Want.Kind = EStride::Turn; Want.To.Turn = Off;
		Ready(Who);
		// Under fire they come round quicker, but no quicker than somebody can.
		Stride.Own = 1.08+.24*FMath::Clamp(Who.Stress, 0., 1.);
		if (!Stride.Choose(All.All, Want, 20.)) { Drop(); return false; }
		Feet.Begin(); From = &All; bWithPistol = Who.bPistol; bTurn = true; bRest = bStop = false; Left = Off; Aside = 0.;
		Tell(Who, Off);
	}
	Facing = FQuat(Who.Up, Play(Who, 0., Dt).Turn).RotateVector(Facing).GetSafeNormal();
	if (Stride.Done()) { Drop(); Pause = .1; }
	return true;
}

bool FSpaceFightSteps::SetsOff(const FVector& Facing, const FVector& Way, const FVector& Faces, const double Pace, const FWho& Who)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::SetsOff);
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightStarts"));
	Drop();
	if (bPrior || !On() || !Who.Pose || Way.IsNearlyZero() || Faces.IsNearlyZero()) { return false; }
	const bool bLow = Low() && IsDown();
	FSpaceFightTakes& Armed = bLow ? LowTakes(Who.bPistol) : ArmedTakes(Who.bPistol);
	FSpaceFightTakes& Away = AwayTakes();
	const bool bArmed = Armed.Ready(), bAway = Away.Ready();
	const double All = RoundTo(Facing, Faces, Who.Up), Off = bLow ? FMath::Clamp(All, -.85, .85) : All; // (the rest of the way round comes once they are up)
	FWanted Want;
	Want.Kind = EStride::Start; Want.To.Turn = Off; Want.Pace = bLow ? FMath::Clamp(Pace, 230., 300.) : Pace; Want.Straight = 1.e6; // (it is left early if they have less far to go than that)
	Want.bAside = true; Want.Aside = RoundTo(FQuat(Who.Up, Off).RotateVector(Facing), Way, Who.Up);
	Ready(Who);
	Stride.Own = 1.+.08*FMath::Clamp(Who.Stress, 0., 1.);
	const FSpaceFightTakes* Best = bArmed && Stride.Choose(Armed.All, Want, 24.) ? &Armed : nullptr;
	// (A good way round for a run in another direction, and nobody has filmed that with a rifle.)
	if (bAway && !bLow && FMath::Abs(Off) > .7 && FMath::Abs(Want.Aside) < .4)
	{
		FStride Other = Stride;
		if (Other.Choose(Away.All, Want, Best ? Stride.Cost : 24.)) { Stride = Other; Best = &Away; }
	}
	if (!Best) { Drop(); return false; }
	Feet.Begin(); From = Best; bWithPistol = Who.bPistol; bTurn = bStop = bRest = false; bStays = Off != All; Left = Off; Aside = Want.Aside; Moved = 0;
	Tell(Who, Off);
	return true;
}

bool FSpaceFightSteps::Rests(const FVector& Facing, const FWho& Who, const double Dt, const uint32 Taste)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightRest"));
	if (bPrior || !On() || !Who.Pose || Dt <= 0. || Dt > .1) { return false; }
	FSpaceFightTakes& All = RestTakes(Who.bPistol);
	if (!All.Ready()) { return false; }
	if (Stride.On() && (!bRest || !Playing() || Who.bPistol != bWithPistol)) { Drop(); }
	if (!Stride.On())
	{
		if ((RestIn -= Dt) > 0.) { return false; }
		Ready(Who);
		RestLast = (RestLast+1+Taste%3)%FMath::Max<uint32>(1, static_cast<uint32>(All.All.size()));
		Stride.Own = .92+.02*(Taste%8);
		Stride.Begin(All.All[RestLast], 0.);
		Feet.Begin(); From = &All; bWithPistol = Who.bPistol; bTurn = bRest = true; bStop = bStays = false; Left = Aside = 0.;
		Tell(Who, 0.);
	}
	Play(Who, 0., Dt);
	if (Stride.Done()) { Drop(); RestIn = 2.5+.7*((Taste+RestLast*3)%7); }
	return true;
}

bool FSpaceFightSteps::Buckles(const FVector& Facing, const FVector& ToFoe, const FWho& Who, const uint32 Which)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorBuckle"));
	Drop();
	FSpaceFightTakes& Hits = HitTakes();
	if (bPrior || !On() || !Who.Pose || ToFoe.IsNearlyZero() || !Hits.Ready()) { return false; }
	const double From1 = RoundTo(Facing, ToFoe, Who.Up);
	const TCHAR* const Side = FMath::Abs(From1) < .9 ? TEXT("_Front_") : FMath::Abs(From1) > 2.3 ? TEXT("_Back_") : From1 > 0. ? TEXT("_Right_") : TEXT("_Left_");
	TArray<const FStrideTake*, TInlineAllocator<4>> May;
	for (const FStrideTake& T : Hits.All) { if (GetNameSafe(Hits.Clips[T.Clip].Get()).Contains(Side)) { May.Add(&T); } }
	if (May.IsEmpty()) { return false; }
	Ready(Who);
	Stride.Own = 1.;
	Stride.Begin(*May[Which%May.Num()], 0.);
	Feet.Begin(); From = &Hits; bWithPistol = Who.bPistol; bTurn = bStays = bRest = false; bStop = true; Left = Aside = 0.; Moved = 0;
	Tell(Who, From1);
	return true;
}

bool FSpaceFightSteps::StrikeReady(const bool bPistol) { return On() && StrikeTakes(bPistol).Ready(); }

bool FSpaceFightSteps::Strikes(const FWho& Who)
{
	Drop();
	if (!Who.Pose || !StrikeReady(Who.bPistol)) { return false; }
	const FSpaceFightTakes& All = StrikeTakes(Who.bPistol);
	Ready(Who);
	Stride.Own = 1.;
	Stride.Begin(All.All[0], 0.);
	Feet.Begin(); From = &All; bWithPistol = Who.bPistol; bTurn = bStays = false; bStop = bRest = true; Left = Aside = 0.; Moved = 0; // (the arms are the clip's)
	Tell(Who, 0.);
	return true;
}

void FSpaceFightSteps::Look(const FWho& Who, const double Dt)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Look);
	const USkeletalMeshComponent* Mesh = Who.Pose ? Who.Pose->GetSkelMeshComponent() : nullptr;
	if (!Mesh || Seen == GFrameCounter) { return; }
	static const FName Names[2] = {TEXT("foot_l"), TEXT("foot_r")};
	const bool bFollows = bFollowed = Seen+1 == GFrameCounter && Dt > 0.;
	HipsCm = Mesh->GetSocketTransform(FName(TEXT("pelvis")), RTS_Component).GetLocation().Z;
	for (int32 S = 0; S < 2; ++S)
	{
		const FVector Now = Mesh->GetSocketTransform(Names[S], RTS_Component).GetLocation(), Went = bFollows ? (Now-Ankle[S])/Dt : FVector::ZeroVector;
		Stance.Foot[S][0] = Now.X; Stance.Foot[S][1] = Now.Y; Stance.Pace[S][0] = Went.X; Stance.Pace[S][1] = Went.Y;
		Ankle[S] = Now;
	}
	Seen = GFrameCounter;
}

void FSpaceFightSteps::Walks(const FVector& Facing, const FVector& Went, const FWho& Who, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightStroll"));
	const double Speed = Went.Size();
	const bool bOn = Walk >= 0 && Walked+1 == GFrameCounter;
	if (bPrior || !On() || !Who.Pose || Dt <= 0. || Dt > .1 || Speed < (bOn ? 25. : 45.) || Speed > (bOn ? 205. : 190.)) { Walk = -1; return; }
	FSpaceFightTakes& All = Walking();
	if (!All.Ready()) { Walk = -1; return; }
	Look(Who, Dt);
	const double Goes = RoundTo(Facing, Went, Who.Up), Size = FMath::Max(.5, Who.Size);
	const auto Side = [&](int32 I) { const FStrideTake& T = All.All[I]; const FSpot A = T.At(0.), B = T.At(T.Length()); return FMath::Atan2(-(B.X-A.X), B.Y-A.Y); };
	const auto Fast = [&](int32 I) { const FStrideTake& T = All.All[I]; const FSpot A = T.At(0.), B = T.At(T.Length()); return FMath::Max(40., std::hypot(B.X-A.X, B.Y-A.Y)/FMath::Max(T.Length(), .1)*Size); };
	int32 Best = 0;
	for (int32 I = 1; I < static_cast<int32>(All.All.size()); ++I) { if (Apart(Side(I), Goes) < Apart(Side(Best), Goes)) { Best = I; } }
	if (bOn && Apart(Side(Walk), Goes) < Apart(Side(Best), Goes)+.25) { Best = Walk; }
	if (Best != (bOn ? Walk : -1))
	{
		if (!bFollowed) { Walk = -1; return; }
		// In at the moment where the feet are most nearly where theirs are, and going the same way.
		const FStrideTake& T = All.All[Best];
		const double Rate = Speed/Fast(Best);
		double Least = 1.e9;
		for (size_t F = 0; F < T.Feet.size(); ++F)
		{
			double Cost = 0.;
			for (int32 S = 0; S < 2; ++S)
			{
				Cost += std::hypot(T.Feet[F].Foot[S][0]-Stance.Foot[S][0], T.Feet[F].Foot[S][1]-Stance.Foot[S][1])+.12*std::hypot(T.Feet[F].Pace[S][0]*Rate-Stance.Pace[S][0], T.Feet[F].Pace[S][1]*Rate-Stance.Pace[S][1]);
			}
			if (Cost < Least) { Least = Cost; WalkTime = F/FStrideTake::Rate; }
		}
		if (SpaceBodyTape::On() && !bOn) { UE_LOG(LogTemp, Display, TEXT("[turns] %u walks on by %s at %.0f cm/s from %.2f s, feet off by %.0f, frame %llu"), Who.Pose->GetOwningActor() ? Who.Pose->GetOwningActor()->GetUniqueID() : 0u, *GetNameSafe(All.Clips[T.Clip].Get()), Speed, WalkTime, Least, GFrameCounter); }
		Walk = Best;
	}
	else { WalkTime = FMath::Fmod(WalkTime+Dt*FMath::Min(1.4, Speed/Fast(Walk)), FMath::Max(.1, All.All[Walk].Length())); }
	Walked = GFrameCounter;
	auto& Shown = Who.Pose->Stepping;
	Shown.Clip = All.Clips[All.All[Walk].Clip].Get();
	Shown.Time = static_cast<float>(WalkTime);
	Shown.Frame = GFrameCounter;
	Shown.bArmed = Shown.bStrolls = true; Shown.bArms = Shown.bGoes = false; Shown.bPistol = Who.bPistol;
	Shown.Left = 0.f; Shown.Feet[0] = Shown.Feet[1] = FVector::ZeroVector;
}

bool FSpaceFightSteps::Stops(const FVector& Facing, const FVector& To, const FVector& Faces, const double Speed, const FWho& Who, const double Most, const bool bDown)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Stops);
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFightStops"));
	if (bPrior || !On() || !Who.Pose || Seen+1 < GFrameCounter || Faces.IsNearlyZero()) { return false; }
	if (bDown && !Low()) { return false; }
	FSpaceFightTakes& Armed = bDown ? LowTakes(Who.bPistol) : ArmedTakes(Who.bPistol);
	if (!Armed.Ready()) { return false; }
	FSpaceFightSteps Next = *this;
	Next.Ready(Who);
	const FVector Right = FVector::CrossProduct(Who.Up, Facing);
	const double Off = RoundTo(Facing, Faces, Who.Up);
	FWanted Want;
	Want.Kind = EStride::Stop; Want.To = {-FVector::DotProduct(To, Right), FVector::DotProduct(To, Facing), Off};
	Want.Speed = Speed; Want.Feet = Stance; Want.bAside = true;
	Next.Stride.Own = 1.+.1*FMath::Clamp(Who.Stress, 0., 1.);
	if (!Next.Stride.Choose(Armed.All, Want, Most)) { return false; }
	Next.Feet.Begin(); Next.From = &Armed; Next.bWithPistol = Who.bPistol; Next.bTurn = false; Next.bStop = true; Next.bStays = Next.bRest = false; Next.Left = Off; Next.Aside = 0.; Next.Moved = 0;
	*this = Next;
	Tell(Who, Off);
	return true;
}

bool FSpaceFightSteps::Goes(FVector& Facing, const FVector& Way, const FVector& Faces, const FWho& Who, const double Dt, FVector& Out)
{
	const FSpaceFightCost::FScope Cost(FSpaceFightCost::Goes);
	if (!Stride.On() || bTurn || !Who.Pose || Dt <= 0. || Dt > .1 || Who.bPistol != bWithPistol || (Moved && !Playing())) { Drop(); return false; }
	// Round people and off walls: the last of the turn goes a little further, or less far, than it was going to.
	const FVector Ends = FQuat(Who.Up, Left).RotateVector(Facing);
	const double Off = bStays ? 0. : RoundTo(Ends, Faces, Who.Up), Astray = RoundTo(FQuat(Who.Up, Aside).RotateVector(Ends), Way, Who.Up);
	if (!bStop && (FMath::Abs(Off) > .8 || FMath::Abs(Astray) > .8)) { Drop(); return false; }
	// (With the weapon on somebody they turn after them, and go on the way they were going.)
	const double Bears = FMath::Clamp((Astray-Off)*4., -1.6, 1.6)*Dt;
	if (!bStop && FMath::Abs(Stride.Skew+Bears) < .95) { Stride.Skew += Bears; Aside += Bears; }
	const FVector Ahead = Facing, Right = FVector::CrossProduct(Who.Up, Facing);
	const FSpot D = Play(Who, bStop ? 0. : FMath::Clamp(Off*4., -1.6, 1.6)*Dt, Dt);
	Out = Ahead*D.Y-Right*D.X;
	Facing = FQuat(Who.Up, D.Turn).RotateVector(Facing).GetSafeNormal();
	if (Stride.Done()) { Drop(); }
	return true;
}
