#include "SpaceBodyWaits.h"
#include "SpaceDailyPose.h"

#include "Animation/AnimCurveTypes.h"
#include "Animation/AnimSequence.h"
#include "Misc/CommandLine.h"
#include "Misc/MemStack.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	struct FWait { const TCHAR* Name; float Enter[3]; int32 Ring; int32 For = 0; }; // for: 0 those by themselves, whom it lets look about and turn; 1 anybody; 2 those in company, who stay turned to it
	const FWait Waits[SpaceWaits::Count] = {
		// (The second eight are the first in a mirror. On one leg for a good while, one shift of weight, then on the other: calmrings.py.)
		{TEXT("MH_Wait_01"), {18.67f, 15.23f, 1.17f}, 0, 1},
		{TEXT("MH_Wait_02"), {9.67f, 21.2f, 17.83f}, 1, 1},
		{TEXT("MH_Wait_03"), {0.27f, 10.83f, 13.4f}, 2, 1},
		{TEXT("MH_Wait_04"), {13.23f, 10.7f, 8.13f}, 3, 1},
		{TEXT("MH_Wait_05"), {15.97f, 21.67f, 12.27f}, 4, 1},
		{TEXT("MH_Wait_06"), {27.8f, 5.77f, 22.1f}, 5, 1},
		{TEXT("MH_Wait_07"), {33.63f, 10.6f, 16.73f}, 6, 1},
		{TEXT("MH_Wait_08"), {2.47f, 5.9f, 34.93f}, 7, 1},
		{TEXT("MH_Wait_09"), {17.87f, 15.23f, 0.23f}, 0, 1},
		{TEXT("MH_Wait_10"), {9.67f, 17.83f, 21.2f}, 1, 1},
		{TEXT("MH_Wait_11"), {1.03f, 10.8f, 13.37f}, 2, 1},
		{TEXT("MH_Wait_12"), {13.23f, 10.7f, 8.17f}, 3, 1},
		{TEXT("MH_Wait_13"), {15.97f, 21.7f, 12.3f}, 4, 1},
		{TEXT("MH_Wait_14"), {27.63f, 5.77f, 22.1f}, 5, 1},
		{TEXT("MH_Wait_15"), {10.6f, 16.73f, 13.2f}, 6, 1},
		{TEXT("MH_Wait_16"), {2.47f, 5.93f, 34.93f}, 7, 1},
		{TEXT("MH_Own_Idle"), {0.f, 15.f, 30.f}, 8, 1},
		// (Somebody listening to a neighbour, twice round.)
		{TEXT("MH_Talk_1a"), {10.33f, 6.77f, 4.03f}, 9, 2},
		{TEXT("MH_Talk_1a_L"), {10.33f, 6.8f, 4.03f}, 9, 2},
		{TEXT("MH_Talk_2a"), {5.27f, 2.33f, 5.27f}, 10, 2},
		{TEXT("MH_Talk_2a_L"), {0.73f, 3.7f, 0.73f}, 10, 2},
		{TEXT("MH_Talk_3a"), {0.2f, 3.7f, 0.2f}, 11, 2},
		{TEXT("MH_Talk_3a_L"), {0.23f, 3.7f, 0.23f}, 11, 2}};
	TStrongObjectPtr<UAnimSequence> Clips[SpaceWaits::Count];

	/** The face as numbers, thirty times a second: read once, on the game thread; the faces take from it wherever they are worked out. */
	struct FTable { TArray<FName> Names, Others; TArray<uint8> Looks; TArray<float> Keys; int32 Frames = 0; } Faces;
	constexpr float FaceRate = 30.f;

	void ReadFace()
	{
		const TCHAR* Path = TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/MH_Own_Idle_Face.MH_Own_Idle_Face");
		const UAnimSequence* Clip = LoadObject<UAnimSequence>(nullptr, Path);
		if (!Clip) { UE_LOG(LogTemp, Warning, TEXT("[waits] the face is missing")); return; }
		const int32 Frames = FMath::FloorToInt32(Clip->GetPlayLength()*FaceRate);
		TMap<FName, int32> Of; TArray<TArray<float>> Rows;
		for (int32 F = 0; F < Frames; ++F)
		{
			FMemMark Mark(FMemStack::Get());
			FBlendedCurve Now;
			Clip->EvaluateCurveData(Now, FAnimExtractContext(static_cast<double>(F/FaceRate)));
			Now.ForEachElement([&](const UE::Anim::FCurveElement& Each)
			{
				if (!Each.Name.ToString().StartsWith(TEXT("CTRL_expressions_"))) { return; }
				const int32* Has = Of.Find(Each.Name);
				if (!Has) { Has = &Of.Add(Each.Name, Rows.Num()); Rows.AddDefaulted_GetRef().Init(0.f, Frames); }
				Rows[*Has][F] = Each.Value;
			});
		}
		for (const TPair<FName, int32>& Each : Of)
		{
			const TArray<float>& Row = Rows[Each.Value];
			if (FMath::Max(Row) < .004f) { continue; }
			const FString Name = Each.Key.ToString();
			// (Its partner on the other side: CTRL_expressions_eyeBlinkL and R, and "UL" for the upper left. Those that look aside change their way as well.)
			FString Other = Name;
			if (Name.EndsWith(TEXT("L"))) { Other[Other.Len()-1] = TEXT('R'); } else if (Name.EndsWith(TEXT("R"))) { Other[Other.Len()-1] = TEXT('L'); }
			else if (Name.EndsWith(TEXT("Left"))) { Other = Name.LeftChop(4)+TEXT("Right"); } else if (Name.EndsWith(TEXT("Right"))) { Other = Name.LeftChop(5)+TEXT("Left"); }
			if (Name.Contains(TEXT("LookLeft"))) { Other.ReplaceInline(TEXT("LookLeft"), TEXT("LookRight")); } else if (Name.Contains(TEXT("LookRight"))) { Other.ReplaceInline(TEXT("LookRight"), TEXT("LookLeft")); }
			Faces.Names.Add(Each.Key); Faces.Others.Add(FName(*Other)); Faces.Looks.Add(Name.Contains(TEXT("eyeLook")) || Name.Contains(TEXT("eyeParallel")) || Name.Contains(TEXT("eyePupil")) || Name.Contains(TEXT("eyeBlink")) || Name.Contains(TEXT("eyeLidPress")));
			Faces.Keys.Append(Row);
		}
		Faces.Frames = Faces.Names.Num() ? Frames : 0;
		UE_LOG(LogTemp, Display, TEXT("[waits] the face: %.1f s, %d curves that do something of %d"), Clip->GetPlayLength(), Faces.Names.Num(), Of.Num());
	}

	/** Clips are loaded once, by whoever asks first on the game thread. */
	bool Ready()
	{
		static bool bTried = false, bAny = false;
		if (bTried || !IsInGameThread()) { return bAny; }
		bTried = true;
		if (!FParse::Param(FCommandLine::Get(), TEXT("CaptureActs")) || FParse::Param(FCommandLine::Get(), TEXT("PriorCapturedWaits"))) { return false; }
		int32 Has = 0;
		for (int32 I = 0; I < SpaceWaits::Count; ++I)
		{
			Clips[I].Reset(LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/%s.%s"), Waits[I].Name, Waits[I].Name)));
			if (Clips[I]) { ++Has; } else { UE_LOG(LogTemp, Warning, TEXT("[waits] %s is missing"), Waits[I].Name); }
		}
		if (!FParse::Param(FCommandLine::Get(), TEXT("PriorOwnFace"))) { ReadFace(); }
		UE_LOG(LogTemp, Display, TEXT("[waits] %d of %d captured stands are in the game"), Has, SpaceWaits::Count);
		return bAny = Has > 0;
	}

	struct FAt { int32 Ring; FVector Place; double When; };
	TMap<uint32, FAt> Standing;
	uint32 Mixed(uint32 Key) { Key *= 0x9e3779b1u; Key = (Key^(Key>>15))*0x85ebca6bu; return Key^(Key>>13); }
}

