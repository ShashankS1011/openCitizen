#include "SpaceFightFall.h"
#include "SpaceFightDown.h"
#include "SpaceFightRise.h"
#include "SpaceFightFallData.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "UObject/StrongObjectPtr.h"

using SpaceBerth::FPoint;
using SpaceBerth::FPose;

FPose FSpaceFightFall::At(const double Time, const double Scale) const
{
	const double F = FMath::Clamp(Time*Rate, 0., Rows.Num()-1.001);
	const int32 I = FMath::FloorToInt32(F);
	FPose P = SpaceFightDown::Between(Rows[I], Rows[FMath::Min(I+1, Rows.Num()-1)], F-I);
	P.Pelvis = P.Pelvis*Scale;
	for (int32 L = 0; L < 2; ++L) { P.Knee[L] = P.Knee[L]*Scale; P.Ankle[L] = P.Ankle[L]*Scale; P.Elbow[L] = P.Elbow[L]*Scale; P.Wrist[L] = P.Wrist[L]*Scale; }
	return P;
}

FQuat FSpaceFightFall::HipsAt(const double Time) const
{
	if (Hips.Num() < 2) { return FQuat::Identity; }
	const double F = FMath::Clamp(Time*Rate, 0., Hips.Num()-1.001);
	const int32 I = FMath::FloorToInt32(F);
	return FQuat::Slerp(Hips[I], Hips[FMath::Min(I+1, Hips.Num()-1)], F-I).GetNormalized();
}

