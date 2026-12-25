#include "SpaceBodyStairs.h"
#include "SpaceGroundProfile.h"
#include "Animation/AnimSequence.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	TStrongObjectPtr<UAnimSequence> Flights[2]; // down, up
}

bool SpaceStairs::On()
{
	static bool bTried = false;
	if (bTried || !IsInGameThread()) { return SpaceGround::bStairSteps; }
	bTried = true;
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorStairSteps"))) { return false; }
	const TCHAR* Names[2] = {TEXT("MH_Stairs_Down"), TEXT("MH_Stairs_Up")};
	for (int32 I = 0; I < 2; ++I)
	{
		Flights[I].Reset(LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/Animation/MetaHuman/Retargeted/Acts/%s.%s"), Names[I], Names[I])));
	}
	SpaceGround::bStairSteps = Flights[0] && Flights[1];
	UE_LOG(LogTemp, Display, TEXT("[stairs] captured steps: up %.2f s, down %.2f s%s"), Flights[1] ? Flights[1]->GetPlayLength() : 0.f, Flights[0] ? Flights[0]->GetPlayLength() : 0.f,
		SpaceGround::bStairSteps ? TEXT("") : TEXT(" (missing, so they walk as before)"));
	return SpaceGround::bStairSteps;
}

const UAnimSequence* SpaceStairs::Clip(const bool bUp) { return Flights[bUp ? 1 : 0].Get(); }