bool SpaceWaits::On() { return Ready(); }

int32 SpaceWaits::Choose(const uint32 Id, const uint32 Seed, const FVector& AtCm, const double Now, const int32 Last, const bool bCompany)
{
	check(IsInGameThread());
	if (!Ready()) { return INDEX_NONE; }
	static const int32 Only = [] { int32 N = INDEX_NONE; FParse::Value(FCommandLine::Get(), TEXT("OnlyWait="), N); return N; }();
	if (Only >= 0 && Only < Count && Clips[Only]) { return Only; }
	// (-StandRow: one after another, each their own and always the same.)
	static const bool bRow = FParse::Param(FCommandLine::Get(), TEXT("StandRow"));
	static TMap<uint32, int32> InRow;
	if (bRow) { const int32 Next = InRow.Num(), Mine = InRow.FindOrAdd(Id, Next)%8; if (Clips[Mine]) { return Mine; } }
	uint32 Near = 0;
	for (auto It = Standing.CreateIterator(); It; ++It)
	{
		if (FMath::Abs(Now-It.Value().When) > 2.) { It.RemoveCurrent(); continue; }
		if (It.Key() != Id && FVector::Dist(It.Value().Place, AtCm) < 1200.) { Near |= 1u<<It.Value().Ring; }
	}
	// (From their own seed on; a neighbour's one only if all are taken.)
	const uint32 From = Mixed(Seed+static_cast<uint32>(Last+2)*7919u);
	int32 Best = INDEX_NONE;
	for (int32 Pass = 0; Pass < 2 && Best < 0; ++Pass)
	{
		for (int32 I = 0; I < Count; ++I)
		{
			const int32 One = static_cast<int32>((From+static_cast<uint32>(I)*5u)%static_cast<uint32>(Count));
			if (Clips[One] && One != Last && Fits(One, bCompany) && (Pass || !((Near>>Waits[One].Ring)&1u))) { Best = One; break; }
		}
	}
	if (Best >= 0) { Here(Id, Best, AtCm, Now); }
	return Best;
}