static bool Measure(const UAnimSequence& Clip, FSpaceFightFall& Out)
{
	const USkeleton* Skeleton = Clip.GetSkeleton();
	if (!Skeleton) { return false; }
	const FReferenceSkeleton& Rig = Skeleton->GetReferenceSkeleton();
	const auto Where = [&](const TCHAR* Bone, const double At, const bool bRest = false)
	{
		FTransform X = FTransform::Identity;
		for (int32 I = Rig.FindBoneIndex(Bone); I != INDEX_NONE; I = Rig.GetParentIndex(I))
		{
			FTransform Own = Rig.GetRefBonePose()[I];
			if (!bRest) { Clip.GetBoneTransform(Own, FSkeletonPoseBoneIndex(I), FAnimExtractContext(At, false), false); }
			X = X*Own;
		}
		return X;
	};
	for (const TCHAR* Bone : {TEXT("root"), TEXT("pelvis"), TEXT("neck_01"), TEXT("thigh_l"), TEXT("thigh_r"), TEXT("clavicle_l"), TEXT("clavicle_r"), TEXT("calf_l"), TEXT("foot_l"), TEXT("lowerarm_l"), TEXT("hand_l")})
	{
		if (Rig.FindBoneIndex(Bone) == INDEX_NONE) { return false; }
	}
	const FTransform Start = Where(TEXT("root"), 0.);
	const double Size = .01*95./FMath::Max(40., Where(TEXT("pelvis"), 0., true).GetLocation().Z);
	const auto Pt = [](const FVector& V) { return FPoint{V.X, V.Y, V.Z}; };
	Out.Clip = &Clip;
	const double Length = Clip.GetPlayLength();
	for (int32 F = 0; F/FSpaceFightFall::Rate <= Length; ++F)
	{
		const double At = F/FSpaceFightFall::Rate;
		const auto Of = [&](const TCHAR* Bone) { return Start.InverseTransformPosition(Where(Bone, At).GetLocation())*Size; };
		const FTransform Hip = Where(TEXT("pelvis"), At)*Start.Inverse();
		const FVector Pelvis = Hip.GetLocation()*Size, Crown = (Of(TEXT("neck_01"))-Pelvis).GetSafeNormal();
		const FVector Across = ((Of(TEXT("thigh_l"))-Of(TEXT("thigh_r"))).GetSafeNormal()+(Of(TEXT("clavicle_l"))-Of(TEXT("clavicle_r"))).GetSafeNormal());
		const FVector Left = FVector::VectorPlaneProject(Across, Crown).GetSafeNormal(), Ahead = Crown^Left;
		FPose P;
		P.Pelvis = Pt(Pelvis); P.Up = Pt(Crown); P.Ahead = Pt(Ahead);
		static const TCHAR* const Names[4][2] = {{TEXT("calf_l"), TEXT("calf_r")}, {TEXT("foot_l"), TEXT("foot_r")}, {TEXT("lowerarm_l"), TEXT("lowerarm_r")}, {TEXT("hand_l"), TEXT("hand_r")}};
		for (int32 L = 0; L < 2; ++L)
		{
			P.Knee[L] = Pt(Of(Names[0][L])); P.Ankle[L] = Pt(Of(Names[1][L]));
			const FVector E = Of(Names[2][L])-Pelvis, W = Of(Names[3][L])-Pelvis;
			P.Elbow[L] = {E | Left, E | Ahead, E | Crown}; P.Wrist[L] = {W | Left, W | Ahead, W | Crown};
		}
		Out.Rows.Add(P);
		Out.Hips.Add(Hip.GetRotation().GetNormalized());
	}
	if (Out.Rows.Num() < 12) { return false; }
	// They lie when the hips are down and neither hips nor shoulders go anywhere any more.
	int32 Last = Out.Rows.Num()-1;
	for (; Last > 6; --Last)
	{
		const FPose& A = Out.Rows[Last-3]; const FPose& B = Out.Rows[Last];
		if (B.Pelvis.Z > .36 || ((B.Pelvis+B.Up*.5)-(A.Pelvis+A.Up*.5)).Size() > .045 || (B.Pelvis-A.Pelvis).Size() > .03) { break; }
	}
	Out.Ends = Last/FSpaceFightFall::Rate;
	const FPose& End = Out.Rows[Last];
	Out.Lies = End.Ahead.Z > .5 ? FSpaceFightFall::ELies::Back : End.Ahead.Z < -.45 ? FSpaceFightFall::ELies::Belly : FSpaceFightFall::ELies::Side;
	const FString Name = Clip.GetName();
	Out.From = Name.Contains(TEXT("_Back_")) ? UE_DOUBLE_PI : Name.Contains(TEXT("_Left_")) ? -UE_DOUBLE_HALF_PI : Name.Contains(TEXT("_Right_")) ? UE_DOUBLE_HALF_PI : 0.;
	UE_LOG(LogTemp, Display, TEXT("[falls] %s %.2f s, lies after %.2f s: %s, hips from %.2f %.2f %.2f to %.2f %.2f %.2f, chest %.2f %.2f %.2f, head to %.2f %.2f"), *Name, Length, Out.Ends,
		Out.Lies == FSpaceFightFall::ELies::Back ? TEXT("on the back") : Out.Lies == FSpaceFightFall::ELies::Belly ? TEXT("on the belly") : TEXT("on the side"), Out.Rows[0].Pelvis.X, Out.Rows[0].Pelvis.Y, Out.Rows[0].Pelvis.Z,
		End.Pelvis.X, End.Pelvis.Y, End.Pelvis.Z, End.Ahead.X, End.Ahead.Y, End.Ahead.Z, End.Up.X, End.Up.Y);
	return End.Pelvis.Z < .45; // (one that ends on their knees is no fall)
}

/**
 * Two of them end as getting up was filmed, backwards. Whoever gets up rests on a knee and the hands for half a second; whoever has been shot does not: with it
 * they let themselves down like somebody tired. From where the shoulders begin to sink no picture lasts longer than the shoulders need for that way, at .7 m/s to begin with and 1.6 a third of a second later.
 */
static void Hurry(TArray<FPose>& Rows)
{
	const auto High = [&](const int32 I) { return Rows[I].Pelvis.Z+Rows[I].Up.Z*.5; };
	int32 From = Rows.Num()-1;
	while (From > 0 && High(From-1) > High(From)-.002) { --From; } // (back over the last stretch that only sinks)
	TArray<double> At; // when each picture comes, in pictures
	At.Add(0.);
	double Pace = 1.;
	for (int32 I = 1; I < Rows.Num(); ++I)
	{
		const double Need = I <= From ? 1. : FMath::Clamp((High(I-1)-High(I))*FSpaceFightFall::Rate/FMath::Min(1.6, .7+3.*(At.Last()-From)/FSpaceFightFall::Rate), .4, 1.);
		Pace = FMath::Lerp(Pace, Need, .5); // (not from one picture to the next)
		At.Add(At.Last()+Pace);
	}
	TArray<FPose> Out;
	for (int32 F = 0, I = 0; F <= FMath::CeilToInt32(At.Last()); ++F)
	{
		const double Then = FMath::Min(static_cast<double>(F), At.Last());
		while (I+2 < At.Num() && At[I+1] < Then) { ++I; }
		Out.Add(SpaceFightDown::Between(Rows[I], Rows[I+1], FMath::Clamp((Then-At[I])/(At[I+1]-At[I]), 0., 1.)));
	}
	Rows = MoveTemp(Out);
}

