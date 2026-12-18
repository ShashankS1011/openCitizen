#include "SpaceFreightTake.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceFreightExchange.h"
#include "SpaceGameMode.h"
#include "SpaceOrbitalShuttle.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

const FSpaceFreightExchange* FSpaceFreightTake::Service() const
{
	return Port.IsValid() && Port->RimShuttle() ? Port->RimShuttle()->Dispatch() : nullptr;
}

bool FSpaceFreightTake::Begin(int32 Number, ASpaceSite& Site, FVector& Floor, FVector& Facing, FString& Note)
{
	using namespace SpaceFreight;
	*this = FSpaceFreightTake();
	Stage = Number;
	Port = &Site;
	const auto* Hall = Service();
	const auto* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Hall || !Game || !IsScenario(Number)) { Note = TEXT("Dispatch unavailable"); return false; }
	const auto& Shift = Hall->State();
	StartingCredits = Game->Books().Credits();
	StartingReceipts = Shift.Completed;
	const FVector Start = Hall->Reader(Clock) - FVector(0., 4.223, 1.431);
	const double Centre = Start.X+.046;
	const double Line = Start.Y+9.518;
	Floor = Site.ToWorld(Start);
	Facing = Site.ToWorldDirection(FVector(0., 1., 0.));
	for (int32 I = 0; I < Ports; ++I) { Moored.Add(Hall->Hull(I)); }

	// These are walked waypoints. The only scripted placement is the one
	// in AutoQA before the first step. F is always aimed at a physical panel.
	auto Add = [&](FVector P, int32 Panel = INDEX_NONE, bool bWrong = false, bool bRepeat = false)
	{
		Journey.Add(FStep{P, Panel, bWrong, bRepeat});
	};
	const auto Position = [&](int32 Panel) { return Hall->Reader(Panel) - FVector(0., 1.133, 1.431); };
	Add(Position(Clock), Clock);
	Add(FVector(Centre-3.346, Start.Y+2.736, Start.Z));
	Add(FVector(Centre-3.383, Line, Start.Z));
	int32 Last = INDEX_NONE;
	auto Visit = [&](int32 Panel, bool bWrong)
	{
		const FVector P = Position(Panel);
		if (Last != INDEX_NONE) { Add(FVector(Position(Last).X, Line, Start.Z)); }
		Add(FVector(P.X, Line, Start.Z));
		Add(P, Panel, bWrong);
		Last = Panel;
	};
	if (Stage == 150) { Visit((Shift.Cargo(0)+2)%Ports, true); }
	for (int32 I = 0; I < Ports; ++I) { Visit(Shift.Cargo(I), false); }
	Add(Position(Last), Last, false, true);
	// Back away normally so the outward flight and the whole screen can be seen.
	const FVector Back = FVector(Position(Last).X+1.2, Line+.12, Start.Z);
	Add(Back);
	FinalView = Site.ToWorldDirection(FVector(-.153, 1., .093));
	Note = FString::Printf(TEXT("%s, order %d-%d-%d"), *Site.SiteName(),
		Shift.Cargo(0)+1, Shift.Cargo(1)+1, Shift.Cargo(2)+1);
	return true;
}