void SpaceWaits::Here(const uint32 Id, const int32 Wait, const FVector& AtCm, const double Now)
{
	check(IsInGameThread());
	if (Wait >= 0 && Wait < Count) { Standing.Add(Id, {Waits[Wait].Ring, AtCm, Now}); }
}

bool SpaceWaits::Fits(const int32 Wait, const bool bCompany) { return Wait >= 0 && Wait < Count && (Waits[Wait].For == 1 || (Waits[Wait].For == 2) == bCompany); }
bool SpaceWaits::Under(const FSpaceDailyPose& Does, const bool bTalks)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorWaitUnder"));
	using namespace SpaceDaily;
	const FShown& Now = Does.Shown;
	// (Whoever talks with nothing to do: their hands are laid over the body as they speak, whatever it stands like. It went back to the plain stand for as long as anybody said anything.)
	static const bool bPriorTalks = FParse::Param(FCommandLine::Get(), TEXT("PriorTalkUnder"));
	if (Now.Act == EAct::None && !bPrior && !bPriorTalks) { return bTalks && Does.bUpright && !Does.bUpOrDown && !Does.bWork && !Does.bBusy && !Does.Carry.On(); }
	if (bPrior || Now.Act == EAct::None || !Does.bUpright || Does.bUpOrDown || Does.bWork || Does.Carry.On() || Now.Clip.Share > .001) { return false; }
	const FAct& Plan = ActOf(Now.Act);
	// (While it stands beside their foot they wait like anybody else; not on the way down to it or up.)
	static const bool bPriorBags = FParse::Param(FCommandLine::Get(), TEXT("PriorBagWaits"));
	if (!bPriorBags && (Now.Act == EAct::RestBag || Now.Act == EAct::RestToolbox))
	{
		return Now.Body.Stoop < .08 && Now.Hand[0].To.In != EFrame::Rest && Now.Hand[1].To.In != EFrame::Rest;
	}
	if (!(Plan.Postures&SpaceDaily::Standing) || Now.Placed[0] != EItem::None || Now.Placed[1] != EItem::None || Now.Placed[2] != EItem::None) { return false; }
	for (int I = 0; I < Plan.Count; ++I)
	{
		for (const FHand* Hand : {&Plan.Steps[I].L, &Plan.Steps[I].R}) { if (Hand->In == EFrame::Work || Hand->In == EFrame::Rest || Hand->In == EFrame::Second) { return false; } }
	}
	return true;
}
bool SpaceWaits::Plain(const int32 Wait, const float At) { if (Wait < 0 || Wait >= Count) { return true; } for (const float T : Waits[Wait].Enter) { if (FMath::Abs(At-T) < .12f) { return true; } } return false; }
const UAnimSequence* SpaceWaits::Clip(const int32 Wait) { return Wait >= 0 && Wait < Count ? Clips[Wait].Get() : nullptr; }
float SpaceWaits::Enter(const int32 Wait, const uint32 Draw) { return Wait >= 0 && Wait < Count ? Waits[Wait].Enter[Mixed(Draw)%3u] : 0.f; }
float SpaceWaits::Rate(const uint32 Seed) { return .94f+.12f*static_cast<float>(Mixed(Seed^0x51u)&1023u)/1023.f; }
bool SpaceWaits::HasFace() { return Faces.Frames > 1; }

