#include "SpaceOrbitalTake.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "SpaceCharacter.h"
#include "SpaceCounterVisit.h"
#include "SpaceFreightExchange.h"
#include "SpaceOrbitalShuttle.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

namespace OrbitalTake
{
	constexpr double Deck = -8.64;

	static FVector LocalM(const ASpaceSite& Site, const FVector& Here)
	{
		const FVector P = Site.GetActorTransform().InverseTransformPositionNoScale(Here);
		return FVector(P.X, -P.Y, P.Z) * .01;
	}

	static FVector Foot(const ASpaceCharacter& Walker, const ASpaceSite& Site)
	{
		return Walker.GetActorLocation() - Site.GetActorUpVector() * Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	static void Still(const FString& Directory, const TCHAR* Name, bool& bDone)
	{
		if (bDone || FScreenshotRequest::IsScreenshotRequested()) { return; }
		IFileManager::Get().MakeDirectory(*Directory, true);
		FScreenshotRequest::RequestScreenshot(Directory / Name, false, false);
		bDone = true;
	}
}

bool FSpaceOrbitalTake::Begin(int32 Scenario, ASpaceSite& Site, FVector& Floor, FVector& Facing, FString& Note)
{
	using namespace OrbitalTake;
	*this = FSpaceOrbitalTake();
	Port = &Site;
	Id = Scenario;
	if (FSpaceFreightTake::IsScenario(Id)) { return Freight.Begin(Id, Site, Floor, Facing, Note); }
	const auto* Car = Site.RimShuttle();
	if (!Car)
	{
		Note = TEXT("Orbital Decks unavailable, selected site ") + Site.SiteName();
		return false;
	}
	const auto Point = [this](double X, double Y, double H = 0.) { Route.Emplace(X, Y, Deck + H); };
	// All values are metres in the same right-handed frame as orbit_highport
	// and orbit_anchorage. The last direction is a look, never a destination.
	switch (Id)
	{
	case 111:
		Point(-217.82, 0.);
		Point(-213.19, 1.54);
		Point(-211.24, 3.37);
		Look = FVector(1., .06, -.06);
		break;
	case 112:
		Point(-186.055, 9.974);
		Point(-197.726, 9.974, 5.07);
		Point(-201.447, 7.562, 5.07);
		Look = FVector(-1., .725, -.058);
		Staff = FVector(-203.422, 8.994, Deck + 5.07);
		Role = TEXT("merchant");
		break;
	case 113:
		Point(-178., 3.22);
		Point(-178., 6.55);
		Look = FVector(0., 1., -.056);
		Staff = FVector(-178., 8.79, Deck);
		Role = TEXT("bartender");
		break;
	case 114:
		Point(-108., -4.61);
		Point(-108., -14.012);
		Look = FVector(-.664, -1., -.122);
		Staff = FVector(-109.14, -15.78, Deck);
		Role = TEXT("medbay_medic");
		break;
	case 115:
		Point(-84., 59.21);
		Point(-84., 71.18);
		Point(-86.429, 72.744);
		Look = FVector(1., -.21, .067);
		break;
	case 116:
		Point(-48., 70.871);
		Point(-48., 65.57);
		Point(-47.468, 61.565);
		Point(-46.989, 57.4);
		Look = FVector(1., 0., -.083);
		Staff = FVector(-44.56, 57.4, Deck);
		Role = TEXT("bartender");
		break;
	case 117:
		Point(75.731, 34.6);
		Point(65.752, 34.6, 4.71);
		Look = FVector(.218, 1., -.071);
		break;
	case 118:
		Point(120., 71.38);
		Point(120.193, 61.277, .16);
		Look = FVector(.523, -1., -.181);
		Staff = FVector(121.458, 58.645, Deck + .16);
		Role = TEXT("mechanic");
		break;
	case 119:
		Point(Car->StopX(0), 71.144);
		Point(Car->StopX(0), 73.093);
		Point(Car->StopX(0), 75.22, .188);
		Point(Car->StopX(0), 77.1, .188);
		Point(Car->StopX(1), 77.1, .188);
		Point(Car->StopX(1), 71.208);
		Look = FVector(1., .0, -.058);
		break;
	case 120:
		Point(434., 71.25);
		Point(445.71, 71.25);
		Look = FVector(1., -.47, .043);
		break;
	case 121:
		Point(-213.33, 1.15);
		Point(-211.244, 3.552);
		Point(-206.93, 3.589);
		Point(-206.367, 7.216);
		Look = FVector(-.232, 1., -.057);
		Staff = FVector(-207.01, 9.91, Deck);
		Role = TEXT("barkeep");
		break;
	case 148:
		Point(-84.91, 71.18);
		Point(-80.53, 71.324);
		Point(-74., 71.156);
		Point(-74., 69.336);
		Look = FVector(.0, -1., -.052);
		Staff = FVector(-74., 67.04, Deck);
		Role = TEXT("barkeep");
		break;
	case 177:
	{
		FVector Customer, Direction;
		if (!Site.PlayerSpot(TEXT("post_office"), Customer, Direction)) { return false; }
		const FVector Mark = LocalM(Site,Customer);
		const double X = Mark.X;
		Point(X-13.33,71.868);
		Point(X-7.154,71.004);
		Point(X-1.669,70.544);
		Point(X,Mark.Y);
		Look = FVector(.0,-1.,-.061);
		Staff = FVector(X,67.019,Deck);
		Role = TEXT("trader");
		break;
	}
	case 149:
	{
		const double X = Car->StopX(1) + 18.;
		Point(X+4.97, 74.012);
		Point(X+5.788, 78.211);
		Point(X+6.53, 81.873);
		Point(X+6.5, 84.771);
		Point(X+6.16, 87.258);
		Point(X+9.25, 87.92);
		Point(X+9.266, 89.14);
		Look = FVector(.0, 1., -.051);
		Staff = FVector(X+9.266, 91.389, Deck);
		Role = TEXT("merchant");
		break;
	}
	case 122:
		Point(-84.772, 24.);
		Point(-78.962, 24.);
		Look = FVector(.814, 1., -.094);
		Staff = FVector(-77.82, 25.206, Deck);
		Role = TEXT("scientist");
		break;
	default: return false;
	}
	Floor = Site.ToWorld(Route[0]);
	Facing = Site.ToWorldDirection((Route[1]-Route[0]).GetSafeNormal2D());
	Look = Site.ToWorldDirection(Look);
	Note = FString::Printf(TEXT("%s, %d segments, %d residents"), *Site.SiteName(), Route.Num()-1, Site.Folk().Num());
	return true;
}

void FSpaceOrbitalTake::Walk(ASpaceCharacter& Walker, const FString& Folder, const double Dt)
{
	using namespace OrbitalTake;
	if (FSpaceFreightTake::IsScenario(Id)) { Freight.Walk(Walker, Folder, Dt); return; }
	ASpaceCharacter::FCommands Input;
	const ASpaceSite* Site = Port.Get();
	Elapsed += Dt;
	if (!Site || !Site->RimShuttle() || Elapsed <= .64) { Walker.Script = Input; return; }

	const auto* Car = Site->RimShuttle();
	const FVector Up = Site->GetActorUpVector();
	const FVector FootCm = Foot(Walker, *Site);
	const FVector Here = LocalM(*Site, FootCm);
	const FVector View = Walker.LookDirection().GetSafeNormal();
	const FVector Ahead = FVector::VectorPlaneProject(View, Up).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(Up, Ahead);
	bool bDeck = false;
	const FVector GravityUp = Walker.WalkUpAt(Walker.GetActorLocation(), &bDeck);
	++Samples;
	if (!bDeck) { ++MissingDeck; }
	MinDeckDot = FMath::Min(MinDeckDot, FVector::DotProduct(Up, GravityUp));
	MinBodyDot = FMath::Min(MinBodyDot, FVector::DotProduct(Up, Walker.GetActorUpVector()));
	MinFoot = FMath::Min(MinFoot, Here.Z);
	MaxFoot = FMath::Max(MaxFoot, Here.Z);
	PeakZ = FMath::Max(PeakZ, Here.Z);
	Drop = FMath::Max(Drop, PeakZ - Here.Z);

	FVector Target = Look;
	bool bDrive = Route.IsValidIndex(Leg);
	if (Id == 112 && Leg == Route.Num() && !bThroughShot && HeldOpen < 2.17)
	{
		// Walk right to the glass before looking into the galleria.
		// The stairs alone leave the eyes two metres back from the rail.
		Target = Site->ToWorldDirection(FVector(.97, -.758, -.307).GetSafeNormal());
		HeldOpen += Dt;
		if (FVector::DotProduct(Target, View) > .991)
		{
			Still(Folder, TEXT("orbit_112_balcony.png"), bThroughShot);
		}
	}
	if (Id == 149 && Leg == 2 && Here.Y > 78.33 && View.Dot(Site->ToWorldDirection(FVector(0., 1., 0.))) > .963)
	{
		Still(Folder, TEXT("orbit_149_glass.png"), bThroughShot);
	}
	if (Id == 119 && bDrive)
	{
		const FVector In = Site->ToWorldDirection(FVector(0., 1., 0.));
		if (Leg == 2 && !Car->OpenAt(0))
		{
			Target = In;
			bDrive = false;
		}
		else if (Leg == 3 && HeldOpen < 4.61)
		{
			// Keep the player in the doorway for longer than one departure
			// countdown. The real presence switch has to postpone closure.
			HeldOpen += Dt;
			bInterrupted |= !Car->OpenAt(0);
			Target = In;
			bDrive = false;
			if (HeldOpen > 1.) { Still(Folder, TEXT("orbit_119_entry.png"), bBoardShot); }
		}
		else if (Leg == 4)
		{
			bDrive = false;
			Target = Site->ToWorldDirection(FVector(.68, 1., -.036));
			if (Car->Travelling())
			{
				RollTime += Dt;
				WorstSlip = FMath::Max(WorstSlip, FVector::Dist(Here, Car->CabinFloor()));
				if (RollTime > 12. && (!Car->Dispatch() || Car->Dispatch()->NearestTraffic(Here.X) < 6.5 || RollTime > 20.7))
				{
					Still(Folder, TEXT("orbit_119_window.png"), bThroughShot);
				}
			}
			if (Car->OpenAt(1))
			{
				Target = -In;
				if (FVector::DotProduct(Ahead, Target) > .988 && FVector::Dist2D(Here, Route[4]) < .42)
				{
					++Leg;
				}
			}
		}
	}
	if (bDrive)
	{
		const FVector Delta = FVector::VectorPlaneProject(Site->ToWorld(Route[Leg])-FootCm, Up);
		if (Delta.Size() < 9.)
		{
			++Leg;
			Target = Ahead;
		}
		else
		{
			Target = Delta.GetSafeNormal();
			const double Speed = FMath::Clamp(Delta.Size() / 64., .18, 1.);
			Input.bWalk = true;
			Input.Forward = Speed * FVector::DotProduct(Target, Ahead);
			Input.Right = Speed * FVector::DotProduct(Target, Right);
			bMoved = true;
		}
	}

	const double Yaw = FMath::Atan2(FVector::DotProduct(Target, Right), FVector::DotProduct(Target, Ahead));
	const auto Pitch = [Up](const FVector& V) { return FMath::Asin(FMath::Clamp(FVector::DotProduct(V, Up), -1., 1.)); };
	const double Limit = FMath::Min(Dt, .10) * 2.21;
	Input.YawRad = FMath::Clamp(Yaw, -Limit, Limit);
	Input.PitchRad = FMath::Clamp(Pitch(Target) - Pitch(View), -Limit, Limit);
	Walker.Script = Input;
}

bool FSpaceOrbitalTake::Finish(ASpaceCharacter& Walker, FString& Note) const
{
	using namespace OrbitalTake;
	if (FSpaceFreightTake::IsScenario(Id)) { return Freight.Finish(Walker, Note); }
	Walker.Script = ASpaceCharacter::FCommands();
	const ASpaceSite* Site = Port.Get();
	if (!Site || !Site->RimShuttle() || Route.IsEmpty()) { return false; }

	const FVector P = LocalM(*Site, Foot(Walker, *Site));
	const FVector Head = LocalM(*Site, Walker.InteractionHeadCm());
	const FVector Aim = Walker.InteractionAim().GetSafeNormal();
	const FQuat Rotation = Site->GetActorQuat();
	const FVector A = Rotation.UnrotateVector(Aim);
	const double ViewDot = FVector::DotProduct(Aim, Look);
	const double Distance = FVector::Dist2D(P, Route.Last());
	const double Elevation = P.Z - Route.Last().Z;
	bool bDeck = false;
	Walker.WalkUpAt(Walker.GetActorLocation(), &bDeck);
	Note += FString::Printf(TEXT(", legs %d/%d, deck %d lost %d/%d, min up gravity/body %.4f/%.4f, feet_m %s range %.2f..%.2f drop %.2f, target_xy %.2f z %+.2f, head_m %s aim_deg %s dot %.4f"),
		Leg-1, Route.Num()-1, bDeck, MissingDeck, Samples, MinDeckDot, MinBodyDot, *P.ToString(), MinFoot, MaxFoot,
		Drop, Distance, Elevation, *Head.ToString(), *A.Rotation().ToString(), ViewDot);
	if (const auto* Body = Walker.GetMesh(); Body && Body->DoesSocketExist(TEXT("head")))
	{
		const FQuat Bone = Body->GetSocketQuaternion(TEXT("head"));
		Note += TEXT(", skull_deg ") + (Rotation.Inverse() * Bone).Rotator().ToString();
	}

	bool bLive = true;
	if (Id == 119)
	{
		Note += FString::Printf(TEXT(", held %.2f close_error %d ride %.2fs drift %.2fm"),
			HeldOpen, bInterrupted, RollTime, WorstSlip);
		bLive = HeldOpen >= 4.6 && !bInterrupted && RollTime > 25. && WorstSlip < .41 && Site->RimShuttle()->OpenAt(1);
	}
	if (Id == 112 || Id == 121 || Id == 148 || Id == 149 || Id == 177)
	{
		bLive &= SpaceCounterVisit::Validate(*Site, Walker, Role, Site->ToWorld(Staff), Note);
	}
	if (Id == 177) { Note += FString::Printf(TEXT(", mail=%d"),bLive); }
	if (!Role.IsEmpty())
	{
		const bool bDisabled = ASpaceNpc::AreNpcsDisabled();
		double Best = 1.e6;
		const ASpaceNpc* Match = nullptr;
		for (const auto& Resident : Site->Folk())
		{
			const auto* Actor = Cast<ASpaceNpc>(Resident.Get());
			if (!IsValid(Actor) || Actor->IsHidden() || Actor->Trade() != Role) { continue; }
			const double Gap = FVector::Dist(LocalM(*Site, Actor->FloorPoint()), Staff);
			if (Gap < Best) { Match = Actor; Best = Gap; }
		}
		if (bDisabled) { Note += TEXT(", no NPCs requested"); }
		else
		{
			bLive &= Match != nullptr && Best < 1.75;
			Note += FString::Printf(TEXT(", %s distance %.2fm focus %d"), *Role, Match ? Best : -1., Walker.IsFocusingOn(Match));
		}
	}
	FHitResult Hit;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(OrbitalSightline), true, &Walker);
	const FVector Eye = Walker.InteractionHeadCm();
	if (Walker.GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + Aim * 3500., ECC_Visibility, Params))
	{
		const auto* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
		const FString Name = Part ? GetNameSafe(Part->GetStaticMesh()) : GetNameSafe(Hit.GetActor());
		Note += FString::Printf(TEXT(", sightline %.0f cm to %s[%d]"), Hit.Distance, *Name, Hit.Item);
		bLive &= Hit.Distance > 41.;
	}
	if (!Walker.FocusPrompt().IsEmpty()) { Note += TEXT(", focus ") + Walker.FocusPrompt(); }
	return bLive && bMoved && Leg == Route.Num() && bDeck && Samples > 0 && MissingDeck == 0 &&
		MinDeckDot > .998 && MinBodyDot > .985 && Drop < .46 && Distance < .31 && FMath::Abs(Elevation) < .29 &&
		ViewDot > .978 && Head.Z-P.Z > 1.10 && Head.Z-P.Z < 2.05 && !Walker.GetCharacterMovement()->IsFalling();
}