/** Every one to both sides. (Epic's own clips of it end with the hips 85 cm up and none of them could be used: these are captured falls, written out like the getting-up.) */
static void FromRows(TArray<FSpaceFightFall>& All)
{
	namespace D = SpaceFightFallData;
	struct FKind { const TCHAR* Name; const short (*Rows)[D::Wide]; int32 Count; double From; FSpaceFightFall::ELies Lies; bool bRuns = false; };
	const FKind Kinds[] = {
		{TEXT("flat on the back"), D::Flat, static_cast<int32>(UE_ARRAY_COUNT(D::Flat)), 0., FSpaceFightFall::ELies::Back},
		{TEXT("knees give, over backwards"), D::Sit, static_cast<int32>(UE_ARRAY_COUNT(D::Sit)), 0., FSpaceFightFall::ELies::Back},
		{TEXT("round and over the hip"), D::Turn, static_cast<int32>(UE_ARRAY_COUNT(D::Turn)), UE_DOUBLE_HALF_PI, FSpaceFightFall::ELies::Side},
		{TEXT("a knee, the hands, the belly"), D::Fore, static_cast<int32>(UE_ARRAY_COUNT(D::Fore)), UE_DOUBLE_PI, FSpaceFightFall::ELies::Belly},
		{TEXT("the feet gone from under them"), D::Slip, static_cast<int32>(UE_ARRAY_COUNT(D::Slip)), 0., FSpaceFightFall::ELies::Back, true},
		{TEXT("stumbles on and pitches forward"), D::Trip, static_cast<int32>(UE_ARRAY_COUNT(D::Trip)), UE_DOUBLE_PI, FSpaceFightFall::ELies::Belly, true}};
	static const bool bPriorWeight = FParse::Param(FCommandLine::Get(), TEXT("PriorFallWeight"));
	for (const FKind& Kind : Kinds)
	{
		for (const bool bOther : {false, true})
		{
			FSpaceFightFall Fall;
			Fall.Name = Kind.Name;
			Fall.From = bOther ? -Kind.From : Kind.From;
			Fall.Lies = Kind.Lies;
			Fall.bRuns = Kind.bRuns;
			const SpaceFightRise::FTake Take{Kind.Rows, Kind.Count, bOther};
			for (int32 I = 0; I < Kind.Count; ++I) { Fall.Rows.Add(SpaceFightRise::Row(Take, I, 1.)); }
			if (!bPriorWeight && (Kind.Rows == D::Fore || Kind.Rows == D::Trip)) { Hurry(Fall.Rows); }
			Fall.Ends = (Fall.Rows.Num()-1)/FSpaceFightFall::Rate;
			All.Add(MoveTemp(Fall));
		}
	}
}