void SpaceWaits::Face(TArray<TPair<FName, float>>& Curves, const double Seconds, const float Share, const bool bEyes, const bool bMirrored)
{
	if (Faces.Frames < 2 || Share <= .001f) { return; }
	const double At = FMath::Fmod(FMath::Max(0., Seconds)*FaceRate, static_cast<double>(Faces.Frames));
	const int32 A = FMath::Min(FMath::FloorToInt32(At), Faces.Frames-1), B = (A+1)%Faces.Frames; const float Mix = static_cast<float>(At-A);
	// (Of two entries with one name the later one counts, as before.)
	TMap<FName, int32, TInlineSetAllocator<128>> Live;
	for (int32 I = 0; I < Curves.Num(); ++I) { Live.Add(Curves[I].Key, I); }
	static const TArray<FName> Eyes = {TEXT("CTRL_expressions_eyeLookLeftL"), TEXT("CTRL_expressions_eyeLookLeftR"), TEXT("CTRL_expressions_eyeLookRightL"), TEXT("CTRL_expressions_eyeLookRightR"), TEXT("CTRL_expressions_eyeLookUpL"), TEXT("CTRL_expressions_eyeLookUpR"), TEXT("CTRL_expressions_eyeLookDownL"), TEXT("CTRL_expressions_eyeLookDownR"),
		TEXT("CTRL_expressions_eyeBlinkL"), TEXT("CTRL_expressions_eyeBlinkR"), TEXT("CTRL_expressions_eyeLidPressL"), TEXT("CTRL_expressions_eyeLidPressR")};
	TArray<bool, TInlineAllocator<160>> Met; Met.Init(false, Curves.Num());
	for (int32 I = 0; I < Faces.Names.Num(); ++I)
	{
		if (Faces.Looks[I] && !bEyes) { continue; }
		const float* Row = &Faces.Keys[I*Faces.Frames];
		const float Value = FMath::Clamp(FMath::Lerp(Row[A], Row[B], Mix), 0.f, 1.f);
		const FName Name = bMirrored ? Faces.Others[I] : Faces.Names[I];
		if (const int32* Has = Live.Find(Name)) { Curves[*Has].Value = FMath::Lerp(Curves[*Has].Value, Value, Share); if (*Has < Met.Num()) { Met[*Has] = true; } }
		else { Curves.Add({Name, Value*Share}); }
	}
	for (int32 I = 0; I < Met.Num(); ++I)
	{
		if (Met[I]) { continue; }
		if (const int32* Last = Live.Find(Curves[I].Key); !Last || *Last != I) { continue; }
		if (!bEyes && Eyes.Contains(Curves[I].Key)) { continue; }
		Curves[I].Value *= 1.f-Share;
	}
}