void FSpaceFreightTake::Walk(ASpaceCharacter& Walker, const FString& Folder, double Dt)
{
	using namespace SpaceFreight;
	ASpaceCharacter::FCommands Input;
	const auto* Hall = Service();
	auto* Site = Port.Get();
	const auto* Game = Walker.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	Time += Dt;
	if (!Hall || !Game || !Site || Time < .71 || bFailed) { Walker.Script = Input; return; }
	const auto& Shift = Hall->State();
	const FVector Up = Site->GetActorUpVector();
	const FVector Foot = Walker.GetActorLocation() - Up * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const double Z = Site->GetActorTransform().InverseTransformPositionNoScale(Foot).Z - Journey[0].Destination.Z*100.;
	MaxDrop = FMath::Max(MaxDrop, MaxHeight-Z);
	MaxHeight = FMath::Max(MaxHeight, Z);
	bool bDeck = false;
	const FVector Gravity = Walker.WalkUpAt(Walker.GetActorLocation(), &bDeck);
	MinDeck = FMath::Min(MinDeck, FMath::Min(FVector::DotProduct(Gravity, Up),
		FVector::DotProduct(Walker.GetActorUpVector(), Up)));
	if (!bDeck || FMath::Abs(Z)>25.) { ++BadFeet; }
	for (int32 I = 0; I < Ports; ++I)
	{
		Displacement[I] = FMath::Max(Displacement[I], FVector::Dist(Moored[I], Hall->Hull(I)));
	}
	const FVector View = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(View, Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up, Ahead);
	FVector Target = FinalView;
	if (Journey.IsValidIndex(Leg))
	{
		const FStep& Step = Journey[Leg];
		const FVector Gap = FVector::VectorPlaneProject(Site->ToWorld(Step.Destination)-Foot, Up);
		const bool bClose = Gap.SizeSquared() < 10.*10.;
		const bool bTerminal = Step.Panel != INDEX_NONE;
		const bool bBackOut = Leg == Journey.Num()-1;
		if (!bClose && SincePress < 0.)
		{
			const FVector Direction = Gap.GetSafeNormal();
			const double Scale = FMath::Clamp(Gap.Size()/95., .20, 1.);
			Input.bWalk = Gap.Size() < 133.;
			Input.Forward = Scale * FVector::DotProduct(Direction, Ahead);
			Input.Right = Scale * FVector::DotProduct(Direction, Right);
			if (!bBackOut) { Target = Direction; }
			Dwell = 0.;
		}
		else if (!bTerminal)
		{
			++Leg;
			Target = bBackOut ? FinalView : Ahead;
		}
		else
		{
			const FVector Panel = Hall->Reader(Step.Panel);
			Target = (Site->ToWorld(Panel)-Walker.InteractionHeadCm()).GetSafeNormal();
			if (SincePress < 0.)
			{
				const FString Prompt = Site->RimShuttle()->Prompt(*Site, Walker);
				const bool bReady = FVector::DotProduct(View, Target) > .997 && !Prompt.IsEmpty()
					&& Walker.IsFocusingOn(Site) && Walker.FocusPrompt() == Prompt;
				Dwell = bReady ? Dwell+Dt : 0.;
				if (Dwell >= .29)
				{
					Input.bUse = true;
					SincePress = 0.;
				}
			}
			else
			{
				SincePress += Dt;
				if (SincePress >= .49)
				{
					const int32 Change = Game->Books().Credits()-StartingCredits;
					const TCHAR* Capture = nullptr;
					if (Step.Panel == Clock)
					{
						bClocked = Shift.bOnShift && Shift.Sent == 0 && Change == 0;
						bFailed |= !bClocked;
						Capture = TEXT("manifest");
					}
					else if (Step.bWrong)
					{
						bRejected = Shift.bOnShift && Shift.Mistakes == 1 && Shift.Sent == 0
							&& Shift.AlertLeft > 0. && Change == 0;
						bFailed |= !bRejected;
						Capture = TEXT("rejected");
					}
					else if (Step.bRepeat)
					{
						bDuplicateBlocked = Change == Fee && Shift.Completed == StartingReceipts+1
							&& Shift.RestLeft > 0. && !Shift.bOnShift;
						bFailed |= !bDuplicateBlocked;
					}
					else
					{
						++Seals;
						bFailed |= Shift.Sent != Seals || Shift.SinceRelease[Step.Panel] >= Flight;
						if (Seals == Ports)
						{
							bConfirmed = Change == Fee && Shift.Completed == StartingReceipts+1 && !Shift.bOnShift;
							bFailed |= !bConfirmed;
							Capture = TEXT("paid");
						}
						else
						{
							bFailed |= Change != 0 || Shift.Completed != StartingReceipts || !Shift.bOnShift;
							if (Seals == 1) { Capture = TEXT("next"); }
						}
					}
					if (Capture && !FScreenshotRequest::IsScreenshotRequested())
					{
						IFileManager::Get().MakeDirectory(*Folder, true);
						FScreenshotRequest::RequestScreenshot(
							Folder / FString::Printf(TEXT("exchange_%d_%s.png"), Stage, Capture), false, false);
					}
					++Leg;
					SincePress = -1.;
					Dwell = 0.;
				}
			}
		}
	}
	const double Limit = FMath::Min(Dt, .09)*2.85;
	const auto Pitch = [Up](const FVector& V) { return FMath::Asin(FMath::Clamp(V.Dot(Up), -1., 1.)); };
	if (!Target.IsNearlyZero())
	{
		Input.YawRad = FMath::Clamp(FMath::Atan2(Target.Dot(Right), Target.Dot(Ahead)), -Limit, Limit);
		Input.PitchRad = FMath::Clamp(Pitch(Target)-Pitch(View), -Limit, Limit);
	}
	Walker.Script = Input;
}

bool FSpaceFreightTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	using namespace SpaceFreight;
	Walker.Script = ASpaceCharacter::FCommands();
	const auto* Hall = Service();
	const auto* Game = Walker.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Hall || !Game || Journey.IsEmpty()) { return false; }
	const FVector Up = Port->GetActorUpVector();
	const FVector Offset = Port->ToWorld(Journey.Last().Destination)-Walker.GetActorLocation();
	const double Error = FVector::VectorPlaneProject(Offset, Up).Size();
	const double ViewDot = FinalView.Dot(Walker.InteractionAim().GetSafeNormal());
	const int32 Earned = Game->Books().Credits() - StartingCredits;
	const bool bSuccess = !bFailed && Leg == Journey.Num() && Seals == Ports && Error < 30.
		&& Earned == Fee && Hall->State().Completed == StartingReceipts+1 && ViewDot > .985
		&& bClocked && (Stage == 151 || bRejected) && bConfirmed && bDuplicateBlocked
		&& MinDeck > .992 && BadFeet == 0 && MaxDrop < 20. && !Walker.GetCharacterMovement()->IsFalling()
		&& FMath::Min3(Displacement[0], Displacement[1], Displacement[2]) > 42.;
	Note += FString::Printf(TEXT(", dispatch=%d legs=%d/%d seals=%d start=%d rejected=%d paid=%d once=%d credits=%d tugs_m=%.1f/%.1f/%.1f error_cm=%.1f drop=%.1f gravity=%.4f bad_feet=%d aim=%.4f focus=%s"),
		bSuccess, Leg, Journey.Num(), Seals, bClocked, bRejected, bConfirmed, bDuplicateBlocked, Earned,
		Displacement[0], Displacement[1], Displacement[2], Error, MaxDrop, MinDeck, BadFeet, ViewDot, *Walker.FocusPrompt());
	return bSuccess;
}