const TArray<FSpaceFightFall>* FSpaceFightFall::Ready()
{
	static TArray<FSpaceFightFall> All;
	static const bool bPriorRows = FParse::Param(FCommandLine::Get(), TEXT("PriorFallRows"));
	if (!bPriorRows)
	{
		if (All.IsEmpty()) { FromRows(All); }
		return &All;
	}
	static TArray<TStrongObjectPtr<UAnimSequence>> Clips;
	static TArray<FSoftObjectPath> Paths;
	static TSharedPtr<FStreamableHandle> Coming;
	static int32 Next = 0;
	static uint64 Frame = 0;
	static bool bAsked = false;
	if (!bAsked)
	{
		bAsked = true;
		for (const TCHAR* Name : {TEXT("MH_MM_Death_Front_01"), TEXT("MH_MM_Death_Front_02"), TEXT("MH_MM_Death_Front_03"), TEXT("MH_MM_Death_Back_01"), TEXT("MH_MM_Death_Left_01"), TEXT("MH_MM_Death_Right_01")})
		{
			Paths.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/%s.%s"), Name, Name)));
		}
		Coming = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
	}
	if (Next < Paths.Num())
	{
		if (!Coming.IsValid() || !Coming->HasLoadCompleted() || Frame == GFrameCounter) { return nullptr; }
		Frame = GFrameCounter;
		if (UAnimSequence* Clip = Cast<UAnimSequence>(Paths[Next].ResolveObject()))
		{
			FSpaceFightFall Fall;
			if (Measure(*Clip, Fall)) { Clips.Emplace(Clip); All.Add(MoveTemp(Fall)); }
		}
		++Next;
		return nullptr;
	}
	return All.Num() ? &All : nullptr;
}

namespace
{
	struct FHaulClips { TStrongObjectPtr<UAnimSequence> Of[2]; TSharedPtr<FStreamableHandle> Coming; bool bAsked = false, bThere = false; };
	FHaulClips& HaulClips() { static FHaulClips All; return All; }
}

bool FSpaceFightHaul::Ready()
{
	check(IsInGameThread());
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFilmedHaul"));
	if (bPrior) { return false; }
	FHaulClips& Mine = HaulClips();
	if (Mine.bThere) { return true; }
	static const FSoftObjectPath Paths[2] = {FSoftObjectPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/MH_Haul_Lift.MH_Haul_Lift")), FSoftObjectPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/MH_Haul_Walk.MH_Haul_Walk"))};
	if (!Mine.bAsked) { Mine.bAsked = true; Mine.Coming = UAssetManager::GetStreamableManager().RequestAsyncLoad(TArray<FSoftObjectPath>{Paths[0], Paths[1]}); }
	if (!Mine.Coming.IsValid() || !Mine.Coming->HasLoadCompleted()) { return false; }
	for (int32 K = 0; K < 2; ++K) { Mine.Of[K].Reset(Cast<UAnimSequence>(Paths[K].ResolveObject())); }
	Mine.bThere = Mine.Of[0].IsValid() && Mine.Of[1].IsValid();
	UE_LOG(LogTemp, Display, TEXT("[haul] filmed: %s"), Mine.bThere ? TEXT("both clips are there") : TEXT("a clip is missing, that goes by the formula"));
	if (!Mine.bThere) { Mine.Coming.Reset(); }
	return Mine.bThere;
}

const UAnimSequence* FSpaceFightHaul::Clip(const bool bWalks) { return HaulClips().Of[bWalks ? 1 : 0].Get(); }

const UAnimSequence* FSpaceFightThrow::Clip(const int32 Kind)
{
	check(IsInGameThread());
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFilmedThrow"));
	if (bPrior || Kind == None) { return nullptr; }
	struct FOne { TStrongObjectPtr<UAnimSequence> It; TSharedPtr<FStreamableHandle> Coming; bool bAsked = false, bDone = false; };
	static FOne All[2];
	static const FSoftObjectPath Paths[2] = {FSoftObjectPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/MH_Throw_Over.MH_Throw_Over")),
		FSoftObjectPath(TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_GrenadeToss.MH_MM_Rifle_GrenadeToss"))};
	const int32 K = Kind == Over ? 0 : 1;
	FOne& One = All[K];
	if (One.bDone) { return One.It.Get(); }
	if (!One.bAsked) { One.bAsked = true; One.Coming = UAssetManager::GetStreamableManager().RequestAsyncLoad(TArray<FSoftObjectPath>{Paths[K]}); }
	if (One.Coming.IsValid() && !One.Coming->HasLoadCompleted()) { return nullptr; }
	One.It.Reset(Cast<UAnimSequence>(Paths[K].ResolveObject()));
	One.bDone = true;
	One.Coming.Reset();
	UE_LOG(LogTemp, Display, TEXT("[throw] filmed: %s %s"), *Paths[K].GetAssetName(), One.It.IsValid() ? TEXT("is there") : TEXT("is missing"));
	return One.It.Get();
}
