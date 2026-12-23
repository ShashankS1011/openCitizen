#include "SpaceCrewCallouts.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceBattle.h"
#include "SpaceCrewCallLines.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace
{
	FString Capital(FString Word) { if (!Word.IsEmpty()) { Word[0] = FChar::ToUpper(Word[0]); } return Word; }
	FString Number(const int32 N) { return N >= 0 && N < UE_ARRAY_COUNT(SpaceCrewCallLines::Numbers) ? SpaceCrewCallLines::Numbers[N] : TEXT("a dozen"); }

	FString Far(const double Metres)
	{
		if (Metres > 1450.) { const int32 Km = FMath::RoundToInt(Metres/1000.); return Number(Km) + (Km == 1 ? TEXT(" kilometre") : TEXT(" kilometres")); }
		if (Metres > 950.) { return TEXT("a kilometre"); }
		return Number(FMath::Max(1, FMath::RoundToInt(Metres/100.))) + TEXT(" hundred metres");
	}
}

FString FSpaceCrewCallouts::Phrase(const SpaceCrewCalls::FCall& Call)
{
	using namespace SpaceCrewCallLines;
	FString Out = SpaceCrewCallLines::Words[static_cast<int32>(Call.Kind)].Lines[Call.Variant % 4];
	const FString Clock = Number(Call.Clock) + TEXT(" o'clock") + (Call.High > 0 ? TEXT(" high") : Call.High < 0 ? TEXT(" low") : TEXT(""));
	const FString Count = Number(Call.Number), Face = Faces[FMath::Clamp(Call.Face, 0, 3)];
	Out.ReplaceInline(TEXT("{move}"), Moves[static_cast<int32>(Call.Move)], ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{clock}"), *Clock, ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{range}"), *Far(Call.RangeM), ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{Count}"), *Capital(Count), ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{count}"), *Count, ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{Face}"), *Capital(Face), ESearchCase::CaseSensitive);
	Out.ReplaceInline(TEXT("{face}"), *Face, ESearchCase::CaseSensitive);
	// (A place or a distance at the head of a sentence.)
	for (int32 I = 0; I + 2 < Out.Len(); ++I) { if (Out[I] == TEXT('.') && Out[I+1] == TEXT(' ')) { Out[I+2] = FChar::ToUpper(Out[I+2]); } }
	return Capital(Out);
}

bool FSpaceCrewCallouts::Step(const ASpaceShip& Ship, const TArray<ASpaceNpc*>& Company, const double Dt)
{
	static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("NoCrewCalls"));
	const ASpaceBattle* Battle = Ship.Fight();
	if (bOff || !Battle || Company.IsEmpty() || Ship.IsLanded()) { Crew.Miss(); return false; }
	if (Dt <= 0.) { return false; }
	const ASpaceRaider* Mark = Ship.LockedRaider() ? Ship.LockedRaider() : Battle->Nearest(Ship.GetActorLocation());
	TArray<SpaceCrewCalls::FSight, TInlineAllocator<16>> Seen;
	for (const ASpaceRaider* Each : Battle->Raiders())
	{
		const FVector To = Each->GetActorLocation() - Ship.GetActorLocation(), Local = Ship.GetActorQuat().UnrotateVector(To)*.01;
		SpaceCrewCalls::FSight Sight;
		Sight.Id = Each->GetUniqueID();
		Sight.X = Local.X; Sight.Y = Local.Y; Sight.Z = Local.Z;
		Sight.NoseOn = -FVector::DotProduct(Each->GetActorForwardVector(), To.GetSafeNormal());
		Sight.Health = .5*(Each->ShieldShare() + Each->HullShare());
		Sight.Move = static_cast<SpaceCrewCalls::EMove>(Each->Dodging());
		Sight.Waiting = Each->HangingBack();
		Sight.Target = Each == Mark;
		Seen.Add(Sight);
	}
	SpaceCrewCalls::FScene Scene;
	Scene.Seen = Seen.GetData(); Scene.Count = Seen.Num(); Scene.Kills = Battle->Felled; Scene.Hull = Ship.HullLevel();
	for (int32 Face = 0; Face < 4; ++Face) { Scene.Shield[Face] = Ship.ShieldFaceLevel(Face); }
	const SpaceCrewCalls::FCall Call = Crew.Step(Dt, Scene);
	if (Call.Kind == SpaceCrewCalls::ECall::None) { return false; }

	// Whoever's business it is, if they are on their feet; else anybody.
	using ECall = SpaceCrewCalls::ECall;
	using ERole = FSpaceCrew::ERole;
	const bool bShips = Call.Kind == ECall::ShieldGone || Call.Kind == ECall::ShieldBack || Call.Kind == ECall::HullLow || Call.Kind == ECall::HullWorse;
	const bool bScope = Call.Kind == ECall::Contact || Call.Kind == ECall::Contacts || Call.Kind == ECall::Waiting || Call.Kind == ECall::AllClear;
	const int32 First = static_cast<int32>(bShips ? ERole::Engineer : bScope ? ERole::Navigator : ERole::Gunner), Second = static_cast<int32>(bShips ? ERole::Quartermaster : bScope ? ERole::Gunner : ERole::Navigator);
	ASpaceNpc* Voice = nullptr;
	int32 Best = -1;
	for (ASpaceNpc* Each : Company)
	{
		if (!IsValid(Each) || Each->IsOutOfIt()) { continue; }
		const int32 Fit = Each->CrewTradeOf() == First ? 2 : Each->CrewTradeOf() == Second ? 1 : 0;
		if (Fit > Best) { Best = Fit; Voice = Each; }
	}
	if (!Voice) { return false; }
	From = Voice->Name();
	Words = Phrase(Call);
	Voice->CallOut(Words);
	return true;
}
